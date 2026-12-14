from uuid import uuid4

from clients import DAY, PW, Client, session


def test_05(setup):
    admin, _sid, _ = setup
    u = admin.call(
        "/users",
        {"username": "temp", "role": "PARTICIPANT", "temporaryPassword": PW},
        201,
    )
    t = Client()
    t.login("temp", "incorrect", 401)
    assert t.login("temp")["user"]["mustChangePassword"]
    t.call("/studies", status=403)
    assert t.client.post("/api/v1/auth/logout").status_code == 403
    saved = t.client.cookies.get("session")
    t.call("/me/change-password", {"currentPassword": PW, "newPassword": PW + "2"}, 204)
    t.client.cookies.set("session", saved)
    t.call("/me", status=401)
    t.client.cookies.clear()
    t = Client()
    t.login("temp", PW + "2")
    saved = t.client.cookies.get("session")
    t.call("/auth/logout", {}, 204)
    t.client.cookies.set("session", saved)
    t.call("/me", status=401)
    t = Client()
    t.login("temp", PW + "2")
    admin.call("/users/" + u["id"], {"version": 2, "active": False}, method="PATCH")
    t.call("/me", status=401)


def test_06(setup):
    admin, sid, people = setup
    admin.call("/participants", {"participantCode": "p01"}, 409)
    admin.call(
        f"/studies/{sid}/participants",
        {"participantId": people["P01"]["participantId"]},
        409,
    )
    nv = admin
    body = session(people["P03"])
    one = nv.call("/sessions", body, 201, key="same")
    assert nv.call("/sessions", body, 201, key="same")["id"] == one["id"]
    nv.call("/sessions", body | {"sessionType": "SLEEP"}, 409, key="same")
    assert (
        one["participantId"] == people["P03"]["participantId"]
        and one["currentRevision"]["createdBy"] == nv.call("/me")["user"]["id"]
    )


def test_07(setup):
    _admin, sid, p = setup
    one = Client("p01")
    assert "P02" not in one.roster(sid)
    one.call("/participants/" + p["P02"]["participantId"], status=404)
    one.call("/sessions", session(p["P02"]), 404)
    one.call("/users", status=403)
    _admin.call("/enrollments/" + p["P01"]["id"] + "/surveys", status=403)
    one.call("/runs/" + str(uuid4()) + "/reviews", {"decision": "ACCEPTED"}, 403)
    assert {u["role"] for u in _admin.call("/users")["items"]} == {
        "ADMIN",
        "PARTICIPANT",
    }
    _admin.call(
        "/users", {"username": "invalid", "role": "STAFF", "temporaryPassword": PW}, 422
    )
    _admin.call("/enrollments/" + p["P01"]["id"] + "/assignments", status=404)
    assert "assignments" not in one.call("/me")


def test_08(setup):
    a, _, p = setup
    study = a.call(
        "/studies",
        {"code": "NEW", "name": "Test", "defaultTimezone": "Asia/Ho_Chi_Minh"},
        201,
    )
    url = "/studies/" + study["id"]
    e = a.call(url + "/participants", {"participantId": p["P01"]["participantId"]}, 201)
    a.call("/sessions", session(e), 409)
    a.call(url, {"status": "RUNNING", "name": "Test", "version": 1}, 422, "PATCH")
    a.call(url + "/start", {"version": 1})
    s = a.call("/sessions", session(e), 201)
    a.call(url + "/close", {"version": 2})
    a.call("/sessions", session(e), 409)
    assert a.call("/sessions/" + s["id"])["id"] == s["id"]
    a.call(url + "/reopen", {"version": 3}, 422)
    assert (
        a.call(url + "/reopen", {"version": 3, "reason": "test"})["status"] == "RUNNING"
    )
    assert a.call("/audit-logs")["items"][0]["metadata"]["reason"] == "test"


def test_09(setup):
    a, sid, p = setup
    one = Client("p01")
    e = p["P01"]
    body = session(e)
    s = one.call("/sessions", body, 201)
    assert one.call("/sessions", body, 201)["id"] != s["id"]
    one.call("/sessions", body | {"endedAt": DAY + "T21:00:00+07:00"}, 422)
    a.call(
        "/sessions", session(e, "SLEEP") | {"endedAt": "2026-12-15T07:00:00+07:00"}, 201
    )
    url = "/sessions/" + s["id"]
    patch = {"version": 1, "fields": {"deviceModel": "Model A"}, "changeReason": "edit"}
    one.call(url + "/metadata", patch, 200, "PATCH")
    a.call(url + "/metadata", patch, 409, "PATCH")
    assert one.call(url + "/revisions")["total"] == 2
    sched = "/enrollments/" + e["id"] + "/schedule"
    data = {
        "version": 1,
        "items": [{"experimentDate": DAY, "sessionType": "FOCUS", "expectedCount": 2}],
    }
    a.call(sched, data, 200, "PUT")
    a.call(sched, data, 409, "PUT")
    days = one.call(
        f"/calendar?studyId={sid}&participantId={e['participantId']}&from={DAY}&to={DAY}"
    )["days"]
    assert (
        days[0]["expectedCount"] == 2
        and len(days[0]["sessions"]) == 2
        and len(days[1]["sessions"]) == 1
    )


def test_10(setup):
    a, sid, p = setup
    user = Client("p02")
    e = p["P02"]
    s = user.call("/sessions", session(e), 201)
    account = user.call("/me")["user"]
    path = "/users/" + account["id"]
    a.call(path, {"version": account["version"], "active": False}, method="PATCH")
    for url in (
        "/sessions/" + s["id"],
        f"/calendar?studyId={sid}&participantId={e['participantId']}&from={DAY}&to={DAY}",
        "/studies",
    ):
        user.call(url, status=401)
    assert a.call("/audit-logs")["items"][0]["action"] == "LOCK"
    assert a.call("/sessions/" + s["id"])["currentRevision"]["createdByName"] == "p02"
    a.call(path, {"version": account["version"] + 1, "active": True}, method="PATCH")
    user.call("/me", status=401)


def test_surveys(setup):
    a, _sid, p = setup
    one = Client("p01")
    e = p["P01"]
    uri = "/enrollments/" + e["id"] + "/surveys"
    pre = {
        "kind": "PRE",
        "experimentDate": DAY,
        "recordedAt": DAY + "T16:00:00+07:00",
        "answers": {"focus": 6},
    }
    prior = one.call(uri, pre, 201)
    late = one.call(uri, pre | {"recordedAt": DAY + "T15:59:00+07:00"}, 201)
    for kind in ("FOCUS", "SLEEP"):
        s = one.call("/sessions", session(e, kind), 201)
        post = {
            "kind": kind,
            "sessionId": s["id"],
            "priorId": prior["id"],
            "experimentDate": DAY,
            "recordedAt": "2026-12-15T07:00:00+07:00",
            "answers": {"focus": 8} if kind == "FOCUS" else {"quality": 9},
        }
        one.call(uri, post | {"priorId": late["id"]}, 422)
        one.call(uri, post | {"answers": {"audio": "Không", "help": 5}}, 422)
        one.call(uri, post, 201)
        one.call(uri, post, 409)
    one.call(uri, pre | {"replacesId": prior["id"]}, 201)
    assert sum(r["stale"] for r in one.call(uri)) == 2
    Client("p02").call(uri, status=404)
    a.call(uri, status=403)
