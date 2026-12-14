"""Migrate a disposable deployment, verify revocation and historical attribution."""

import argparse
import json

from tools.drill_phase7 import DAY, User
from tools.recovery import PSQL, ROOT, WRITERS, Stack


def check(previous):
    port = 18733
    stack = Stack.fresh(port, previous)
    try:
        stack.compose("up", "-d", "--wait", "--no-build")
        path = stack.folder / "accounts.txt"
        accounts = dict(row.split() for row in path.read_text().splitlines())
        old = User(port, "nv1", accounts)
        uid = old.call("me")["user"]["id"]
        study = next(x for x in old.call("studies")["items"] if x["code"] == "UTT")
        e = next(
            x
            for x in old.call("studies/" + study["id"] + "/participants")["items"]
            if x["participantCode"] == "P01"
        )
        body = {
            "studyId": study["id"],
            "participantId": e["participantId"],
            "experimentDate": DAY,
            "sessionType": "FOCUS",
            "timezone": "Asia/Ho_Chi_Minh",
            "audio": {"condition": "UNKNOWN"},
        }
        session = old.call("sessions", body, 201)["id"]
        stack.compose("stop", *WRITERS)
        stack.image = "pulselab3-web:0.7.1"
        stack.compose("up", "-d", "--wait", "--no-build")
        old.call("me", status=401)
        old.call("auth/login", {"username": "nv1", "password": accounts["nv1"]}, 401)
        admin = User(port, "admin", accounts)
        user = User(port, "p01", accounts)
        kept = dict(row.split() for row in path.read_text().splitlines())
        assert kept == {key: accounts[key] for key in ["admin", "p01", "p02"]}
        assert {x["role"] for x in admin.call("users")["items"]} == {
            "ADMIN",
            "PARTICIPANT",
        }
        assert (
            user.call("sessions/" + session)["currentRevision"]["createdByName"]
            == "nv1"
        )
        assert "assignments" not in user.call("me")
        assert (
            admin.c.patch(
                "users/" + uid,
                json={"version": 2, "active": True},
                headers={"Idempotency-Key": "invalid-reenable"},
            ).status_code
            == 409
        )
        assert (
            stack.compose(
                *PSQL, "SELECT count(*) FROM staff_assignments WHERE revoked_at IS NULL"
            )
            == "0"
        )
        assert (
            stack.compose(
                *PSQL,
                "SELECT count(*) FROM users WHERE active AND role NOT IN ('PARTICIPANT','ADMIN')",
            )
            == "0"
        )
        assert not any(
            "assignments" in p
            for p in admin.c.get(admin.url + "/openapi.json").json()["paths"]
        )
        evidence = {
            "from": "0.6.0",
            "to": "0.7.1",
            "roles": ["PARTICIPANT", "ADMIN"],
            "existingSessionRevoked": True,
            "oldLoginRejected": True,
            "reactivationRejected": True,
            "previousAuthorPreserved": True,
            "activeGrants": 0,
            "credentialsForRemainingUsersPreserved": True,
        }
        (ROOT / "docs/evidence/phase-7-upgrade.json").write_text(
            json.dumps(evidence, indent=2) + "\n"
        )
        print(evidence, flush=True)
    finally:
        stack.compose("stop")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("previous")
    check(p.parse_args().previous)
