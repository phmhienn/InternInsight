"""Claim accepted uploads with PostgreSQL row locks. No process-local queue."""

import logging
import time
from uuid import uuid4

import psycopg
from psycopg.types.json import Jsonb

from . import db, sart, storage

logger = logging.getLogger(__name__)


def enqueue(conn, s, user, revision=None, profile=None):
    policy = conn.execute(
        """SELECT p.default_profile_id,p.auto_analyze FROM study_analysis_policies p
            JOIN study_participants e ON e.study_id=p.study_id
            WHERE e.id=%s AND p.session_type=%s""",
        (s["study_participant_id"], s["session_type"]),
    ).fetchone()
    profile = profile or policy["default_profile_id"]
    revision = revision or s["current_revision_id"]
    dataset = s["selected_dataset_id"]
    fingerprint = db.digest(f"QC:{dataset}:{revision}:{profile}")
    conn.execute(
        """INSERT INTO processing_runs(kind,session_id,session_type,dataset_id,
        session_revision_id,profile_id,fingerprint,stage,requested_by,auto_analyze)
        VALUES('QC',%s,%s,%s,%s,%s,%s,'PENDING_QC',%s,%s) ON CONFLICT(fingerprint) DO NOTHING""",
        (
            s["id"],
            s["session_type"],
            dataset,
            revision,
            profile,
            fingerprint,
            user,
            policy["auto_analyze"],
        ),
    )
    return conn.execute(
        "SELECT id FROM processing_runs WHERE fingerprint=%s", (fingerprint,)
    ).fetchone()["id"]


def reference(conn, sid, user, file_id, info):
    return conn.execute(
        """INSERT INTO reference_observations(session_id,entered_by,file_id,
        source,reference_date,metric_code,original_label,reported_value,reported_unit,notes)
        VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *""",
        (
            sid,
            user,
            file_id,
            info["source"],
            info.get("referenceDate"),
            info.get("metricCode"),
            info.get("originalLabel"),
            info.get("reportedValue"),
            info.get("reportedUnit"),
            info.get("notes"),
        ),
    ).fetchone()


def publish(conn, u, sha):
    sid, user = u["session_id"], u["uploader_id"]
    s = conn.execute("SELECT * FROM sessions WHERE id=%s FOR UPDATE", (sid,)).fetchone()
    if s["archived_at"] or s["quarantined_at"]:
        raise storage.Rejected("SESSION_LOCKED")
    file_id = conn.execute(
        """INSERT INTO file_objects(session_id,object_key,original_name,byte_size,
        sha256,media_type,purpose,storage_status,uploaded_by)
        VALUES(%s,%s,%s,%s,%s,%s,%s,'READY',%s) RETURNING id""",
        (
            sid,
            str(u["id"]),
            u["original_name"],
            u["expected_size"],
            sha,
            u["media_type"],
            u["purpose"],
            user,
        ),
    ).fetchone()["id"]
    qc = None
    if u["purpose"] == "SART":
        info = sart.report(storage.target(u))
        conn.execute(
            "INSERT INTO sart_reports(file_id,summary) VALUES(%s,%s)",
            (file_id, Jsonb(info)),
        )
    elif u["purpose"] == "REFERENCE":
        reference(
            conn,
            sid,
            user,
            file_id,
            {"source": "APP_SCREENSHOT", **(u["reference_json"] or {})},
        )
    else:
        original = conn.execute(
            """SELECT id FROM datasets WHERE session_id=%s
            AND verified_sha256=%s AND state='AVAILABLE'""",
            (sid, sha),
        ).fetchone()
        canonical = original["id"] if original else None
        state = "DUPLICATE" if canonical else "AVAILABLE"
        dataset = conn.execute(
            """INSERT INTO datasets(session_id,version_no,raw_file_id,
            schema_version,verified_sha256,canonical_dataset_id,state)
            SELECT %s,coalesce(max(version_no),0)+1,%s,%s,%s,%s,%s
            FROM datasets WHERE session_id=%s RETURNING id""",
            (sid, file_id, u["schema_version"], sha, canonical, state, sid),
        ).fetchone()["id"]
        selected = canonical or dataset
        first = s["selected_dataset_id"] is None
        if first:
            conn.execute(
                "UPDATE sessions SET selected_dataset_id=%s,version=version+1 WHERE id=%s",
                (selected, sid),
            )
        s["selected_dataset_id"] = selected
        qc = enqueue(conn, s, user, u["revision_id"], u["profile_id"])
        if first and u["revision_id"] != s["current_revision_id"]:
            enqueue(conn, s, user)
    conn.execute(
        """UPDATE uploads SET status='COMPLETED',file_object_id=%s,qc_run_id=%s,
        error_code=NULL WHERE id=%s""",
        (file_id, qc, u["id"]),
    )


def verify_one():
    with db.connect() as conn:
        u = conn.execute("""SELECT * FROM uploads WHERE status='COMPLETING'
            AND (retry_at IS NULL OR retry_at<=now()) ORDER BY accepted_at
            LIMIT 1 FOR UPDATE SKIP LOCKED""").fetchone()
        if not u:
            return False
        try:
            with conn.transaction():
                publish(conn, u, storage.assemble(u))
            action = "UPLOAD_VERIFIED"
        except storage.Rejected as exc:
            conn.execute(
                "UPDATE uploads SET status='FAILED',error_code=%s WHERE id=%s",
                (str(exc), u["id"]),
            )
            action = "UPLOAD_REJECTED"
        except (OSError, psycopg.Error) as exc:
            logger.error(
                "Verification deferred for %s (%s)", u["id"], type(exc).__name__
            )
            conn.execute(
                """UPDATE uploads SET retry_at=now()+interval '30 seconds',
                error_code='RETRY_PENDING' WHERE id=%s""",
                (u["id"],),
            )
            return True
        conn.execute(
            """INSERT INTO audit_logs(actor_id,action,target_type,target_id,request_id,metadata)
            VALUES(%s,%s,'upload',%s,%s,%s)""",
            (
                u["uploader_id"],
                action,
                u["id"],
                uuid4(),
                Jsonb({"sessionId": str(u["session_id"])}),
            ),
        )
    return True


def sweep():
    with db.connect() as conn:
        rows = conn.execute("""SELECT * FROM uploads WHERE cleaned_at IS NULL AND
            (status IN ('COMPLETED','ABORTED','FAILED','EXPIRED') OR
            (status IN ('INITIATED','UPLOADING') AND expires_at<=now()))
            LIMIT 32 FOR UPDATE SKIP LOCKED""").fetchall()
        for u in rows:
            storage.cleanup(u)
            conn.execute(
                """UPDATE uploads SET cleaned_at=now(),
                status=CASE WHEN status IN ('INITIATED','UPLOADING') THEN 'EXPIRED' ELSE status END
                WHERE id=%s""",
                (u["id"],),
            )


if __name__ == "__main__":
    next_sweep = 0
    while True:
        try:
            work = verify_one()
            if work or time.monotonic() >= next_sweep:
                sweep()
                next_sweep = time.monotonic() + 15
            if not work:
                time.sleep(1)
        except (OSError, psycopg.Error):
            logger.error("Storage or database unavailable, retrying")
            time.sleep(5)
