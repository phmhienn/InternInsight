"""QC and analysis queue. Each attempt owns one leased token and one private artifact."""

import hashlib
import logging
import os
import platform
import time
from pathlib import Path
from uuid import UUID, uuid4

import numpy as np
import psycopg
from psycopg.types.json import Jsonb

from . import analysis, db, storage

LOG = logging.getLogger(__name__)
CODE = hashlib.sha256(Path(analysis.__file__).read_bytes()).hexdigest()


class LeaseLost(Exception):
    pass


def queue_analysis(conn, q, user):
    key = db.digest(f"ANALYSIS:{q['id']}")
    conn.execute(
        """INSERT INTO processing_runs(kind,session_id,session_type,dataset_id,session_revision_id,
        profile_id,depends_on_run_id,fingerprint,stage,requested_by)
        VALUES ('ANALYSIS',%s,%s,%s,%s,%s,%s,%s,'PENDING_ANALYSIS',%s)
        ON CONFLICT(fingerprint) DO NOTHING""",
        (
            q["session_id"],
            q["session_type"],
            q["dataset_id"],
            q["session_revision_id"],
            q["profile_id"],
            q["id"],
            key,
            user,
        ),
    )
    return conn.execute(
        "SELECT id FROM processing_runs WHERE fingerprint=%s", (key,)
    ).fetchone()["id"]


def end_attempt(conn, r, outcome, error=None):
    conn.execute(
        """UPDATE job_attempts SET ended_at=clock_timestamp(),outcome=%s,error_summary=%s
        WHERE run_id=%s AND attempt_no=%s AND ended_at IS NULL""",
        (outcome, error, r["id"], r["attempt_no"]),
    )


def claim():
    with db.connect() as conn:
        r = conn.execute("""SELECT r.* FROM processing_runs r LEFT JOIN sessions s ON r.session_id=s.id
            WHERE r.kind IN ('QC','ANALYSIS','EXPORT') AND s.quarantined_at IS NULL AND s.archived_at IS NULL AND
            ((r.status='QUEUED' AND available_after<=now()) OR (r.status='RUNNING' AND lease_expires_at<=now()))
            ORDER BY r.created_at LIMIT 1 FOR UPDATE OF r SKIP LOCKED""").fetchone()
        if not r:
            return None
        if r["status"] == "RUNNING":
            end_attempt(conn, r, "EXPIRED", "LEASE_LOST")
            if r["attempt_no"] >= r["attempt_limit"]:
                conn.execute(
                    """UPDATE processing_runs SET status='FAILED',stage='FAILED',error_code='LEASE_LOST',
                    lease_owner=NULL,lease_expires_at=NULL WHERE id=%s""",
                    (r["id"],),
                )
                return None
        r = conn.execute(
            """UPDATE processing_runs SET status='RUNNING',stage=%s,progress=0,
            attempt_no=attempt_no+1,lease_owner=%s,lease_expires_at=clock_timestamp()+interval '90 seconds',
            error_code=NULL WHERE id=%s RETURNING *""",
            ("CHECKING" if r["kind"] == "QC" else "COMPUTING", str(uuid4()), r["id"]),
        ).fetchone()
        conn.execute(
            """INSERT INTO job_attempts(run_id,attempt_no,worker_id,started_at,heartbeat_at)
           VALUES(%s,%s,%s,clock_timestamp(),clock_timestamp())""",
            (r["id"], r["attempt_no"], r["lease_owner"]),
        )
        return r


def guard(conn, r):
    # Serialize publishing with archive/quarantine before locking the attempt.
    conn.execute("SELECT id FROM sessions WHERE id=%s FOR SHARE", (r["session_id"],))
    valid = conn.execute(
        """SELECT r.id FROM processing_runs r LEFT JOIN sessions s ON r.session_id=s.id
        WHERE r.id=%s AND r.status='RUNNING' AND r.lease_owner=%s AND r.attempt_no=%s
        AND r.lease_expires_at>clock_timestamp() AND s.quarantined_at IS NULL AND s.archived_at IS NULL
        FOR UPDATE OF r""",
        (r["id"], r["lease_owner"], r["attempt_no"]),
    ).fetchone()
    if not valid:
        raise LeaseLost


def heartbeat(r, pct):
    with db.connect() as conn:
        guard(conn, r)
        conn.execute(
            """UPDATE processing_runs SET progress=%s,lease_expires_at=clock_timestamp()+interval '90 seconds'
            WHERE id=%s""",
            (pct, r["id"]),
        )
        conn.execute(
            "UPDATE job_attempts SET heartbeat_at=clock_timestamp() WHERE run_id=%s AND attempt_no=%s",
            (r["id"], r["attempt_no"]),
        )


def finish(conn, r, summary):
    guard(conn, r)
    conn.execute(
        """UPDATE processing_runs SET status='SUCCEEDED',progress=100,stage='DONE',
        result_summary=%s,lease_owner=NULL,lease_expires_at=NULL WHERE id=%s""",
        (Jsonb(summary), r["id"]),
    )
    end_attempt(conn, r, "SUCCEEDED")


def fail(r, reason, retry):
    with db.connect() as conn:
        guard(conn, r)
        status = (
            "QUEUED" if retry and r["attempt_no"] < r["attempt_limit"] else "FAILED"
        )
        conn.execute(
            """UPDATE processing_runs SET status=%s,stage=%s,error_code=%s,lease_owner=NULL,
            lease_expires_at=NULL,available_after=now()+interval '5 seconds' WHERE id=%s""",
            (status, status, reason, r["id"]),
        )
        end_attempt(conn, r, "FAILED", reason)


def job_input(r):
    with db.connect() as conn:
        return conn.execute(
            """SELECT f.object_key,f.byte_size,d.verified_sha256,d.version_no,d.schema_version,
            v.revision_no,v.started_at,v.ended_at,v.experiment_date,v.timezone,
            p.version_no AS profile_version,p.code,p.pipeline_name,p.pipeline_version,p.schema_json,
            p.config_json,p.qc_policy_json,p.label_mapping_json,pol.auto_analyze,q.result_summary AS report
            FROM datasets d JOIN file_objects f ON f.id=d.raw_file_id
            JOIN session_revisions v ON v.id=%s JOIN analysis_profiles p ON p.id=%s
            JOIN sessions s ON s.id=d.session_id JOIN study_participants e ON e.id=s.study_participant_id
            JOIN study_analysis_policies pol ON pol.study_id=e.study_id AND pol.session_type=s.session_type
            LEFT JOIN processing_runs q ON q.id=%s WHERE d.id=%s AND d.state='AVAILABLE' AND f.storage_status='READY'""",
            (
                r["session_revision_id"],
                r["profile_id"],
                r["depends_on_run_id"],
                r["dataset_id"],
            ),
        ).fetchone()


def save_qc(r, report, auto):
    with db.connect() as conn:
        guard(conn, r)
        conn.execute(
            """INSERT INTO qc_reports(run_id,verdict,counts_json,findings_json,capabilities_json,clock_assumptions_json)
            VALUES(%s,%s,%s,%s,%s,%s)""",
            (
                r["id"],
                report["verdict"],
                Jsonb(report["counts"]),
                Jsonb(report["findings"]),
                Jsonb(report["capabilities"]),
                Jsonb(report["clock"]),
            ),
        )
        if auto and report["capabilities"]["rowStatistics"]:
            queue_analysis(conn, r, r["requested_by"])
        finish(conn, r, report)


def artifact_path(token):
    return storage.ROOT / "signals" / str(UUID(token))


def save_analysis(r, meta, metrics, digest, size):
    with db.connect() as conn:
        guard(conn, r)
        for m in metrics:
            value = m["value"]
            obj = isinstance(value, dict)
            conn.execute(
                """INSERT INTO metric_results(run_id,metric_code,value_numeric,value_json,unit,
                reason_code,method_version,status,n_used,n_excluded) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (
                    r["id"],
                    m["code"],
                    None if obj else value,
                    Jsonb(value) if obj else None,
                    m["unit"],
                    m.get("reasonCode"),
                    meta["pipeline_version"],
                    m["status"],
                    m.get("nUsed"),
                    m.get("nExcluded"),
                ),
            )
        fid = conn.execute(
            """INSERT INTO file_objects(session_id,object_key,original_name,byte_size,
                sha256,media_type,purpose,storage_status,uploaded_by)
                VALUES(%s,%s,'channels.f64',%s,%s,'application/octet-stream','ARTIFACT','READY',%s) RETURNING id""",
            (r["session_id"], r["lease_owner"], size, digest, r["requested_by"]),
        ).fetchone()["id"]
        conn.execute(
            """INSERT INTO result_artifacts(run_id,file_id,kind,metadata_json)
            VALUES(%s,%s,'SIGNAL_ENVELOPE',%s)""",
            (
                r["id"],
                fid,
                Jsonb({"axis": "sampleIndex", "layout": "<f8x2", "rows": size // 16}),
            ),
        )
        source = {
            "datasetVersion": meta["version_no"],
            "metadataRevision": meta["revision_no"],
            "profileVersion": meta["profile_version"],
            "sha256": meta["verified_sha256"],
            "schemaVersion": meta["schema_version"],
            "profile": meta["code"],
            "pipeline": meta["pipeline_name"],
            "pipelineVersion": meta["pipeline_version"],
            "codeDigest": CODE,
            "python": platform.python_version(),
            "numpy": np.__version__,
            "schema": meta["schema_json"],
            "policy": meta["qc_policy_json"],
            "mapping": meta["label_mapping_json"],
            "config": meta["config_json"],
            "filter": "finite abs(x)<=1e140 per channel; population ddof=0; no deduplication",
        }
        finish(
            conn,
            r,
            {
                "provenance": source,
                "limitations": [
                    "Đơn vị ch1 và ch2 chưa xác nhận.",
                    "Tỷ lệ mã tính theo số dòng, chưa xác định thời lượng từng nhãn.",
                ],
            },
        )


def process(r):
    if r["kind"] == "EXPORT":
        from .exporting import execute

        return execute(r)
    meta = job_input(r)
    if (
        not meta
        or meta["pipeline_name"] != "descriptive"
        or meta["pipeline_version"] != "1"
    ):
        fail(r, "UNSUPPORTED_INPUT", False)
        return
    path = storage.ROOT / "files" / str(UUID(meta["object_key"]))
    started = last = time.monotonic()

    def beat(offset):
        nonlocal last
        now = time.monotonic()
        if now - started > 1800:
            raise analysis.Invalid("TIME_LIMIT")
        if now - last >= 2:
            heartbeat(r, min(99, int(100 * offset / meta["byte_size"])))
            last = now

    if r["kind"] == "QC":
        report = analysis.qc(
            path, r["session_type"], meta, beat, meta["verified_sha256"]
        )
        for finding in report["findings"]:
            finding["rows"] = finding["rows"][
                : meta["qc_policy_json"]["maxFindingExamples"]
            ]
        save_qc(r, report, r["auto_analyze"])
    else:
        dest = artifact_path(r["lease_owner"])
        dest.parent.mkdir(exist_ok=True, parents=True)
        with dest.open("xb") as out:
            metrics, digest = analysis.analyze(
                path,
                r["session_type"],
                meta["report"],
                out,
                beat,
                meta["verified_sha256"],
            )
            out.flush()
            os.fsync(out.fileno())
        save_analysis(r, meta, metrics, digest, dest.stat().st_size)


def run_one():
    r = claim()
    if not r:
        return False
    try:
        try:
            process(r)
        except analysis.Invalid as exc:
            fail(r, exc.args[0], False)
        except (OSError, psycopg.Error) as exc:
            LOG.error("Job %s failed (%s)", r["id"], type(exc).__name__)
            fail(r, "STORAGE_OR_DB", True)
    except LeaseLost:
        LOG.info("Attempt no longer active for %s", r["id"])
    return True


def sweep():
    # No file can be published after its attempt has ended without success.
    for dirname in ("signals", "reports"):
        clean_folder(storage.ROOT / dirname)


def clean_folder(root):
    if root.exists():
        with db.connect() as conn:
            for path in root.iterdir():
                if (
                    path.is_file()
                    and conn.execute(
                        """SELECT 1 FROM job_attempts a
                    WHERE worker_id=%s AND ended_at IS NOT NULL AND outcome<>'SUCCEEDED'
                    AND NOT EXISTS(SELECT 1 FROM file_objects WHERE object_key=a.worker_id)""",
                        (path.name,),
                    ).fetchone()
                ):
                    path.unlink(missing_ok=True)


if __name__ == "__main__":
    cleanup = 0
    while True:
        try:
            if time.monotonic() >= cleanup:
                sweep()
                cleanup = time.monotonic() + 60
            if not run_one():
                time.sleep(1)
        except (OSError, psycopg.Error):
            LOG.error("Storage or database unavailable")
            time.sleep(5)
