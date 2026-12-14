"""Scope all analysis operations through the owning trial session."""

from typing import Annotated, Literal
from uuid import UUID

from fastapi import Query

from . import analysis, reporting, verifier, worker
from . import models as m


class Check(m.Input):
    sessionRevisionId: UUID
    profileId: UUID


class Analyze(Check):
    qcRunId: UUID


def latest(c, s):
    if not s["selected_dataset_id"]:
        return {}
    row = c.one(
        """SELECT q.id AS qc,a.id AS analysis,qr.verdict,coalesce(a.status,q.status) AS status,
        coalesce(a.stage,q.stage) AS stage,coalesce(a.progress,q.progress) AS progress
        FROM processing_runs q LEFT JOIN processing_runs a ON a.depends_on_run_id=q.id
        LEFT JOIN qc_reports qr ON qr.run_id=q.id
        WHERE q.kind='QC' AND q.dataset_id=%s AND q.session_revision_id=%s
        ORDER BY q.created_at DESC LIMIT 1""",
        s["selected_dataset_id"],
        s["current_revision_id"],
    )
    return row or {}


def status(row, s):
    return {
        "runId": row["id"],
        "status": row["status"],
        "stage": row["stage"],
        "progress": row["progress"],
        "attempt": row["attempt_no"],
        "kind": row["kind"],
        "profileId": row["profile_id"],
        "errorCode": row["error_code"],
        "datasetId": row["dataset_id"],
        "sessionRevisionId": row["session_revision_id"],
        "stale": s["current_revision_id"] != row["session_revision_id"]
        or s["selected_dataset_id"] != row["dataset_id"],
        "createdAt": row["created_at"],
        "qcRunId": row["depends_on_run_id"],
    }


def cancel_job(c, r):
    if r["status"] == "RUNNING":
        worker.end_attempt(c.conn, r, "CANCELED")
    c.run(
        """UPDATE processing_runs SET status='CANCELED',lease_owner=NULL,lease_expires_at=NULL,
        stage='CANCELED',error_code=NULL WHERE id=%s""",
        r["id"],
    )


def install(api):
    from .app import (
        C,
        allowed,
        conflict,
        found,
        get_session,
        list_surveys,
        require,
    )

    def authorize(c, e, s):
        conflict(
            not s["archived_at"]
            and e["active"]
            and (
                e["status"] == "RUNNING"
                or (e["status"] == "CLOSED" and c.role != "PARTICIPANT")
            )
        )

    def run(c, id, kind=None, write=False):
        sid = found(
            c.one(
                "SELECT session_id FROM processing_runs WHERE id=%s AND kind IN ('QC','ANALYSIS')",
                id,
            )
        )["session_id"]
        e, s = get_session(c, sid)
        if write:
            authorize(c, e, s)
        row = found(
            c.one(
                "SELECT * FROM processing_runs WHERE id=%s"
                + (" FOR UPDATE" if write else ""),
                id,
            )
        )
        if kind:
            conflict(row["kind"] == kind and row["status"] == "SUCCEEDED")
        return row, s

    @api.get("/sessions/{id}/runs")
    def history(c: C, id: UUID):
        _, s = get_session(c, id)
        rows = c.all(
            """SELECT r.*,d.version_no,v.revision_no,qr.verdict,pr.code,pr.version_no profile_version FROM processing_runs r JOIN analysis_profiles pr ON pr.id=r.profile_id
            JOIN datasets d ON d.id=r.dataset_id JOIN session_revisions v ON v.id=r.session_revision_id
            LEFT JOIN qc_reports qr ON qr.run_id=r.id WHERE r.session_id=%s ORDER BY r.created_at DESC""",
            id,
        )
        return [
            {
                **status(row, s),
                "datasetVersion": row["version_no"],
                "profileName": row["code"],
                "profileVersion": row["profile_version"],
                "metadataRevision": row["revision_no"],
                "verdict": row["verdict"],
            }
            for row in rows
        ]

    @api.get("/runs/{id}")
    def detail(c: C, id: UUID):
        return status(*run(c, id))

    @api.get("/runs/{id}/qc-report")
    def report(c: C, id: UUID):
        r, _ = run(c, id, "QC")
        qc = r["result_summary"]
        return {
            "runId": id,
            **qc,
            "clockAssumptions": [
                "Đối chiếu hai mốc đã xác nhận, chênh lệch mỗi đầu dưới 60 giây."
            ],
        }

    @api.get("/runs/{id}/results")
    def results(c: C, id: UUID):
        r, _ = run(c, id, "ANALYSIS")
        metrics = []
        for row in c.all(
            "SELECT * FROM metric_results WHERE run_id=%s ORDER BY metric_code", id
        ):
            item = {
                "code": row["metric_code"],
                "unit": row["unit"],
                "status": row["status"],
                "value": row["value_json"]
                if row["value_json"] is not None
                else row["value_numeric"],
            }
            if row["n_used"] is not None:
                item.update(nUsed=row["n_used"], nExcluded=row["n_excluded"])
            if row["reason_code"]:
                item["reasonCode"] = row["reason_code"]
            metrics.append(item)
        return {
            "runId": id,
            "reviewStatus": (reporting.latest_review(c, id) or {}).get(
                "decision", "UNREVIEWED"
            ),
            "metrics": metrics,
            **r["result_summary"],
        }

    @api.get("/runs/{id}/signal")
    def signal(
        c: C,
        id: UUID,
        channel: Literal["ch1", "ch2"],
        start: Annotated[int, Query(alias="from", ge=0)],
        to: int,
        axis: Literal["sampleIndex", "elapsedSeconds"] = "sampleIndex",
        maxBuckets: Annotated[int, Query(ge=1, le=5000)] = 1000,
    ):
        run(c, id, "ANALYSIS")
        require(
            axis == "sampleIndex",
            422,
            "TIMEBASE_UNRESOLVED",
            "Dùng thứ tự mẫu khi chưa biết nhịp lấy mẫu.",
        )
        f = found(
            c.one(
                """SELECT f.object_key,f.byte_size FROM result_artifacts a JOIN file_objects f ON f.id=a.file_id
            WHERE a.run_id=%s AND a.kind='SIGNAL_ENVELOPE' AND f.storage_status='READY'""",
                id,
            )
        )
        require(start <= to < f["byte_size"] // 16)
        path = worker.artifact_path(f["object_key"])
        require(
            path.exists() and path.stat().st_size == f["byte_size"],
            503,
            "MISSING_SIGNAL",
            "Không đọc được dữ liệu đồ thị.",
        )
        return {
            "runId": id,
            "channel": channel,
            "axis": axis,
            "downsampling": "MIN_MAX_MEAN",
            "unit": "raw",
            "sampleCount": to - start + 1,
            "buckets": analysis.envelope(path, channel, start, to, maxBuckets),
        }

    @api.get("/runs/{id}/label-timeline")
    def timeline(c: C, id: UUID):
        run(c, id, "ANALYSIS")
        return {
            "runId": id,
            "status": "NOT_COMPUTABLE",
            "reasonCode": "LABEL_MAPPING_AND_TIMEBASE_REQUIRED",
            "intervals": [],
        }

    def inputs(c, id, data):
        d = found(
            c.one(
                """SELECT session_id,coalesce(canonical_dataset_id,id) AS canonical FROM datasets
            WHERE id=%s AND state IN ('AVAILABLE','DUPLICATE')""",
                id,
            )
        )
        e, s = get_session(c, d["session_id"])
        authorize(c, e, s)
        s = c.one("SELECT * FROM sessions WHERE id=%s FOR UPDATE", s["id"])
        require(
            s["current_revision_id"] == data.sessionRevisionId,
            409,
            "STALE_QC",
            "Thông tin phiên đã thay đổi. Hãy kiểm tra lại.",
        )
        found(
            c.one(
                """SELECT id FROM analysis_profiles WHERE id=%s AND state='PUBLISHED' AND session_type=%s
            AND pipeline_name='descriptive' AND pipeline_version='1'""",
                data.profileId,
                s["session_type"],
            )
        )
        return {**s, "selected_dataset_id": d["canonical"]}

    @api.post("/datasets/{id}/check", status_code=202)
    def check(c: C, id: UUID, data: Check):
        s = inputs(c, id, data)
        rid = c.replay(data)
        if not rid:
            rid = verifier.enqueue(
                c.conn, s, c.uid, data.sessionRevisionId, data.profileId
            )
            c.complete(rid)
            c.audit("CHECK", "run", rid)
        return detail(c, rid)

    @api.post("/datasets/{id}/analyze", status_code=202)
    def analyze(c: C, id: UUID, data: Analyze):
        s = inputs(c, id, data)
        q = found(
            c.one(
                """SELECT * FROM processing_runs WHERE id=%s AND kind='QC' AND session_id=%s""",
                data.qcRunId,
                s["id"],
            )
        )
        require(
            q["session_revision_id"] == data.sessionRevisionId
            and q["profile_id"] == data.profileId
            and q["dataset_id"] == s["selected_dataset_id"],
            409,
            "STALE_QC",
            "Phiếu kiểm tra không thuộc đầu vào này.",
        )
        require(
            q["status"] == "SUCCEEDED" and q["result_summary"]["verdict"] != "BLOCKED",
            409,
            "QC_REQUIRED",
            "Cần khắc phục lỗi trước khi phân tích.",
        )
        rid = c.replay(data)
        if not rid:
            rid = worker.queue_analysis(c.conn, q, c.uid)
            c.complete(rid)
            c.audit("ANALYZE", "run", rid)
        return detail(c, rid)

    @api.post("/runs/{id}/cancel")
    def cancel(c: C, id: UUID, data: m.Revoke):
        r, _ = run(c, id, write=True)
        if not c.replay(data):
            conflict(r["status"] in ("QUEUED", "RUNNING"))
            cancel_job(c, r)
            c.audit("CANCEL", "run", id, reason=data.reason)
            c.complete(id)
        return detail(c, id)

    @api.post("/runs/{id}/retry", status_code=202)
    def retry(c: C, id: UUID, data: m.Revoke):
        r, _ = run(c, id, write=True)
        if not c.replay(data):
            conflict(
                r["status"] == "CANCELED"
                or (
                    r["status"] == "FAILED"
                    and r["error_code"] in ("STORAGE_OR_DB", "LEASE_LOST")
                )
            )
            c.run(
                """UPDATE processing_runs SET status='QUEUED',stage='QUEUED',progress=0,error_code=NULL,
                available_after=now(),attempt_limit=attempt_no+3 WHERE id=%s""",
                id,
            )
            c.complete(id)
            c.audit("RETRY", "run", id, reason=data.reason)
        return detail(c, id)

    def hide(c, id, data, quarantine):
        c.admin()
        _, s = get_session(c, id)
        if not c.replay(data):
            s = c.one("SELECT * FROM sessions WHERE id=%s FOR UPDATE", id)
            conflict(not s["quarantined_at"])
            if quarantine:
                c.run(
                    "UPDATE sessions SET quarantined_at=now(),quarantine_reason=%s WHERE id=%s",
                    data.reason,
                    id,
                )
            else:
                conflict(not s["archived_at"])
                c.run("UPDATE sessions SET archived_at=now() WHERE id=%s", id)
            for r in c.all(
                """SELECT * FROM processing_runs WHERE (session_id=%s OR id IN
                    (SELECT x.job_run_id FROM export_requests x JOIN export_run_inputs i ON i.export_request_id=x.id
                     JOIN processing_runs r ON r.id=i.analysis_run_id WHERE r.session_id=%s))
                   AND status IN ('QUEUED','RUNNING') ORDER BY created_at FOR UPDATE""",
                id,
                id,
            ):
                cancel_job(c, r)
            c.audit(
                "QUARANTINE" if quarantine else "ARCHIVE",
                "session",
                id,
                reason=data.reason,
                sessionCode=s["session_code"],
            )
            c.complete(id)
        return {
            "id": id,
            "quarantined": quarantine,
            "archived": not quarantine or bool(s["archived_at"]),
        }

    @api.post("/sessions/{id}/archive")
    def archive(c: C, id: UUID, data: m.Revoke):
        return hide(c, id, data, False)

    @api.post("/sessions/{id}/quarantine")
    def quarantine(c: C, id: UUID, data: m.Revoke):
        return hide(c, id, data, True)

    @api.get("/sessions/{id}/survey-summary")
    def survey_summary(c: C, id: UUID):
        e, s = get_session(c, id)
        allowed(c.role == "PARTICIPANT")
        rows = list_surveys(c, e["id"])
        post = next((r for r in rows if r["sessionId"] == id), None)
        pre = next((r for r in rows if post and r["id"] == post["priorId"]), None)
        base = next((r["answers"] for r in rows if r["kind"] == "BASELINE"), {})
        summary = {
            "sessionRevisionId": s["current_revision_id"],
            "postId": post["id"] if post else None,
            "priorId": post["priorId"] if post else None,
            "baselineMean": sum(base.values()) / 12 if len(base) == 12 else None,
        }
        if not post or post["stale"] or not pre:
            return {
                **summary,
                "status": "MISSING"
                if not post
                else "STALE"
                if post["stale"]
                else "UNPAIRED",
            }
        before, after = pre["answers"], post["answers"]
        delta = None
        if "focus" in before and "now" in after:
            delta = after["now"] - before["focus"]
        return {
            **summary,
            "status": "PAIRED",
            "focusDelta": delta,
            "before": {
                k: before[k]
                for k in ("focus", "sleepiness", "stress", "fatigue")
                if k in before
            },
            "after": {
                k: after[k]
                for k in ("now", "focus", "quality", "times", "comfort")
                if k in after
            },
        }
