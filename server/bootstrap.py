"""One-shot initialization. The web service never receives the owner credential."""

import os

from psycopg import sql

from .db import LOCAL, connect, migrate, seed


def grant_app(db, schema="public"):
    db.execute(
        sql.SQL("GRANT USAGE ON SCHEMA {} TO pulse_app").format(sql.Identifier(schema))
    )
    db.execute(
        sql.SQL(
            "GRANT SELECT,INSERT,UPDATE ON ALL TABLES IN SCHEMA {} TO pulse_app"
        ).format(sql.Identifier(schema))
    )
    db.execute(
        "GRANT DELETE ON expected_sessions,login_attempts,idempotency_records TO pulse_app"
    )
    db.execute(
        "REVOKE INSERT,UPDATE ON schema_migrations,survey_templates,current_choices FROM pulse_app"
    )


def setup(password):
    with connect(owner=True) as db:
        db.execute("SELECT pg_advisory_xact_lock(37101)")
        if not db.execute(
            "SELECT 1 FROM pg_roles WHERE rolname='pulse_app'"
        ).fetchone():
            db.execute(
                sql.SQL("CREATE ROLE pulse_app LOGIN PASSWORD {}").format(
                    sql.Literal(password)
                )
            )
        migrate(db)
        grant_app(db)
        accounts = seed(db)
        path = LOCAL / "accounts.txt"
        if accounts:
            path.write_text(
                "".join(f"{k}   {v}\n" for k, v in accounts.items()), encoding="utf8"
            )
            path.chmod(0o600)
        elif path.exists():
            retired = {
                row["username"]
                for row in db.execute(
                    "SELECT username FROM users WHERE role NOT IN ('ADMIN','PARTICIPANT') AND NOT active"
                )
            }
            if retired:
                lines = path.read_text(encoding="utf8").splitlines(keepends=True)
                kept = [
                    line
                    for line in lines
                    if not line.strip() or line.split()[0] not in retired
                ]
                if kept != lines:
                    temp = path.with_suffix(".tmp")
                    with temp.open("x", encoding="utf8") as f:
                        temp.chmod(0o600)
                        f.writelines(kept)
                    temp.replace(path)


if __name__ == "__main__":
    setup(os.environ["PL_APP"])
