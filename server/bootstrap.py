"""One-shot initialization. The web service never receives the owner credential."""
import os
from psycopg import sql
from .db import LOCAL, connect, migrate, seed


def setup(password):
    with connect(owner=True) as db:
        db.execute('SELECT pg_advisory_xact_lock(37101)')
        if not db.execute("SELECT 1 FROM pg_roles WHERE rolname='pulse_app'").fetchone():
            db.execute(sql.SQL("CREATE ROLE pulse_app LOGIN PASSWORD {}").format(sql.Literal(password)))
        migrate(db)
        db.execute("GRANT SELECT,INSERT,UPDATE ON ALL TABLES IN SCHEMA public TO pulse_app")
        db.execute("GRANT DELETE ON expected_sessions,login_attempts,idempotency_records TO pulse_app")
        db.execute("REVOKE INSERT,UPDATE ON schema_migrations,analysis_profiles,survey_templates FROM pulse_app")
        accounts=seed(db)
        if accounts:
            path=LOCAL/'accounts.txt'
            path.write_text(''.join(f'{k}   {v}\n' for k,v in accounts.items()),encoding='utf8')
            path.chmod(0o600)


if __name__=='__main__':
    setup(os.environ['PL_APP'])
