import secrets
from hashlib import sha256
from os import environ
from pathlib import Path

import psycopg
from argon2 import PasswordHasher
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / ".local"
HASHER = PasswordHasher()
PG_PORT = 59643
ROLES = {
    "admin": "ADMIN",
    "p01": "PARTICIPANT",
    "p02": "PARTICIPANT",
}


def connection_options(owner=False):
    url = environ.get("DATABASE_URL")
    if url:
        return {"conninfo": url, "row_factory": dict_row}
    name = "pulse_owner" if owner else "pulse_app"
    return {
        "host": "127.0.0.1",
        "port": PG_PORT,
        "user": name,
        "dbname": "postgres",
        "password": (LOCAL / name).read_text().strip(),
        "row_factory": dict_row,
    }


def connect(owner=False):
    return psycopg.connect(**connection_options(owner))


def digest(s):
    return sha256(s.encode()).hexdigest()


def migrate(db):
    db.execute("SELECT pg_advisory_xact_lock(37101)")
    db.execute(
        "CREATE TABLE IF NOT EXISTS schema_migrations(name text PRIMARY KEY, checksum text NOT NULL)"
    )
    for path in sorted(Path(__file__).with_name("migrations").glob("*.sql")):
        sql = path.read_text(encoding="utf8")
        applied = db.execute(
            "SELECT * FROM schema_migrations WHERE name=%s", (path.name,)
        ).fetchone()
        if applied:
            if applied["checksum"] != digest(sql):
                raise ValueError("Migration modified: " + path.name)
            continue
        db.execute(sql)
        db.execute(
            "INSERT INTO schema_migrations VALUES (%s,%s)", (path.name, digest(sql))
        )
    for kind, label in [("FOCUS", "focus"), ("SLEEP", "stage")]:
        db.execute(
            """INSERT INTO analysis_profiles(code,version_no,state,session_type,schema_json,
            qc_policy_json,pipeline_name,pipeline_version,config_json,code_digest)
            VALUES (%s,1,'PUBLISHED',%s,%s,%s,'descriptive','1',%s,%s) ON CONFLICT DO NOTHING""",
            (
                "baseline-" + kind,
                kind,
                Jsonb(
                    {
                        "columns": [
                            "time",
                            "ch1",
                            "ch2",
                            "sensor",
                            "x",
                            "y",
                            "z",
                            "battery",
                            label,
                        ],
                        "delimiter": ",",
                        "encoding": "UTF-8",
                    }
                ),
                Jsonb({"allowBom": True, "maxFindingExamples": 20}),
                Jsonb(
                    {
                        "metrics": ["raw_row_count", "ch1_rms", "ch2_rms"],
                        "autoScore": False,
                    }
                ),
                digest("descriptive-v1-" + kind),
            ),
        )
    import json

    for kind, questions in json.loads(
        (ROOT / "web" / "questions.json").read_text(encoding="utf8")
    ).items():
        db.execute(
            "INSERT INTO survey_templates VALUES (%s,1,%s) ON CONFLICT DO NOTHING",
            (kind, Jsonb(questions)),
        )
        existing = db.execute(
            "SELECT questions FROM survey_templates WHERE kind=%s AND version=1",
            (kind,),
        ).fetchone()
        if existing["questions"] != questions:
            raise ValueError("Create a new survey version before changing questions.")


def create_study(db, code, name, timezone, description=None):
    study = db.execute(
        """INSERT INTO studies(code,name,default_timezone,description)
        VALUES (%s,%s,%s,%s) RETURNING *""",
        (code, name, timezone, description),
    ).fetchone()
    db.execute(
        """INSERT INTO study_analysis_policies(study_id,session_type,default_profile_id)
        SELECT %s,session_type,id FROM analysis_profiles WHERE state='PUBLISHED'
        AND code IN ('baseline-FOCUS','baseline-SLEEP') AND version_no=1""",
        (study["id"],),
    )
    return study


def seed(db, password=None):
    if db.execute("SELECT 1 FROM users LIMIT 1").fetchone():
        return
    accounts = {}
    ids = {}
    for name, role in ROLES.items():
        accounts[name] = password or secrets.token_urlsafe(14)
        ids[name] = db.execute(
            """INSERT INTO users(username,role,password_hash,must_change_password)
            VALUES (%s,%s,%s,false) RETURNING id""",
            (name, role, HASHER.hash(accounts[name])),
        ).fetchone()["id"]
    studies = [
        create_study(db, "UTT", "Thử nghiệm âm thanh", "Asia/Ho_Chi_Minh"),
        create_study(db, "OLD", "Đợt đối chiếu", "Asia/Ho_Chi_Minh"),
    ]
    db.execute(
        "UPDATE studies SET status=CASE WHEN code='UTT' THEN 'RUNNING' ELSE 'CLOSED' END"
    )
    for code in ("P01", "P02", "P03"):
        pid = db.execute(
            "INSERT INTO participants(participant_code,linked_user_id) VALUES (%s,%s) RETURNING id",
            (code, ids.get(code.lower())),
        ).fetchone()["id"]
        for study in studies:
            eid = db.execute(
                """INSERT INTO study_participants(study_id,participant_id)
                VALUES (%s,%s) RETURNING id""",
                (study["id"], pid),
            ).fetchone()["id"]
            if study["code"] != "UTT":
                continue
            db.execute(
                """INSERT INTO expected_sessions SELECT %s,
                (now() AT TIME ZONE 'Asia/Ho_Chi_Minh')::date+n,t,1
                FROM generate_series(0,6) n CROSS JOIN unnest(enum_range(null::measurement)) t""",
                (eid,),
            )
    return accounts
