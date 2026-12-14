"""Exports retain approval evidence, while access is always checked live."""

from hashlib import sha256
from typing import Literal
from uuid import UUID, uuid4

from fastapi.responses import FileResponse
from psycopg.types.json import Jsonb
from pydantic import AwareDatetime, Field

from . import db, render, storage
from . import models as m


class Export(m.Input):
    runIds: list[UUID] = Field(min_length=1, max_length=100)
    format: Literal["csv", "xlsx", "pdf"]
    preview: bool = False
    historical: bool = False
    asOf: AwareDatetime | None = None
    note: str = Field(default="", max_length=500)


MEDIA = {
    "CSV": "text/csv",
    "XLSX": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "PDF": "application/pdf",
}
REQUEST = """SELECT x.*,r.status,r.progress,r.error_code,r.attempt_no,f.object_key,f.media_type,f.original_name
    FROM export_requests x JOIN processing_runs r ON r.id=x.job_run_id LEFT JOIN file_objects f ON f.id=x.file_id """


def access(conn, uid, ids):
    rows = conn.execute(
        """SELECT r.id,s.id AS sid,s.selected_dataset_id=r.dataset_id AND s.current_revision_id=r.session_revision_id AS matches,
            choice.selection_id,last_review.id AS review_id
        FROM processing_runs r JOIN sessions s ON s.id=r.session_id
        JOIN study_participants e ON e.id=s.study_participant_id JOIN participants p ON p.id=e.participant_id
        JOIN users u ON u.id=%s AND u.active AND NOT u.must_change_password
        LEFT JOIN current_choices choice ON choice.run_id=r.id
        LEFT JOIN LATERAL(SELECT id FROM reviews WHERE run_id=r.id ORDER BY created_at DESC LIMIT 1) last_review ON true
        WHERE r.id=ANY(%s) AND r.kind='ANALYSIS' AND r.status='SUCCEEDED'
          AND s.quarantined_at IS NULL AND s.archived_at IS NULL AND
          (u.role='ADMIN' OR (p.active AND e.active AND u.role='PARTICIPANT' AND p.linked_user_id=u.id))""",
        (uid, ids),
    ).fetchall()
    return {r["id"]: r for r in rows} if len(rows) == len(ids) else {}


def permitted(conn, x):
    return access(
        conn,
        x["requested_by"],
        [UUID(i["runId"]) for i in x["input_snapshot"]["items"]],
    )


def changed(x, live):
    for item in x["input_snapshot"]["items"]:
        row = live[UUID(item["runId"])]
        if (
            not row["matches"]
            or item["reviewId"] != optional(row["review_id"])
            or item["selectionId"] != optional(row["selection_id"])
        ):
            return True
    return False


def optional(v):
    return str(v) if v else None


def snapshot(c, data, now):
    from .app import conflict, require

    at = data.asOf or now
    require(
        not (data.preview and data.historical)
        and data.historical == (data.asOf is not None)
        and at <= now
    )
    require(len(set(data.runIds)) == len(data.runIds))
    # Lock in stable order so a multi-session export sees one consistent set of decisions.
    c.all(
        """SELECT s.id FROM sessions s JOIN processing_runs r ON r.session_id=s.id WHERE r.id=ANY(%s)
             ORDER BY s.id FOR SHARE OF s""",
        data.runIds,
    )
    live = access(c.conn, c.uid, data.runIds)
    require(live, 403, "EXPORT_SCOPE", "Không có quyền xuất toàn bộ các phiên đã chọn.")
    items = []
    for rid in data.runIds:
        row = c.one(
            """SELECT r.result_summary->'provenance' prov,r.session_type,s.session_code,p.participant_code,
                st.code,v.experiment_date,v.metadata_json->'audio'->>'condition' cond,q.verdict,
                rev.id review_id,rev.reason,rev.decision,u.username,sel.id selection_id,sel.reason chosen_reason,
                (SELECT decision FROM reviews WHERE run_id=r.id ORDER BY created_at DESC LIMIT 1) latest
            FROM processing_runs r JOIN sessions s ON s.id=r.session_id
            JOIN session_revisions v ON v.id=r.session_revision_id
            JOIN study_participants e ON e.id=s.study_participant_id JOIN studies st ON st.id=e.study_id
            JOIN participants p ON p.id=e.participant_id JOIN qc_reports q ON q.run_id=r.depends_on_run_id
            LEFT JOIN LATERAL (SELECT * FROM reviews WHERE run_id=r.id AND created_at<=%s ORDER BY created_at DESC LIMIT 1) rev ON true
            LEFT JOIN users u ON u.id=rev.reviewer_id
            LEFT JOIN LATERAL (SELECT x.id,x.reason FROM result_selections x
               JOIN selection_periods period ON period.selection_id=x.id
               WHERE x.run_id=r.id AND period.review_id=rev.id AND x.created_at<=%s
               AND (period.ended_at IS NULL OR period.ended_at>%s) LIMIT 1) sel ON true WHERE r.id=%s""",
            at,
            at,
            at,
            rid,
        )
        if not data.preview:
            require(
                row["decision"] == "ACCEPTED" and row["selection_id"],
                409,
                "NOT_SELECTED",
                "Cần kết quả đã duyệt và được chọn tại mốc báo cáo.",
            )
            if not data.historical:
                conflict(live[rid]["selection_id"] == row["selection_id"])
        p = row["prov"]
        items.append(
            {
                "runId": str(rid),
                "person": row["participant_code"],
                "study": row["code"],
                "session": row["session_code"],
                "date": str(row["experiment_date"]),
                "kind": row["session_type"],
                "condition": row["cond"],
                "method": p["pipeline"] + " v" + str(p["pipelineVersion"]),
                "profile": p["profile"] + " v" + str(p["profileVersion"]),
                "csv": p["datasetVersion"],
                "revision": p["metadataRevision"],
                "sha": p["sha256"],
                "digest": p["codeDigest"],
                "qc": row["verdict"],
                "decision": row["decision"] or "UNREVIEWED",
                "latest": row["latest"] or "UNREVIEWED",
                "reviewer": row["username"],
                "reviewId": optional(row["review_id"]),
                "reason": row["reason"],
                "selectionId": optional(row["selection_id"]),
                "selectionReason": row["chosen_reason"],
            }
        )
    return {
        "items": items,
        "note": data.note,
        "timestamp": now.isoformat(timespec="seconds"),
        "asOf": optional(data.asOf),
        "mode": "preview"
        if data.preview
        else "historical"
        if data.historical
        else "official",
    }


def describe(x, live):
    return {
        "exportId": x["id"],
        "fileId": x["file_id"],
        "runId": x["job_run_id"],
        "format": x["format"],
        "snapshotAt": x["snapshot_at"],
        "preview": x["preview"],
        "historical": x["historical"],
        "stale": changed(x, live),
        "status": x["status"],
        "errorCode": x["error_code"],
        "count": len(x["input_snapshot"]["items"]),
        "attempt": x["attempt_no"],
    }


def job_file(r):
    return storage.ROOT / "reports" / str(UUID(r["lease_owner"]))


def execute(r):
    from .analysis import Invalid
    from .worker import finish, guard, heartbeat

    with db.connect() as conn:
        x = conn.execute(REQUEST + " WHERE x.job_run_id=%s", (r["id"],)).fetchone()
        if not x or not permitted(conn, x):
            raise Invalid("EXPORT_SCOPE")
        snap = x["input_snapshot"]
        for item in snap["items"]:
            ms = conn.execute(
                """SELECT metric_code AS code,unit,status,value_numeric,value_json,
              n_used AS used,n_excluded AS excluded,reason_code AS reason FROM metric_results
              WHERE run_id=%s ORDER BY metric_code""",
                (UUID(item["runId"]),),
            ).fetchall()
            for metric in ms:
                n = metric.pop("value_numeric")
                obj = metric.pop("value_json")
                metric["value"] = obj if obj is not None else n
            item["metrics"] = ms
    path = job_file(r)
    path.parent.mkdir(parents=True, exist_ok=True)
    heartbeat(r, 30)
    try:
        render.write(snap, path, x["format"])
    except (ValueError, OverflowError, TypeError, ArithmeticError) as exc:
        raise Invalid("EXPORT_FORMAT") from exc
    with db.connect() as conn:
        guard(conn, r)
        if not permitted(conn, x):
            raise Invalid("EXPORT_SCOPE")
        with path.open("rb") as f:
            h = sha256()
            while chunk := f.read(1024 * 1024):
                h.update(chunk)
        fid = conn.execute(
            """INSERT INTO file_objects(object_key,original_name,byte_size,sha256,media_type,
          purpose,storage_status,uploaded_by) VALUES(%s,%s,%s,%s,%s,'ARTIFACT','READY',%s) RETURNING id""",
            (
                r["lease_owner"],
                "PulseLab-"
                + snap["mode"]
                + "-"
                + str(x["id"])[:8]
                + "."
                + x["format"].lower(),
                path.stat().st_size,
                h.hexdigest(),
                MEDIA[x["format"]],
                x["requested_by"],
            ),
        ).fetchone()["id"]
        conn.execute(
            "UPDATE export_requests SET file_id=%s WHERE id=%s", (fid, x["id"])
        )
        finish(conn, r, {"fileId": str(fid)})


def download(c, x):
    from .app import conflict, failure, found

    found(x and x["requested_by"] == c.uid)
    live = permitted(c.conn, x)
    if not live:
        c.audit("DENY_EXPORT_DOWNLOAD", "export", x["id"])
        return failure(
            c.req,
            403,
            "EXPORT_SCOPE",
            "Quyền truy cập đã thay đổi. Không thể tải báo cáo.",
        )
    conflict(x["status"] == "SUCCEEDED" and x["file_id"])
    path = storage.ROOT / "reports" / str(UUID(x["object_key"]))
    found(path.is_file())
    stale = changed(x, live)
    c.audit("DOWNLOAD_EXPORT", "export", x["id"], stale=stale)
    return FileResponse(
        path,
        media_type=x["media_type"],
        filename=("Luu-tru-" if stale else "") + x["original_name"],
        headers={"X-Report-Stale": str(stale).lower()},
    )


def install(api):
    from .app import C, allowed, conflict, found, require

    def get(c, id):
        x = found(c.one(REQUEST + " WHERE x.id=%s AND x.requested_by=%s", id, c.uid))
        live = permitted(c.conn, x)
        allowed(live)
        return describe(x, live)

    @api.post("/exports", status_code=202)
    def request(c: C, data: Export):
        require(all(ord(ch) >= 32 or ch in "\n\t\r" for ch in data.note))
        eid = c.replay(data)
        if not eid:
            now = c.one("SELECT clock_timestamp() AS ts")["ts"]
            snap = snapshot(c, data, now)
            eid = uuid4()
            job = c.one(
                """INSERT INTO processing_runs(kind,fingerprint,stage,requested_by)
                 VALUES('EXPORT',%s,'PENDING_EXPORT',%s) RETURNING id""",
                db.digest("EXPORT:" + str(eid)),
                c.uid,
            )["id"]
            c.run(
                """INSERT INTO export_requests(id,job_run_id,requested_by,format,preview,historical,input_snapshot,snapshot_at)
                VALUES(%s,%s,%s,%s,%s,%s,%s,%s)""",
                eid,
                job,
                c.uid,
                data.format.upper(),
                data.preview,
                data.historical,
                Jsonb(snap),
                now,
            )
            for rid in data.runIds:
                c.run(
                    "INSERT INTO export_run_inputs(export_request_id,analysis_run_id) VALUES(%s,%s)",
                    eid,
                    rid,
                )
            c.complete(eid)
            c.audit(
                "REQUEST_EXPORT",
                "export",
                eid,
                mode=snap["mode"],
                count=len(data.runIds),
            )
        return get(c, eid)

    @api.get("/exports")
    def history(c: C):
        rows = c.all(
            REQUEST + " WHERE x.requested_by=%s ORDER BY x.snapshot_at DESC LIMIT 50",
            c.uid,
        )
        return [describe(x, live) for x in rows if (live := permitted(c.conn, x))]

    @api.get("/exports/{id}")
    def read(c: C, id: UUID):
        return get(c, id)

    @api.get("/exports/{id}/download")
    def fetch(c: C, id: UUID):
        return download(c, c.one(REQUEST + " WHERE x.id=%s", id))

    @api.post("/exports/{id}/cancel")
    def cancel(c: C, id: UUID, data: m.Revoke):
        from .results import cancel_job

        x = get(c, id)
        r = c.one("SELECT * FROM processing_runs WHERE id=%s FOR UPDATE", x["runId"])
        if not c.replay(data):
            conflict(r["status"] in ("QUEUED", "RUNNING"))
            cancel_job(c, r)
            c.complete(id)
            c.audit("CANCEL_EXPORT", "export", id, reason=data.reason)
        return get(c, id)
