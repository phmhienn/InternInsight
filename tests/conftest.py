"""Each module gets its own disposable PostgreSQL schema."""

import os
from uuid import uuid4

import pytest
from clients import PW, Client

from server import db
from server.bootstrap import grant_app


@pytest.fixture(scope="module")
def trial():
    assert not os.environ.get("DATABASE_URL"), (
        "Run against the isolated local development cluster"
    )
    from psycopg import sql

    schema = "test_" + uuid4().hex
    real = db.connect
    with real(True) as conn:
        conn.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        conn.execute(sql.SQL("SET search_path TO {}").format(sql.Identifier(schema)))
        db.migrate(conn)
        db.migrate(conn)
        db.seed(conn, PW)
        grant_app(conn, schema)

    def connect():
        conn = real()
        conn.execute(sql.SQL("SET search_path TO {}").format(sql.Identifier(schema)))
        return conn

    with pytest.MonkeyPatch.context() as patch:
        options = db.connection_options
        patch.setattr(
            db,
            "connection_options",
            lambda owner=False: options(owner) | {"options": "-csearch_path=" + schema},
        )
        patch.setattr(db, "connect", connect)
        yield
    with real(True) as conn:
        conn.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))


@pytest.fixture
def setup(trial):
    admin = Client("admin")
    sid = next(s["id"] for s in admin.call("/studies")["items"] if s["code"] == "UTT")
    return admin, sid, admin.roster(sid)
