"""Phase 4 uses the isolated schema/clients from the account and session tests."""

import hashlib
import io
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
from clients import Client, session
from PIL import Image

from server import db, storage, verifier

DATA = b"time,ch1,ch2\n0,1,2\n"


@pytest.fixture(autouse=True)
def files(monkeypatch):
    with TemporaryDirectory() as root:
        monkeypatch.setattr(storage, "ROOT", Path(root))
        yield


def new(c, e):
    return "/sessions/" + c.call("/sessions", session(e), 201)["id"]


def begin(c, path, data=DATA, name="test.csv", mime="text/csv", code=201, **extra):
    body = {
        "filename": name,
        "byteSize": len(data),
        "mediaType": mime,
        **(
            {"purpose": "RAW", "schemaVersion": "v1"}
            if mime == "text/csv"
            else {"purpose": "REFERENCE"}
        ),
        "expectedSha256": hashlib.sha256(data).hexdigest(),
        **extra,
    }
    r = c.call(path + "/uploads", body, code)
    if code == 201:
        return "/uploads/" + r["id"]
    return r


def put(c, u, n, data, code=200, url=None):
    if not url:
        url = c.call(u + "/part-urls", {"partNumbers": [n]})["items"][0]["url"]
    r = c.client.put(
        url,
        content=data,
        headers={"Origin": "http://testserver", "X-CSRF-Token": c.csrf},
    )
    assert r.status_code == code, (r.status_code, r.text[:200])
    if code == 200:
        assert r.json()["etag"] == hashlib.sha256(data).hexdigest()


def finish(c, u, expected="COMPLETED"):
    assert c.call(u + "/complete", {}, 202)["status"] == "COMPLETING"
    assert verifier.verify_one()
    result = c.call(u)
    assert result["status"] == expected, result
    verifier.sweep()
    return result


def query(sql, *args):
    with db.connect() as conn:
        cur = conn.execute(sql, args)
        if cur.description:
            return cur.fetchone()


def test_09_overnight_upload(setup):
    _, sid, people = setup
    c = Client("admin")
    e = people["P03"]
    today = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).date()
    day = (today - timedelta(days=1)).isoformat()
    body = session(e, "SLEEP") | {
        "experimentDate": day,
        "startedAt": day + "T22:00:00+07:00",
        "endedAt": str(today) + "T06:30:00+07:00",
    }
    path = "/sessions/" + c.call("/sessions", body, 201)["id"]
    u = begin(c, path)
    put(c, u, 1, DATA)
    result = finish(c, u)
    file = c.call("/files/" + result["fileId"])
    assert file["uploader"] == "admin"
    assert (
        datetime.fromisoformat(file["uploadedAt"])
        .astimezone(ZoneInfo("Asia/Ho_Chi_Minh"))
        .date()
        == today
    )
    days = c.call(
        f"/calendar?studyId={sid}&participantId={e['participantId']}&from={day}&to={today}"
    )["days"]
    assert days[1]["sessions"][0]["submitted"] and not days[3]["sessions"]


def test_11_resume(setup, monkeypatch):
    _, _, p = setup
    c = Client("p01")
    path = new(c, p["P01"])
    monkeypatch.setattr(storage, "PART", 8)
    u = begin(c, path)
    put(c, u, 1, DATA[:8])
    c = Client("p01")
    items = c.call(path + "/uploads")["items"]
    assert c.call(path)["myUploadStatus"] == "UPLOADING"
    assert len(items) == 1 and items[0]["parts"][0]["byteSize"] == 8
    put(c, u, 2, DATA[8:16])
    put(c, u, 3, DATA[16:])
    result = finish(c, u)
    assert (
        c.client.get("/api/v1/files/" + result["fileId"] + "/download").content == DATA
    )
    assert c.call(path)["selectedDatasetId"] == result["datasetId"]
    assert c.call(path)["myUploadStatus"] is None


def test_12_concurrent(setup):
    _, _, p = setup
    c = Client("p01")
    path = new(c, p["P01"])
    u = begin(c, path)
    put(c, u, 1, DATA)
    key = str(uuid4())
    with ThreadPoolExecutor(2) as pool:
        results = list(
            pool.map(
                lambda client: client.call(u + "/complete", {}, 202, key=key),
                [c, Client("p01")],
            )
        )
    assert results[0] == results[1]
    assert verifier.verify_one() and not verifier.verify_one()
    c.call(u + "/complete", {"expectedSha256": "a" * 64}, 409, key=key)
    done = c.call(u + "/complete", {}, 202, key=key)
    assert done["qcRunId"] and c.call(path + "/datasets")["total"] == 1
    assert (
        query(
            "SELECT count(*) n FROM processing_runs WHERE session_id=%s",
            path.split("/")[-1],
        )["n"]
        == 1
    )


def test_13_integrity(setup):
    _, _, p = setup
    c = Client("p01")
    path = new(c, p["P01"])
    u = begin(c, path, expectedSha256="0" * 64)
    c.call(u + "/complete", {}, 422)
    put(c, u, 1, DATA[:-1], 422)
    put(c, u, 1, DATA)
    put(c, u, 1, b"z" * len(DATA), 409)
    assert finish(c, u, "FAILED")["errorCode"] == "CHECKSUM_MISMATCH"
    assert not c.call(path)["selectedDatasetId"]
    assert not c.call(path + "/datasets")["items"]


def test_14_images(setup, monkeypatch):
    _, _, p = setup
    c = Client("p01")
    path = new(c, p["P01"])
    other = new(c, p["P01"])
    for fmt, ext, mime in [("PNG", "png", "image/png"), ("JPEG", "jpg", "image/jpeg")]:
        buf = io.BytesIO()
        Image.new("RGB", (5, 5)).save(buf, fmt)
        raw = buf.getvalue()
        monkeypatch.setitem(storage.LIMITS, "REFERENCE", len(raw))
        begin(c, path, raw + b"1", "x." + ext, mime, 413)
        u = begin(
            c,
            path,
            raw,
            "x." + ext,
            mime,
            reference={"referenceDate": "2026-12-15", "reportedValue": 35},
        )
        put(c, u, 1, raw)
        item = finish(c, u)
        assert not item["qcRunId"]
        c.call(
            other + "/references",
            {"fileId": item["fileId"], "source": "APP_SCREENSHOT"},
            404,
        )
        for bad in (DATA, raw[:20]):
            u = begin(c, path, bad, "bad." + ext, mime)
            put(c, u, 1, bad)
            assert finish(c, u, "FAILED")["errorCode"] == "INVALID_IMAGE"
    assert c.call(path + "/references")["total"] == 2
    assert not c.call(path)["selectedDatasetId"]


def test_15_account_and_expiration(setup, monkeypatch):
    a, _, p = setup
    nv = Client("p01")
    e = p["P01"]
    path = new(nv, e)
    monkeypatch.setitem(storage.LIMITS, "RAW", len(DATA))
    begin(nv, path, DATA + b"x", code=413)
    u = begin(nv, path)
    url = nv.call(u + "/part-urls", {"partNumbers": [1]})["items"][0]["url"]
    from server import uploads

    with monkeypatch.context() as patch:
        patch.setattr(uploads, "time", SimpleNamespace(time=lambda: 10**10))
        put(nv, u, 1, DATA, 403, url)
    put(nv, u, 1, DATA)
    user = nv.call("/me")["user"]
    path = "/users/" + user["id"]
    a.call(path, {"version": user["version"], "active": False}, method="PATCH")
    nv.call(u + "/complete", {}, 401)
    nv.call(u + "/part-urls", {"partNumbers": [1]}, 401)
    nv.call(u, status=401)
    a.call(path, {"version": user["version"] + 1, "active": True}, method="PATCH")
    assert Client("p01").call(u)["parts"][0]["partNumber"] == 1


def test_16_versions(setup):
    a, _, p = setup
    one = Client("p01")
    nv = Client("admin")
    path = new(one, p["P01"])
    other = new(a, p["P02"])

    def send(c, s, data):
        u = begin(c, s, data)
        put(c, u, 1, data)
        return finish(c, u)

    first = send(one, path, DATA)
    second = send(nv, path, DATA)
    assert first["qcRunId"] == second["qcRunId"]
    assert (
        one.call(path + "/datasets")["items"][0]["canonicalDatasetId"]
        == first["datasetId"]
    )
    separate = send(a, other, DATA)
    assert separate["qcRunId"] != first["qcRunId"]
    one.call("/files/" + separate["fileId"], status=404)
    Client("p02").call("/files/" + first["fileId"] + "/download", status=404)
    another = send(nv, path, DATA + b"1,2,3\n")
    s = one.call(path)
    assert s["selectedDatasetId"] == first["datasetId"]
    choose = {
        "version": s["version"],
        "datasetId": another["datasetId"],
        "reason": "test",
    }
    one.call(
        path + "/select-dataset", choose | {"datasetId": separate["datasetId"]}, 404
    )
    chosen = one.call(path + "/select-dataset", choose)
    assert chosen["selectedDatasetId"] == another["datasetId"]
    one.call(path + "/select-dataset", choose, 409)
    edited = one.call(
        path + "/metadata",
        {
            "version": chosen["version"],
            "fields": {"deviceModel": "D"},
            "changeReason": "new",
        },
        200,
        "PATCH",
    )
    assert edited["latestQcRunId"] != another["qcRunId"]


def test_17_recovery(setup, monkeypatch):
    _, _, p = setup
    c = Client("p01")
    path = new(c, p["P01"])
    u = begin(c, path)
    put(c, u, 1, DATA)
    c.call(u + "/complete", {}, 202)

    def crash(*args):
        raise SystemExit

    with monkeypatch.context() as patch:
        patch.setattr(verifier, "publish", crash)
        with pytest.raises(SystemExit):
            verifier.verify_one()
    assert c.call(u)["status"] == "COMPLETING"
    assert verifier.verify_one() and not verifier.verify_one()
    abandoned = begin(c, path)
    put(c, abandoned, 1, DATA)
    query("UPDATE uploads SET expires_at=now() WHERE id=%s", abandoned.split("/")[-1])
    abandoned2 = begin(c, path)
    put(c, abandoned2, 1, DATA)
    c.call(abandoned2 + "/abort", {"reason": "test"})
    verifier.sweep()
    assert c.call(abandoned)["status"] == "EXPIRED"
    assert not list(storage.ROOT.rglob("*.part"))
    assert len(list((storage.ROOT / "files").iterdir())) == 1
    assert c.call(path + "/datasets")["total"] == 1


@pytest.mark.skipif(not os.getenv("PULSE_SAMPLE"), reason="optional local Sleep CSV")
def test_09_11_sleep(setup):
    _, _, p = setup
    src = Path(os.environ["PULSE_SAMPLE"])
    expected = "f0d52f3097a3b259a504533f6878864d046055c3c046ba0037cea4b43c858ca1"
    assert src.stat().st_size == 438779187
    c = Client("p01")
    data = session(p["P01"], "SLEEP") | {
        "experimentDate": "2026-10-29",
        "startedAt": "2026-10-29T22:57:00+07:00",
        "endedAt": "2026-10-30T07:00:00+07:00",
    }
    path = "/sessions/" + c.call("/sessions", data, 201)["id"]
    u = begin(c, path, byteSize=src.stat().st_size, expectedSha256=expected)
    with src.open("rb") as f:
        for i in range(1, 4):
            put(c, u, i, f.read(storage.PART))
    c = Client("p01")
    received = {part["partNumber"] for part in c.call(u)["parts"]}
    assert received == {1, 2, 3}
    with src.open("rb") as f:
        for i in range(1, 28):
            if i not in received:
                f.seek((i - 1) * storage.PART)
                put(c, u, i, f.read(storage.PART))
    result = finish(c, u)
    assert c.call(path)["currentRevision"]["experimentDate"] == "2026-10-29"
    assert c.call("/files/" + result["fileId"])["sha256"] == expected
    saved = storage.ROOT / "files" / u.split("/")[-1]
    assert saved.stat().st_size == 438779187
    with saved.open("rb") as f:
        assert hashlib.file_digest(f, "sha256").hexdigest() == expected
