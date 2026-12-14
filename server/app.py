"""Same-origin API and built web client. All mutations use one transaction."""

import json
import re
import secrets
from contextlib import asynccontextmanager
from datetime import date, timedelta
from typing import Annotated
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

import psycopg
from argon2.exceptions import VerificationError
from fastapi import APIRouter, Depends, FastAPI, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool, PoolTimeout
from pydantic import ValidationError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import db, exporting, profiles, reporting, results, uploads, verifier
from . import models as m


@asynccontextmanager
async def lifespan(app):
    # One pool per HTTP process. No shared connection or identity between requests.
    options = db.connection_options()
    with ConnectionPool(
        conninfo=options.pop("conninfo", ""),
        kwargs=options,
        min_size=2,
        max_size=12,
        timeout=5,
        check=ConnectionPool.check_connection,
        open=False,
    ) as pool:
        app.state.pool = pool
        try:
            yield
        finally:
            del app.state.pool


app = FastAPI(
    title="PulseLab", version="0.7.1", lifespan=lifespan, redoc_url=None, docs_url=None
)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"]
)
api = APIRouter(prefix="/api/v1")
dummy_hash = db.HASHER.hash(secrets.token_hex(32))


class Problem(Exception):
    def __init__(self, status, code, title):
        self.status, self.code, self.title = status, code, title


def require(condition, status=422, code="INVALID", title="Kiểm tra lại thông tin."):
    if not condition:
        raise Problem(status, code, title)


def found(row):
    require(row, 404, "NOT_FOUND", "Không tìm thấy dữ liệu trong phạm vi hiện tại.")
    return row


def allowed(ok):
    require(ok, 403, "FORBIDDEN", "Bạn không có quyền thực hiện thao tác này.")


def conflict(ok):
    require(
        ok,
        409,
        "CONFLICT",
        "Bản ghi đã thay đổi hoặc trạng thái không cho phép. Hãy tải lại.",
    )


def failure(req, status, code, title, errors=None):
    return JSONResponse(
        {
            "type": "urn:pulselab:" + code.lower(),
            "status": status,
            "title": title,
            "code": code,
            "traceId": str(req.state.trace),
            "errors": errors or [],
        },
        status_code=status,
        media_type="application/problem+json",
    )


@app.exception_handler(PoolTimeout)
async def busy(req, exc):
    return failure(req, 503, "DATABASE_BUSY", "Máy chủ đang bận. Vui lòng thử lại.")


@app.exception_handler(Problem)
async def problem(req, exc):
    return failure(req, exc.status, exc.code, exc.title)


@app.exception_handler(psycopg.IntegrityError)
async def duplicate(req, exc):
    return failure(req, 409, "CONSTRAINT", "Dữ liệu trùng hoặc liên kết không hợp lệ.")


@app.exception_handler(RequestValidationError)
@app.exception_handler(ValidationError)
async def invalid(req, exc):
    return failure(
        req,
        422,
        "VALIDATION",
        "Trường bắt buộc, giờ đo hoặc định dạng chưa hợp lệ.",
        [
            {"field": ".".join(map(str, e["loc"])), "message": e["msg"]}
            for e in exc.errors()[:10]
        ],
    )


@app.middleware("http")
async def protect(req: Request, call_next):
    req.state.trace = uuid4()
    if req.method not in ("GET", "HEAD", "OPTIONS"):
        token = req.cookies.get("pulse_csrf", "")
        if (
            req.headers.get("origin") != str(req.base_url).rstrip("/")
            or not token
            or not secrets.compare_digest(
                token.encode(), req.headers.get("X-CSRF-Token", "").encode()
            )
        ):
            return failure(req, 403, "CSRF", "Phiên xác nhận đã hết. Tải lại trang.")
    res = await call_next(req)
    res.headers["Cache-Control"] = "no-store"
    res.headers["X-Content-Type-Options"] = "nosniff"
    res.headers["Content-Security-Policy"] = (
        "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; style-src 'self' 'unsafe-inline'; img-src 'self' data:"
    )
    return res


def shape(record):
    return {
        re.sub("_([a-z])", lambda match: match[1].upper(), k): v
        for k, v in record.items()
    }


def page(rows, n, size):
    return {
        "items": [shape(r) for r in rows[n * size : (n + 1) * size]],
        "page": n,
        "size": size,
        "total": len(rows),
    }


Size = Annotated[int, Query(ge=1, le=100)]


class Context:
    def __init__(self, conn, req):
        self.conn = conn
        self.req = req
        self.uid = None
        self.role = None

    def one(self, sql, *params):
        return self.conn.execute(sql, params).fetchone()

    def all(self, sql, *params):
        return self.conn.execute(sql, params).fetchall()

    def run(self, sql, *params):
        return self.conn.execute(sql, params)

    def audit(self, action, target, rid, **metadata):
        self.run(
            """INSERT INTO audit_logs(actor_id,action,target_type,target_id,request_id,metadata)
                    VALUES (%s,%s,%s,%s,%s,%s)""",
            self.uid,
            action,
            target,
            rid,
            self.req.state.trace,
            Jsonb(metadata),
        )

    def admin(self):
        allowed(self.role == "ADMIN")

    def replay(self, data):
        """Serialize retries only after checking the caller's current scope."""
        key = self.req.headers.get("Idempotency-Key", "")
        require(0 < len(key) <= 128, 400, "KEY_REQUIRED", "Thiếu khóa chống gửi lặp.")
        route = self.req.method + " " + self.req.url.path
        fingerprint = db.digest(
            json.dumps(data.model_dump(mode="json"), sort_keys=True)
        )
        self.request_key = (self.uid, route, key)
        self.run(
            "DELETE FROM idempotency_records WHERE user_id=%s AND route=%s AND key=%s AND expires_at<now()",
            *self.request_key,
        )
        self.run(
            """INSERT INTO idempotency_records(user_id,route,key,request_hash,state)
                    VALUES (%s,%s,%s,%s,'IN_PROGRESS') ON CONFLICT DO NOTHING""",
            *self.request_key,
            fingerprint,
        )
        record = self.one(
            "SELECT * FROM idempotency_records WHERE user_id=%s AND route=%s AND key=%s FOR UPDATE",
            *self.request_key,
        )
        conflict(record["request_hash"] == fingerprint)
        return record["resource_id"]

    def complete(self, rid):
        self.run(
            """UPDATE idempotency_records SET resource_id=%s,state='COMPLETED'
                    WHERE user_id=%s AND route=%s AND key=%s""",
            rid,
            *self.request_key,
        )

    def enrollments(self, study=None, person=None, eid=None, lock=False):
        where = ["true"]
        params = []
        for col, val in [
            ("e.study_id", study),
            ("e.participant_id", person),
            ("e.id", eid),
        ]:
            if val:
                where.append(col + "=%s")
                params.append(val)
        if self.role != "ADMIN":
            where.append("p.active AND e.active")
            where.append("p.linked_user_id=%s")
            params.append(self.uid)
        return self.all(
            """SELECT e.*,p.participant_code,s.status,s.default_timezone FROM study_participants e
                   JOIN participants p ON p.id=e.participant_id JOIN studies s ON s.id=e.study_id
                   WHERE """
            + " AND ".join(where)
            + " ORDER BY p.participant_code"
            + (" FOR UPDATE OF e" if lock else ""),
            *params,
        )

    def enrollment(self, **args):
        write = self.req.method != "GET"
        rows = found(self.enrollments(**args, lock=write))
        if write:
            # Re-read after waiting on a concurrent revocation.
            rows = found(self.enrollments(**args))
            self.one(
                "SELECT id FROM studies WHERE id=%s FOR SHARE", rows[0]["study_id"]
            )
            rows = found(self.enrollments(**args))
        return rows[0]

    def writable(self, e):
        require(
            e["status"] == "RUNNING" and e["active"],
            409,
            "STUDY_NOT_RUNNING",
            "Nghiên cứu chưa mở hoặc đã đóng.",
        )


def context(request: Request):
    pool = getattr(request.app.state, "pool", None)
    with pool.connection() if pool else db.connect() as conn:
        ctx = Context(conn, request)
        path = request.url.path.removeprefix("/api/v1")
        if path not in ("/auth/login", "/auth/csrf"):
            ctx.token = db.digest(request.cookies.get("session", ""))
            user = ctx.one(
                """SELECT u.* FROM users u JOIN auth_sessions t ON u.id=t.user_id
                WHERE u.active AND u.role IN ('ADMIN','PARTICIPANT') AND t.hashed_token=%s AND t.revoked_at IS NULL AND t.expires_at>now()""",
                ctx.token,
            )
            require(user, 401, "UNAUTHORIZED", "Cần đăng nhập lại.")
            ctx.uid, ctx.role, ctx.user = user["id"], user["role"], user
            if user["must_change_password"]:
                allowed(path in ("/me", "/me/change-password", "/auth/logout"))
        yield ctx


C = Annotated[Context, Depends(context, scope="function")]
USER_FIELDS = "id,username,role,active,must_change_password,version"


def identity(c):
    linked = c.one(
        "SELECT id FROM participants WHERE linked_user_id=%s AND active", c.uid
    )
    return {
        "user": shape({k: c.user[k] for k in USER_FIELDS.split(",")}),
        "linkedParticipant": linked["id"] if linked else None,
    }


def verify(hashed, password):
    try:
        return db.HASHER.verify(hashed, password)
    except VerificationError:
        return False


@api.get("/auth/csrf")
def csrf(request: Request, response: Response):
    token = request.cookies.get("pulse_csrf") or secrets.token_urlsafe(32)
    response.set_cookie(
        "pulse_csrf",
        token,
        httponly=True,
        samesite="strict",
        secure=request.url.scheme == "https",
    )
    return {"token": token}


@api.post("/auth/login")
def login(c: C, data: m.Login, response: Response):
    name = data.username.strip().lower()
    key = db.digest(name)
    c.run("DELETE FROM login_attempts WHERE since < now()-interval '10 minutes'")
    n = c.one(
        """INSERT INTO login_attempts(key,attempts) VALUES (%s,1)
             ON CONFLICT(key) DO UPDATE SET attempts=login_attempts.attempts+1 RETURNING attempts""",
        key,
    )
    if n["attempts"] > 8:
        return failure(c.req, 429, "WAIT", "Quá nhiều lần thử. Thử lại sau 10 phút.")
    user = c.one("SELECT * FROM users WHERE lower(btrim(username))=%s FOR UPDATE", name)
    if (
        not verify(user["password_hash"] if user else dummy_hash, data.password)
        or not user
        or not user["active"]
        or user["role"] not in ("ADMIN", "PARTICIPANT")
    ):
        return failure(
            c.req,
            401,
            "BAD_LOGIN",
            "Thông tin đăng nhập không hợp lệ hoặc tài khoản đã khóa.",
        )
    c.run("DELETE FROM login_attempts WHERE key=%s", key)
    token = secrets.token_urlsafe(36)
    c.uid, c.role, c.user = user["id"], user["role"], user
    c.run(
        "UPDATE auth_sessions SET revoked_at=now() WHERE hashed_token=%s",
        db.digest(c.req.cookies.get("session", "")),
    )
    c.run(
        "INSERT INTO auth_sessions(user_id,hashed_token,expires_at) VALUES (%s,%s,now()+interval '8 hours')",
        c.uid,
        db.digest(token),
    )
    response.set_cookie(
        "session",
        token,
        httponly=True,
        samesite="strict",
        secure=c.req.url.scheme == "https",
        max_age=28800,
    )
    c.audit("LOGIN", "user", c.uid)
    return identity(c)


@api.get("/me")
def me(c: C):
    return identity(c)


@api.post("/auth/logout", status_code=204)
def logout(c: C, response: Response):
    c.run("UPDATE auth_sessions SET revoked_at=now() WHERE hashed_token=%s", c.token)
    c.audit("LOGOUT", "user", c.uid)
    response.delete_cookie("session")


def revoke_sessions(c, uid):
    c.run(
        "UPDATE auth_sessions SET revoked_at=now() WHERE user_id=%s AND revoked_at IS NULL",
        uid,
    )


@api.post("/me/change-password", status_code=204)
def password(c: C, data: m.Change, response: Response):
    row = c.one("SELECT password_hash FROM users WHERE id=%s FOR UPDATE", c.uid)
    allowed(verify(row["password_hash"], data.currentPassword))
    require(data.currentPassword != data.newPassword)
    c.run(
        "UPDATE users SET password_hash=%s,must_change_password=false,version=version+1 WHERE id=%s",
        db.HASHER.hash(data.newPassword),
        c.uid,
    )
    revoke_sessions(c, c.uid)
    c.audit("CHANGE_PASSWORD", "user", c.uid)
    response.delete_cookie("session")


@api.get("/users")
def users(
    c: C, page_no: Annotated[int, Query(alias="page", ge=0)] = 0, size: Size = 20
):
    c.admin()
    return page(
        c.all(
            "SELECT "
            + USER_FIELDS
            + " FROM users WHERE role IN ('ADMIN','PARTICIPANT') ORDER BY username"
        ),
        page_no,
        size,
    )


@api.post("/users", status_code=201)
def add_user(c: C, data: m.NewUser):
    c.admin()
    uid = c.replay(data)
    if not uid:
        uid = c.one(
            """INSERT INTO users(username,role,email,password_hash) VALUES (%s,%s,%s,%s) RETURNING id""",
            data.username.lower(),
            data.role,
            data.email,
            db.HASHER.hash(data.temporaryPassword),
        )["id"]
        c.complete(uid)
        c.audit("CREATE_USER", "user", uid)
    return shape(c.one("SELECT " + USER_FIELDS + " FROM users WHERE id=%s", uid))


@api.patch("/users/{id}")
def set_active(c: C, id: UUID, data: m.Active):
    c.admin()
    allowed(id != c.uid)
    if not c.replay(data):
        conflict(
            c.run(
                "UPDATE users SET active=%s,version=version+1 WHERE id=%s AND version=%s AND role IN ('ADMIN','PARTICIPANT')",
                data.active,
                id,
                data.version,
            ).rowcount
        )
        if not data.active:
            revoke_sessions(c, id)
        c.complete(id)
        c.audit("ACTIVATE" if data.active else "LOCK", "user", id)
    return shape(c.one("SELECT " + USER_FIELDS + " FROM users WHERE id=%s", id))


@api.post("/users/{id}/reset-password", status_code=204)
def reset_password(c: C, id: UUID, data: m.Reset):
    c.admin()
    if not c.replay(data):
        conflict(
            c.run(
                """UPDATE users SET must_change_password=true,password_hash=%s,
            version=version+1 WHERE id=%s AND version=%s AND role IN ('ADMIN','PARTICIPANT')""",
                db.HASHER.hash(data.temporaryPassword),
                id,
                data.version,
            ).rowcount
        )
        revoke_sessions(c, id)
        c.complete(id)
        c.audit("RESET_PASSWORD", "user", id)


@api.get("/participants")
def participants(
    c: C,
    studyId: UUID | None = None,
    page_no: Annotated[int, Query(alias="page", ge=0)] = 0,
    size: Size = 20,
):
    if c.role == "ADMIN" and not studyId:
        rows = c.all("SELECT * FROM participants ORDER BY participant_code")
    else:
        ids = [e["participant_id"] for e in c.enrollments(studyId)]
        rows = c.all(
            "SELECT * FROM participants WHERE id=ANY(%s) ORDER BY participant_code", ids
        )
    return page(rows, page_no, size)


@api.get("/participants/{id}")
def participant(c: C, id: UUID):
    if c.role != "ADMIN":
        found(c.enrollments(person=id))
    return shape(found(c.one("SELECT * FROM participants WHERE id=%s", id)))


@api.post("/participants", status_code=201)
def add_participant(c: C, data: m.Participant):
    c.admin()
    pid = c.replay(data)
    if not pid:
        if data.linkedUserId:
            found(
                c.one(
                    "SELECT id FROM users WHERE id=%s AND role='PARTICIPANT' AND active",
                    data.linkedUserId,
                )
            )
        pid = c.one(
            "INSERT INTO participants(participant_code,linked_user_id) VALUES (%s,%s) RETURNING id",
            data.participantCode.upper(),
            data.linkedUserId,
        )["id"]
        c.complete(pid)
        c.audit("CREATE_PARTICIPANT", "participant", pid)
    return participant(c, pid)


@api.get("/studies")
def studies(
    c: C, page_no: Annotated[int, Query(alias="page", ge=0)] = 0, size: Size = 20
):
    sql = "SELECT id,code,name,default_timezone,status,version FROM studies"
    order = " ORDER BY (status='RUNNING') DESC,code"
    rows = (
        c.all(sql + order)
        if c.role == "ADMIN"
        else c.all(
            sql + " WHERE id=ANY(%s)" + order, [e["study_id"] for e in c.enrollments()]
        )
    )
    return page(rows, page_no, size)


@api.post("/studies", status_code=201)
def add_study(c: C, data: m.Study):
    c.admin()
    id = c.replay(data)
    if not id:
        id = db.create_study(
            c.conn, data.code.upper(), data.name, data.defaultTimezone, data.description
        )["id"]
        c.complete(id)
        c.audit("CREATE_STUDY", "study", id)
    return shape(c.one("SELECT * FROM studies WHERE id=%s", id))


def transition(c, id, data, old, new):
    c.admin()
    if not c.replay(data):
        row = found(c.one("SELECT * FROM studies WHERE id=%s FOR UPDATE", id))
        conflict(row["status"] == old and row["version"] == data.version)
        if new == "RUNNING":
            require(
                c.one(
                    "SELECT count(*) AS n FROM study_analysis_policies WHERE study_id=%s",
                    id,
                )["n"]
                == 2
            )
        c.run("UPDATE studies SET status=%s,version=version+1 WHERE id=%s", new, id)
        c.complete(id)
        c.audit(old + "_TO_" + new, "study", id, reason=getattr(data, "reason", None))
    return shape(c.one("SELECT * FROM studies WHERE id=%s", id))


@api.post("/studies/{id}/start")
def start(c: C, id: UUID, data: m.Version):
    return transition(c, id, data, "DRAFT", "RUNNING")


@api.post("/studies/{id}/close")
def close(c: C, id: UUID, data: m.Version):
    return transition(c, id, data, "RUNNING", "CLOSED")


@api.post("/studies/{id}/reopen")
def reopen(c: C, id: UUID, data: m.Decision):
    return transition(c, id, data, "CLOSED", "RUNNING")


@api.get("/studies/{id}/participants")
def roster(
    c: C,
    id: UUID,
    page_no: Annotated[int, Query(alias="page", ge=0)] = 0,
    size: Size = 20,
):
    return page(c.enrollments(id), page_no, size)


@api.post("/studies/{id}/participants", status_code=201)
def enroll(c: C, id: UUID, data: m.Enroll):
    c.admin()
    eid = c.replay(data)
    if not eid:
        study = found(c.one("SELECT status FROM studies WHERE id=%s FOR SHARE", id))
        conflict(study["status"] != "CLOSED")
        eid = c.one(
            "INSERT INTO study_participants(study_id,participant_id) VALUES (%s,%s) RETURNING id",
            id,
            data.participantId,
        )["id"]
        c.complete(eid)
        c.audit("ENROLL", "enrollment", eid)
    return shape(c.one("SELECT * FROM study_participants WHERE id=%s", eid))


@api.get("/enrollments/{id}/schedule")
def schedule(c: C, id: UUID):
    e = c.enrollment(eid=id)
    items = c.all(
        """SELECT experiment_date,session_type,expected_count FROM expected_sessions
                   WHERE study_participant_id=%s ORDER BY experiment_date,session_type""",
        id,
    )
    return {"version": e["schedule_version"], "items": [shape(x) for x in items]}


@api.put("/enrollments/{id}/schedule")
def update_schedule(c: C, id: UUID, data: m.Schedule):
    c.admin()
    e = c.enrollment(eid=id)
    if not c.replay(data):
        conflict(e["status"] != "CLOSED" and e["schedule_version"] == data.version)
        c.run("DELETE FROM expected_sessions WHERE study_participant_id=%s", id)
        with c.conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO expected_sessions VALUES (%s,%s,%s,%s)",
                [
                    (id, i.experimentDate, i.sessionType, i.expectedCount)
                    for i in data.items
                ],
            )
        c.run(
            "UPDATE study_participants SET schedule_version=schedule_version+1 WHERE id=%s",
            id,
        )
        c.complete(id)
        c.audit("SCHEDULE", "enrollment", id, version=data.version + 1)
    return schedule(c, id)


@api.get("/audit-logs")
def audit(
    c: C, page_no: Annotated[int, Query(alias="page", ge=0)] = 0, size: Size = 20
):
    c.admin()
    return page(
        c.all(
            "SELECT a.*,u.username FROM audit_logs a LEFT JOIN users u ON u.id=a.actor_id ORDER BY occurred_at DESC"
        ),
        page_no,
        size,
    )


def night(c, eid, day):
    row = c.one(
        """INSERT INTO trial_nights(enrollment_id,experiment_date) VALUES (%s,%s)
                 ON CONFLICT DO NOTHING RETURNING id""",
        eid,
        day,
    )
    return (
        row
        or c.one(
            "SELECT id FROM trial_nights WHERE enrollment_id=%s AND experiment_date=%s",
            eid,
            day,
        )
    )["id"]


def add_revision(c, sid, rid, number, meta, reason, nid):
    c.run(
        """INSERT INTO session_revisions(id,session_id,revision_no,experiment_date,timezone,started_at,
        ended_at,device_model,firmware,sampling_rate_hz,metadata_json,change_reason,created_by,night_id)
        VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
        rid,
        sid,
        number,
        meta.experimentDate,
        meta.timezone,
        meta.startedAt,
        meta.endedAt,
        meta.deviceModel,
        meta.firmware,
        meta.samplingRateHz,
        Jsonb({"audio": meta.audio.model_dump()}),
        reason,
        c.uid,
        nid,
    )


def revision(row):
    r = shape(row)
    r.update(r.pop("metadataJson"))
    for k in ("startedAt", "endedAt"):
        if r[k]:
            r[k] = r[k].astimezone(ZoneInfo(r["timezone"])).isoformat()
    return r


def get_session(c, id):
    s = found(
        c.one("SELECT * FROM sessions WHERE id=%s AND quarantined_at IS NULL", id)
    )
    e = c.enrollment(eid=s["study_participant_id"])
    return e, s


def session_view(c, e, s):
    pending = c.one(
        """SELECT status FROM uploads WHERE session_id=%s AND uploader_id=%s
        AND (status='COMPLETING' OR (status IN ('INITIATED','UPLOADING') AND expires_at>now()))
        ORDER BY (status='COMPLETING') DESC, expires_at DESC LIMIT 1""",
        s["id"],
        c.uid,
    )
    latest = results.latest(c, s)
    chosen = reporting.state(c, s)
    r = c.one(
        """SELECT r.*,u.username AS created_by_name FROM session_revisions r
               JOIN users u ON u.id=r.created_by WHERE r.id=%s""",
        s["current_revision_id"],
    )
    return {
        "id": s["id"],
        "studyId": e["study_id"],
        "participantId": e["participant_id"],
        "sessionCode": s["session_code"],
        "sessionType": s["session_type"],
        "currentRevision": revision(r),
        "version": s["version"],
        "selectedDatasetId": s["selected_dataset_id"],
        "myUploadStatus": pending["status"] if pending else None,
        "selectedRunId": chosen["run_id"] if chosen else None,
        "latestQcRunId": latest.get("qc"),
        "latestAnalysisRunId": latest.get("analysis"),
        "qc": latest.get("verdict"),
        "processing": latest.get("status"),
        "stage": latest.get("stage"),
        "progress": latest.get("progress"),
        "stale": False,
        "archived": bool(s["archived_at"]),
        "quarantined": False,
    }


@api.get("/sessions/{id}")
def detail(c: C, id: UUID):
    return session_view(c, *get_session(c, id))


@api.get("/sessions")
def sessions(
    c: C,
    studyId: UUID,
    participantId: UUID,
    experimentDate: date | None = None,
    type: m.Kind | None = None,
    page_no: Annotated[int, Query(alias="page", ge=0)] = 0,
    size: Size = 20,
):
    e = c.enrollment(study=studyId, person=participantId)
    rows = c.all(
        """SELECT s.* FROM sessions s JOIN session_revisions r ON r.id=s.current_revision_id
        WHERE s.study_participant_id=%s AND s.quarantined_at IS NULL AND s.archived_at IS NULL
        AND (%s::date IS NULL OR r.experiment_date=%s) AND (%s::text IS NULL OR s.session_type=%s)
        ORDER BY r.experiment_date DESC,r.started_at,r.created_at,s.id""",
        e["id"],
        experimentDate,
        experimentDate,
        type,
        type,
    )
    return {
        "page": page_no,
        "size": size,
        "total": len(rows),
        "items": [
            session_view(c, e, s) for s in rows[page_no * size : (page_no + 1) * size]
        ],
    }


@api.post("/sessions", status_code=201)
def new_session(c: C, data: m.NewSession):
    e = c.enrollment(study=data.studyId, person=data.participantId)
    c.writable(e)
    sid = c.replay(data)
    if not sid:
        sid, rid = uuid4(), uuid4()
        nid = night(c, e["id"], data.experimentDate)
        c.run(
            """INSERT INTO sessions(id,study_participant_id,session_code,session_type,current_revision_id,night_id)
                 VALUES(%s,%s,%s,%s,%s,%s)""",
            sid,
            e["id"],
            data.sessionType[0] + "-" + sid.hex[:10].upper(),
            data.sessionType,
            rid,
            nid,
        )
        add_revision(c, sid, rid, 1, data, "Tạo phiên", nid)
        c.audit("CREATE_SESSION", "session", sid, participant=str(data.participantId))
        c.complete(sid)
    return detail(c, sid)


@api.get("/sessions/{id}/revisions")
def history(
    c: C,
    id: UUID,
    page_no: Annotated[int, Query(alias="page", ge=0)] = 0,
    size: Size = 20,
):
    get_session(c, id)
    rows = c.all(
        """SELECT r.*,u.username AS created_by_name FROM session_revisions r
                  JOIN users u ON r.created_by=u.id WHERE session_id=%s ORDER BY revision_no DESC""",
        id,
    )
    return {
        "items": [revision(r) for r in rows[page_no * size : (page_no + 1) * size]],
        "page": page_no,
        "size": size,
        "total": len(rows),
    }


@api.patch("/sessions/{id}/metadata")
def edit(c: C, id: UUID, data: m.Patch):
    e, _ = get_session(c, id)
    c.writable(e)
    if not c.replay(data):
        s = c.one("SELECT * FROM sessions WHERE id=%s FOR UPDATE", id)
        conflict(s["version"] == data.version and not s["archived_at"])
        last = session_view(c, e, s)["currentRevision"]
        fields = {k: last[k] for k in m.Metadata.model_fields}
        meta = m.Metadata.model_validate(fields | data.fields)
        nid = night(c, e["id"], meta.experimentDate)
        rid = uuid4()
        add_revision(c, id, rid, last["revisionNo"] + 1, meta, data.changeReason, nid)
        c.run(
            "UPDATE sessions SET current_revision_id=%s,night_id=%s,version=version+1 WHERE id=%s",
            rid,
            nid,
            id,
        )
        c.audit("REVISE", "session", id, version=s["version"] + 1)
        if s["selected_dataset_id"]:
            verifier.enqueue(c.conn, s, c.uid, revision=rid)
        c.complete(id)
    return detail(c, id)


@api.get("/calendar")
def calendar(
    c: C,
    studyId: UUID,
    participantId: UUID,
    start: Annotated[date, Query(alias="from")],
    to: date,
):
    e = c.enrollment(study=studyId, person=participantId)
    require(0 <= (to - start).days < 366)
    days = {
        (start + timedelta(days=n), kind): {
            "experimentDate": start + timedelta(days=n),
            "sessionType": kind,
            "expectedCount": None,
            "sessions": [],
        }
        for n in range((to - start).days + 1)
        for kind in ["FOCUS", "SLEEP"]
    }
    for row in c.all(
        """SELECT * FROM expected_sessions WHERE study_participant_id=%s
                        AND experiment_date BETWEEN %s AND %s""",
        e["id"],
        start,
        to,
    ):
        days[row["experiment_date"], row["session_type"]]["expectedCount"] = row[
            "expected_count"
        ]
    for r in c.all(
        """SELECT s.id,s.session_type,r.experiment_date,d.id selected_dataset_id,j.verdict,j.status,ch.run_id chosen,j.decision FROM sessions s
        LEFT JOIN current_choices ch ON ch.session_id=s.id
        LEFT JOIN datasets d ON d.id=s.selected_dataset_id AND d.state='AVAILABLE'
        LEFT JOIN LATERAL (SELECT qr.verdict,coalesce(a.status,q.status) AS status,
            (SELECT decision FROM reviews WHERE run_id=a.id ORDER BY created_at DESC LIMIT 1) AS decision FROM processing_runs q
           LEFT JOIN qc_reports qr ON qr.run_id=q.id LEFT JOIN processing_runs a ON a.depends_on_run_id=q.id
           WHERE q.kind='QC' AND q.dataset_id=d.id AND q.session_revision_id=s.current_revision_id
           ORDER BY q.created_at DESC LIMIT 1) j ON true
        JOIN session_revisions r ON r.id=s.current_revision_id WHERE s.study_participant_id=%s
        AND s.quarantined_at IS NULL AND s.archived_at IS NULL AND r.experiment_date BETWEEN %s AND %s""",
        e["id"],
        start,
        to,
    ):
        days[r["experiment_date"], r["session_type"]]["sessions"].append(
            {
                "sessionId": r["id"],
                "submitted": r["selected_dataset_id"] is not None,
                "qc": r["verdict"],
                "processing": r["status"],
                "reviewStatus": "ACCEPTED"
                if r["chosen"]
                else r["decision"] or "UNREVIEWED",
                "selected": bool(r["chosen"]),
            }
        )
    return {"days": list(days.values())}


@api.get("/survey-templates")
def templates(c: C):
    allowed(c.role == "PARTICIPANT")
    return c.all("SELECT kind,version,questions FROM survey_templates ORDER BY kind")


def check_answers(questions, answers):
    types = {key: t for key, _, t in questions}
    for key, v in answers.items():
        t = types.get(key)
        require(t and type(v) is not bool)
        if isinstance(t, int):
            require(type(v) is int and 1 <= v <= t)
        elif t == "time":
            require(
                isinstance(v, str) and re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", v)
            )
        elif t in ("hours", "minutes", "count"):
            require(
                type(v) in (int, float)
                and 0 <= v <= {"hours": 24, "minutes": 1440, "count": 1000}[t]
            )
            require(t == "hours" or type(v) is int)
        else:
            require(v in (["Có", "Không", "Chưa rõ"] if t == "yes" else t))
    require("help" not in answers or answers.get("audio") == "Có")
    if "times" in answers:
        require(
            (answers.get("awake") == "Có" and answers["times"] > 0)
            or (answers.get("awake") == "Không" and answers["times"] == 0)
        )


SURVEYS = """SELECT r.*,n.experiment_date,l.prior_id,l.session_revision_id,
    (l.session_revision_id IS DISTINCT FROM s.current_revision_id OR EXISTS(
        SELECT 1 FROM survey_responses x WHERE x.replaces_id=l.prior_id)) AS stale
    FROM survey_responses r LEFT JOIN survey_session_links l ON l.post_id=r.id
    LEFT JOIN sessions s ON s.id=r.session_id LEFT JOIN trial_nights n ON n.id=r.night_id
    WHERE r.enrollment_id=%s AND s.quarantined_at IS NULL """


@api.get("/enrollments/{id}/surveys")
def list_surveys(c: C, id: UUID):
    c.enrollment(eid=id)
    allowed(c.role == "PARTICIPANT")
    return [
        shape(r)
        for r in c.all(
            SURVEYS
            + """AND NOT EXISTS
        (SELECT 1 FROM survey_responses child WHERE child.replaces_id=r.id) ORDER BY r.recorded_at""",
            id,
        )
    ]


@api.post("/enrollments/{id}/surveys", status_code=201)
def save_survey(c: C, id: UUID, data: m.Survey):
    e = c.enrollment(eid=id)
    allowed(c.role == "PARTICIPANT")
    c.writable(e)
    rid = c.replay(data)
    if rid:
        return shape(found(c.one(SURVEYS + " AND r.id=%s", id, rid)))
    t = found(
        c.one(
            "SELECT * FROM survey_templates WHERE kind=%s AND version=%s",
            data.kind,
            data.templateVersion,
        )
    )
    check_answers(t["questions"], data.answers)
    post = data.kind in ("FOCUS", "SLEEP")
    require(post == bool(data.sessionId) and (post or not data.priorId))
    require((data.kind == "BASELINE") == (data.experimentDate is None))
    revision_id = nid = None
    version = 1
    if data.replacesId:
        old = found(c.one(SURVEYS + " AND r.id=%s", id, data.replacesId))
        conflict(old["kind"] == data.kind and old["session_id"] == data.sessionId)
        version = old["revision_no"] + 1
    if post:
        s = found(
            c.one(
                """SELECT s.session_type,r.* FROM sessions s JOIN session_revisions r
            ON r.id=s.current_revision_id WHERE s.id=%s AND s.study_participant_id=%s
            AND s.quarantined_at IS NULL AND s.archived_at IS NULL""",
                data.sessionId,
                id,
            )
        )
        require(
            data.kind == s["session_type"]
            and data.experimentDate == s["experiment_date"]
        )
        require(
            not (s["ended_at"] or s["started_at"])
            or data.recordedAt >= (s["ended_at"] or s["started_at"]),
            422,
            "EARLY",
            "Thời điểm điền phải từ lúc kết thúc phiên.",
        )
        nid, revision_id = s["night_id"], s["id"]
        if data.priorId:
            prior = found(
                c.one(
                    """SELECT recorded_at FROM survey_responses r WHERE r.enrollment_id=%s
                AND r.kind='PRE' AND r.id=%s AND NOT EXISTS
                (SELECT 1 FROM survey_responses child WHERE child.replaces_id=r.id)""",
                    id,
                    data.priorId,
                )
            )
            require(
                s["started_at"]
                and timedelta()
                <= s["started_at"] - prior["recorded_at"]
                <= timedelta(hours=6),
                422,
                "PRIOR_WINDOW",
                "Cần phiếu trong 6 giờ trước phiên. Có thể lưu chưa ghép.",
            )
    elif data.experimentDate:
        nid = night(c, id, data.experimentDate)
    rid = c.one(
        """INSERT INTO survey_responses(enrollment_id,night_id,session_id,kind,template_version,
        submitted_by,recorded_at,answers,replaces_id,revision_no) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        RETURNING id""",
        id,
        nid,
        data.sessionId,
        data.kind,
        data.templateVersion,
        c.uid,
        data.recordedAt,
        Jsonb(data.answers),
        data.replacesId,
        version,
    )["id"]
    if post:
        c.run(
            "INSERT INTO survey_session_links VALUES(%s,%s,%s,%s)",
            rid,
            data.priorId,
            revision_id,
            "EXPLICIT" if data.priorId else "UNPAIRED",
        )
    c.complete(rid)
    c.audit("SURVEY", "response", rid, version=version)
    return shape(c.one(SURVEYS + " AND r.id=%s", id, rid))


@api.patch("/studies/{id}")
def rename(c: C, id: UUID, data: m.StudyEdit):
    c.admin()
    if not c.replay(data):
        conflict(
            c.run(
                """UPDATE studies SET name=%s,version=version+1 WHERE id=%s AND version=%s""",
                data.name,
                id,
                data.version,
            ).rowcount
        )
        c.audit("RENAME", "study", id)
        c.complete(id)
    return shape(c.one("SELECT * FROM studies WHERE id=%s", id))


reporting.install(api)
exporting.install(api)
profiles.install(api)


uploads.install(api)
results.install(api)
app.include_router(api)
if (db.ROOT / "web" / "dist").is_dir():
    app.mount("/", StaticFiles(directory=db.ROOT / "web" / "dist", html=True))
