from uuid import uuid4

from fastapi.testclient import TestClient

from server.app import app

PW = "dummy-pass-2026"
DAY = "2026-12-14"


class Client:
    def __init__(self, user=None):
        self.client = TestClient(app)
        self.csrf = self.client.get("/api/v1/auth/csrf").json()["token"]
        if user:
            self.login(user)

    def call(self, path, body=None, status=200, method=None, key=None):
        r = self.client.request(
            method or ("POST" if body is not None else "GET"),
            "/api/v1" + path,
            headers={
                "Origin": "http://testserver",
                "X-CSRF-Token": self.csrf,
                "Idempotency-Key": key or str(uuid4()),
            },
            json=body,
        )
        assert r.status_code == status, (path, r.status_code, r.text[:300])
        return r.json() if r.content else None

    def login(self, user, passw=PW, status=200):
        return self.call("/auth/login", {"username": user, "password": passw}, status)

    def roster(self, sid):
        return {
            e["participantCode"]: e
            for e in self.call(f"/studies/{sid}/participants")["items"]
        }


def session(e, kind="FOCUS"):
    return {
        "participantId": e["participantId"],
        "studyId": e["studyId"],
        "sessionType": kind,
        "experimentDate": DAY,
        "timezone": "Asia/Ho_Chi_Minh",
        "audio": {"condition": "NO_SOUND"},
        "startedAt": DAY + "T22:00:00+07:00",
        "endedAt": DAY + "T22:15:00+07:00",
    }
