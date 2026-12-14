"""Authenticated upload, recovery, version and reference endpoints."""

import hmac
import time
from datetime import UTC, date, datetime
from typing import Annotated, Literal
from uuid import UUID, uuid4

from anyio import from_thread
from fastapi import Query
from fastapi.responses import FileResponse
from psycopg.types.json import Jsonb
from pydantic import Field

from . import models as m
from . import storage, verifier

Hash = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class Observation(m.Input):
    referenceDate: date | None = None
    notes: str | None = Field(default=None, min_length=1, max_length=2000)
    metricCode: m.Code | None = None
    originalLabel: str | None = Field(default=None, min_length=1, max_length=200)
    reportedValue: float | None = None
    reportedUnit: str | None = Field(default=None, min_length=1, max_length=48)


class Reference(Observation):
    fileId: UUID | None = None
    source: Literal["APP_SCREENSHOT", "MANUAL_NOTE"]


class Upload(m.Input):
    purpose: Literal["RAW", "REFERENCE", "SART"]
    filename: str = Field(min_length=1, max_length=255, pattern=r"^[^/\\\x00-\x1f]+$")
    byteSize: int = Field(ge=1, strict=True)
    mediaType: str
    schemaVersion: m.Code | None = None
    expectedSha256: Hash | None = None
    reference: Observation | None = None


class Numbers(m.Input):
    partNumbers: list[Annotated[int, Field(ge=1, le=10000)]] = Field(
        min_length=1, max_length=2
    )


class Finish(m.Input):
    expectedSha256: Hash | None = None


class Selection(m.Decision):
    datasetId: UUID


def signature(c, id, n, until):
    return hmac.digest(c.token.encode(), f"{id}:{n}:{until}".encode(), "sha256").hex()


def describe(u):
    status = u["status"]
    entries = []
    if status in ("INITIATED", "UPLOADING"):
        if u["expires_at"] <= datetime.now(UTC):
            status = "EXPIRED"
        else:
            entries = storage.parts(u)
    return {
        "id": u["id"],
        "sessionId": u["session_id"],
        "purpose": u["purpose"],
        "filename": u["original_name"],
        "byteSize": u["expected_size"],
        "expectedSha256": u["expected_sha256"],
        "expiresAt": u["expires_at"],
        "status": status,
        "partSize": u["part_size"],
        "parts": entries,
        "fileId": u["file_object_id"],
        "datasetId": u["dataset_id"],
        "qcRunId": u["qc_run_id"],
        "errorCode": u["error_code"],
        "reference": u["reference_json"],
    }


def file_info(f):
    return {
        "id": f["id"],
        "filename": f["original_name"],
        "byteSize": f["byte_size"],
        "mediaType": f["media_type"],
        "sha256": f["sha256"],
        "purpose": f["purpose"],
        "storageStatus": f["storage_status"],
        "uploadedBy": f["uploaded_by"],
        "uploader": f["username"],
        "uploadedAt": f["created_at"],
    }


UPLOAD_SQL = """SELECT u.*,d.id dataset_id FROM uploads u LEFT JOIN datasets d ON d.raw_file_id=u.file_object_id
              WHERE u.uploader_id=%s """
FILE_SQL = """SELECT f.*,u.username FROM file_objects f JOIN users u ON u.id=f.uploaded_by WHERE f.id=%s"""


def install(api):
    from .app import (
        C,
        Problem,
        Size,
        allowed,
        conflict,
        detail,
        found,
        get_session,
        require,
        shape,
    )

    def access(c, sid):
        e, s = get_session(c, sid)
        c.writable(e)
        conflict(not s["archived_at"])
        return e, s

    def owned(c, id):
        row = found(
            c.one(
                "SELECT session_id FROM uploads WHERE id=%s AND uploader_id=%s",
                id,
                c.uid,
            )
        )
        e, s = access(c, row["session_id"])
        u = found(c.one(UPLOAD_SQL + " AND u.id=%s FOR UPDATE OF u", c.uid, id))
        return e, s, u

    def active(u):
        require(
            u["status"] != "EXPIRED" and u["expires_at"] > datetime.now(UTC),
            410,
            "UPLOAD_EXPIRED",
            "Lượt tải đã hết hạn. Vui lòng tạo lượt mới.",
        )
        conflict(u["status"] in ("INITIATED", "UPLOADING"))

    @api.get("/sessions/{id}/uploads")
    def pending(c: C, id: UUID):
        access(c, id)
        rows = c.all(
            UPLOAD_SQL
            + """ AND u.session_id=%s AND
          (u.status='COMPLETING' OR (u.status IN ('INITIATED','UPLOADING') AND u.expires_at>now())
           OR (u.status='FAILED' AND u.accepted_at>now()-interval '1 day'))
          ORDER BY u.expires_at DESC FOR SHARE OF u""",
            c.uid,
            id,
        )
        return {"items": [describe(u) for u in rows], "limits": storage.LIMITS}

    @api.post("/sessions/{id}/uploads", status_code=201)
    def create(c: C, id: UUID, data: Upload):
        _, s = access(c, id)
        raw = data.purpose in ("RAW", "SART")
        if data.purpose == "SART":
            require(
                s["session_type"] == "FOCUS" and data.schemaVersion == "sart2-v1",
                422,
                "SART_FOCUS",
                "CSV SART2 cần gắn vào phiên Focus.",
            )
        require(
            data.byteSize <= storage.LIMITS[data.purpose],
            413,
            "FILE_TOO_LARGE",
            "Tệp vượt giới hạn dung lượng.",
        )
        ext = data.filename.lower().rsplit(".", 1)
        types = (
            {"csv": ("text/csv", "application/octet-stream")}
            if raw
            else {
                "jpg": ("image/jpeg",),
                "jpeg": ("image/jpeg",),
                "png": ("image/png",),
            }
        )
        require(
            len(ext) == 2 and data.mediaType in types.get(ext[1], ()),
            415,
            "MEDIA_TYPE",
            "Chỉ nhận CSV, PNG hoặc JPEG.",
        )
        require(
            (data.schemaVersion and not data.reference)
            if raw
            else not data.schemaVersion
        )
        uid = c.replay(data)
        if not uid:
            c.one("SELECT id FROM users WHERE id=%s FOR UPDATE", c.uid)
            used = c.one(
                """SELECT count(*) n,coalesce(sum(expected_size),0) total FROM uploads
                WHERE uploader_id=%s AND (status='COMPLETING' OR (status IN ('UPLOADING','INITIATED') AND expires_at>now()))""",
                c.uid,
            )
            require(
                used["n"] < 12 and used["total"] + data.byteSize <= 3 * 1024**3,
                429,
                "QUOTA",
                "Hãy hoàn tất hoặc hủy bớt lượt tải dở.",
            )
            uid = uuid4()
            c.run(
                """INSERT INTO uploads(id,session_id,uploader_id,purpose,storage_upload_id,expected_size,
                expected_sha256,part_size,expires_at,status,idempotency_key,original_name,media_type,schema_version,reference_json)
                VALUES(%s,%s,%s,%s,%s,%s,%s,%s,now()+interval '24 hours','INITIATED',%s,%s,%s,%s,%s)""",
                uid,
                id,
                c.uid,
                data.purpose,
                str(uid),
                data.byteSize,
                data.expectedSha256,
                storage.PART,
                c.request_key[2],
                data.filename,
                data.mediaType,
                data.schemaVersion,
                Jsonb(data.reference.model_dump(mode="json"))
                if data.reference
                else None,
            )
            c.audit(
                "UPLOAD_START", "upload", uid, sessionId=str(id), byteSize=data.byteSize
            )
            c.complete(uid)
        return describe(owned(c, uid)[2])

    @api.get("/uploads/{id}")
    def status(c: C, id: UUID):
        return describe(owned(c, id)[2])

    @api.post("/uploads/{id}/part-urls")
    def urls(c: C, id: UUID, data: Numbers):
        _, _, u = owned(c, id)
        active(u)
        require(
            len(set(data.partNumbers)) == len(data.partNumbers)
            and max(data.partNumbers) <= storage.count(u)
        )
        until = min(int(time.time()) + 300, int(u["expires_at"].timestamp()))
        base = str(c.req.base_url) + f"api/v1/uploads/{id}/parts/"
        return {
            "items": [
                {
                    "partNumber": n,
                    "url": base
                    + f"{n}?until={until}&sig="
                    + signature(c, id, n, until),
                    "expiresAt": datetime.fromtimestamp(until, UTC),
                }
                for n in data.partNumbers
            ]
        }

    @api.put("/uploads/{id}/parts/{n}")
    def part(c: C, id: UUID, n: int, until: int, sig: str):
        allowed(
            until > time.time()
            and sig.isascii()
            and hmac.compare_digest(signature(c, id, n, until), sig)
        )
        row = found(
            c.one("SELECT * FROM uploads WHERE id=%s AND uploader_id=%s", id, c.uid)
        )
        require(1 <= n <= storage.count(row))
        size = storage.length(row, n)
        require(
            c.req.headers.get("content-length") == str(size),
            422,
            "SIZE_MISMATCH",
            "Sai kích thước phần tải.",
        )

        async def read():
            data = bytearray()
            async for chunk in c.req.stream():
                require(
                    len(data) + len(chunk) <= size,
                    413,
                    "SIZE_MISMATCH",
                    "Phần tải quá lớn.",
                )
                data.extend(chunk)
            require(len(data) == size, 422, "SIZE_MISMATCH", "Thiếu dữ liệu.")
            return data

        data = from_thread.run(read)
        _, _, u = owned(c, id)
        active(u)
        try:
            tag = storage.store(u, n, data)
        except storage.Rejected as exc:
            raise Problem(
                409, str(exc), "Nội dung khác phần đã lưu. Hãy chọn lại đúng tệp."
            ) from exc
        c.run(
            "UPDATE uploads SET status='UPLOADING',expires_at=clock_timestamp()+interval '24 hours' WHERE id=%s",
            id,
        )
        return {"partNumber": n, "byteSize": size, "etag": tag}

    @api.post("/uploads/{id}/abort")
    def abort(c: C, id: UUID, data: m.Revoke):
        _, _, u = owned(c, id)
        if not c.replay(data):
            active(u)
            c.run("UPDATE uploads SET status='ABORTED' WHERE id=%s", id)
            c.audit("UPLOAD_ABORT", "upload", id, reason=data.reason)
            c.complete(id)
        return describe(owned(c, id)[2])

    @api.post("/uploads/{id}/complete", status_code=202)
    def finish(c: C, id: UUID, data: Finish | None = None):
        data = data or Finish()
        e, s, u = owned(c, id)
        repeated = c.replay(data)
        conflict(
            not data.expectedSha256
            or not u["expected_sha256"]
            or data.expectedSha256 == u["expected_sha256"]
        )
        if not repeated and u["status"] not in ("COMPLETING", "COMPLETED"):
            active(u)
            require(
                storage.complete(u, storage.parts(u)),
                422,
                "INCOMPLETE",
                "Còn thiếu phần tải. Hãy chọn lại đúng tệp để tiếp tục.",
            )
            profile = found(
                c.one(
                    """SELECT default_profile_id FROM study_analysis_policies
                 WHERE study_id=%s AND session_type=%s""",
                    e["study_id"],
                    s["session_type"],
                )
            )
            c.run(
                """UPDATE uploads SET status='COMPLETING',accepted_at=clock_timestamp(),
                revision_id=(SELECT current_revision_id FROM sessions WHERE id=%s),
                profile_id=%s,expected_sha256=coalesce(expected_sha256,%s) WHERE id=%s""",
                s["id"],
                profile["default_profile_id"],
                data.expectedSha256,
                id,
            )
            c.audit("UPLOAD_ACCEPT", "upload", id, sessionId=str(s["id"]))
        c.complete(id)
        return describe(owned(c, id)[2])

    def fetch_file(c, id):
        f = found(
            c.one(
                FILE_SQL + " AND f.session_id IS NOT NULL AND f.purpose<>'ARTIFACT'", id
            )
        )
        e, _ = get_session(c, f["session_id"])
        return f, e

    @api.get("/files/{id}")
    def info(c: C, id: UUID):
        return file_info(fetch_file(c, id)[0])

    @api.get("/files/{id}/download")
    def download(c: C, id: UUID):
        from . import exporting

        report = c.one(exporting.REQUEST + " WHERE x.file_id=%s", id)
        if report:
            return exporting.download(c, report)
        f, _ = fetch_file(c, id)
        conflict(f["storage_status"] == "READY")
        path = storage.ROOT / "files" / str(UUID(f["object_key"]))
        found(path.is_file())
        c.audit("DOWNLOAD", "file", id)
        return FileResponse(
            path, filename=f["original_name"], media_type=f["media_type"]
        )

    @api.get("/sessions/{id}/sart")
    def sart_reports(c: C, id: UUID):
        get_session(c, id)
        return [
            {"file": file_info(f), "summary": f["summary"]}
            for f in c.all(
                """
            SELECT f.*,u.username,s.summary FROM sart_reports s JOIN file_objects f ON f.id=s.file_id
            JOIN users u ON u.id=f.uploaded_by WHERE f.session_id=%s AND f.storage_status='READY'
            ORDER BY f.created_at DESC""",
                id,
            )
        ]

    @api.get("/sessions/{id}/datasets")
    def datasets(
        c: C, id: UUID, page: Annotated[int, Query(ge=0)] = 0, size: Size = 50
    ):
        get_session(c, id)
        rows = c.all(
            """SELECT d.* FROM datasets d
             WHERE d.session_id=%s ORDER BY d.version_no DESC LIMIT %s OFFSET %s""",
            id,
            size,
            page * size,
        )
        items = []
        for r in rows:
            r.pop("purpose")
            f = c.one(FILE_SQL, r.pop("raw_file_id"))
            items.append({**shape(r), "rawFile": file_info(f)})
        return {
            "items": items,
            "total": c.one("SELECT count(*) n FROM datasets WHERE session_id=%s", id)[
                "n"
            ],
            "page": page,
            "size": size,
        }

    @api.post("/sessions/{id}/select-dataset")
    def select(c: C, id: UUID, data: Selection):
        access(c, id)
        if not c.replay(data):
            s = c.one("SELECT * FROM sessions WHERE id=%s FOR UPDATE", id)
            conflict(s["version"] == data.version)
            row = found(
                c.one(
                    """SELECT coalesce(canonical_dataset_id,id) chosen FROM datasets
                WHERE id=%s AND session_id=%s AND state IN ('AVAILABLE','DUPLICATE')""",
                    data.datasetId,
                    id,
                )
            )
            chosen = row["chosen"]
            if s["selected_dataset_id"] != chosen:
                c.run(
                    "UPDATE sessions SET selected_dataset_id=%s,version=version+1 WHERE id=%s",
                    chosen,
                    id,
                )
                c.audit(
                    "SELECT_DATASET",
                    "session",
                    id,
                    previous=str(s["selected_dataset_id"]),
                    datasetId=str(chosen),
                    reason=data.reason,
                )
                verifier.enqueue(c.conn, {**s, "selected_dataset_id": chosen}, c.uid)
            c.complete(id)
        return detail(c, id)

    @api.post("/sessions/{id}/references", status_code=201)
    def create_reference(c: C, id: UUID, data: Reference):
        access(c, id)
        if data.source == "APP_SCREENSHOT":
            require(data.fileId)
        else:
            require(data.notes and data.notes.strip())
        if data.fileId:
            found(
                c.one(
                    """SELECT id FROM file_objects WHERE id=%s AND session_id=%s
                AND purpose='REFERENCE' AND storage_status='READY'""",
                    data.fileId,
                    id,
                )
            )
        saved = c.replay(data)
        if saved:
            return shape(
                c.one("SELECT * FROM reference_observations WHERE id=%s", saved)
            )
        row = verifier.reference(c.conn, id, c.uid, data.fileId, data.model_dump())
        c.audit("ADD_REFERENCE", "reference", row["id"], sessionId=str(id))
        c.complete(row["id"])
        return shape(row)

    @api.get("/sessions/{id}/references")
    def references(
        c: C, id: UUID, page: Annotated[int, Query(ge=0)] = 0, size: Size = 50
    ):
        get_session(c, id)
        rows = c.all(
            """SELECT r.* FROM reference_observations r LEFT JOIN file_objects f ON f.id=r.file_id
           WHERE r.session_id=%s ORDER BY f.created_at DESC,r.id LIMIT %s OFFSET %s""",
            id,
            size,
            page * size,
        )
        return {
            "items": [
                {
                    **shape(r),
                    "file": file_info(c.one(FILE_SQL, r["file_id"]))
                    if r["file_id"]
                    else None,
                }
                for r in rows
            ],
            "total": c.one(
                "SELECT count(*) n FROM reference_observations WHERE session_id=%s", id
            )["n"],
            "page": page,
            "size": size,
        }
