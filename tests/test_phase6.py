import csv
import io
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from clients import Client, session
from openpyxl import load_workbook
from PIL import Image
from pypdf import PdfReader
from test_phase4 import begin, finish, put
from test_phase5 import RAW, upload

from server import storage, worker


@pytest.fixture(autouse=True)
def root(monkeypatch):
    with TemporaryDirectory() as folder:
        monkeypatch.setattr(storage, "ROOT", Path(folder))
        yield


def sample(a, e, raw=RAW, condition="SOUND", day="2026-10-29", kind="SLEEP"):
    body = session(e, kind) | {
        "audio": {"condition": condition},
        "experimentDate": day,
        "startedAt": day + "T22:00:00+07:00",
        "endedAt": day + "T23:00:00+07:00",
    }
    path = "/sessions/" + a.call("/sessions", body, 201)["id"]
    upload(a, e, raw, path)
    assert worker.run_one() and worker.run_one()
    run = a.call(path)["latestAnalysisRunId"]
    assert run
    return path, run


def decide(c, path, run, decision="ACCEPTED"):
    return c.call(
        "/runs/" + run + "/reviews",
        {
            "version": c.call(path)["version"],
            "decision": decision,
            "reason": "Đã kiểm tra, dữ liệu thử",
        },
        201,
    )


def approve(c, path, run):
    result = decide(c, path, run)
    body = {
        "version": result["sessionVersion"],
        "runId": run,
        "reason": "Chọn cho báo cáo",
    }
    return c.call(path + "/result-selections", body, 201), body


def export(c, runs, fmt="csv", code=202, **extra):
    return c.call("/exports", {"runIds": runs, "format": fmt, **extra}, code)


def download(c, x):
    return c.client.get("/api/v1/exports/" + x["exportId"] + "/download")


def test_27_review(setup):
    a, _, p = setup
    path, run = sample(a, p["P01"])
    nv = Client("admin")
    Client("p01").call(
        "/runs/" + run + "/reviews",
        {"decision": "ACCEPTED", "reason": "test", "version": 2},
        403,
    )
    export(nv, [run], code=409)
    choice, body = approve(nv, path, run)
    a.call(path + "/result-selections", body, 409)
    assert nv.call(path)["selectedRunId"] == run
    decide(a, path, run, "REJECTED")
    assert nv.call(path)["selectedRunId"] is None
    history = nv.call("/runs/" + run + "/reviews")
    assert len(history["items"]) == 2 and history["selections"][0]["endedAt"]
    export(nv, [run], code=409)
    x = export(nv, [run], historical=True, asOf=choice["createdAt"])
    assert worker.run_one()
    assert download(nv, x).headers["X-Report-Stale"] == "true"


def test_28_stale(setup):
    a, _, p = setup
    path, run = sample(a, p["P01"])
    approve(a, path, run)
    original = a.call(path)
    item = upload(a, p["P01"], RAW.replace(b"-3", b"-2"), path)[1]
    assert worker.run_one() and worker.run_one()
    assert a.call(path)["selectedRunId"] == run
    for dataset in [item["datasetId"], original["selectedDatasetId"]]:
        s = a.call(
            path + "/select-dataset",
            {
                "version": a.call(path)["version"],
                "reason": "Đổi CSV",
                "datasetId": dataset,
            },
        )
        assert not s["selectedRunId"]
    approve(a, path, run)
    result = a.call(
        path + "/metadata",
        {
            "fields": {"startedAt": "2026-10-29T22:01:00+07:00"},
            "version": a.call(path)["version"],
            "changeReason": "Sửa",
        },
        200,
        "PATCH",
    )
    assert not result["selectedRunId"] and worker.run_one() and worker.run_one()
    new = a.call(path)
    url = "/datasets/" + new["selectedDatasetId"] + "/analyze"
    q = a.call("/runs/" + new["latestQcRunId"])
    args = {
        "profileId": q["profileId"],
        "sessionRevisionId": q["sessionRevisionId"],
        "qcRunId": q["runId"],
    }
    a.call(url, args | {"qcRunId": original["latestQcRunId"]}, 409)
    for _ in range(2):
        assert a.call(url, args, 202)["runId"] == new["latestAnalysisRunId"]
    export(a, [run], code=409)


def test_29_compare(setup):
    a, sid, p = setup
    e = p["P02"]
    for raw, cond in [
        (RAW, "SOUND"),
        (
            RAW.replace(b"-3", b"NaN")
            .replace(b",3,4", b",NaN,4")
            .replace(b",3,0", b",NaN,0"),
            "NO_SOUND",
        ),
    ]:
        path, run = sample(a, e, raw, cond)
        approve(a, path, run)
    url = f"/analytics/daily?studyId={sid}&participantId={e['participantId']}&sessionType=SLEEP&from=2026-10-29&to=2026-10-30&metricCode=ch1_mean"
    result = a.call(url)
    assert len(result["items"]) == 2 and result["missingDays"] == ["2026-10-30"]
    assert all(x["overlap"] for x in result["items"])
    assert {x["metric"]["value"] for x in result["items"]} == {None, 0}
    assert len(a.call(url + "&condition=SOUND")["items"]) == 1
    Client("p01").call(url, status=404)


def test_30_formats(setup):
    a, _, p = setup
    path, run = sample(a, p["P01"])
    x = export(a, [run], preview=True)
    assert worker.run_one()
    assert "Chưa xác nhận" in download(a, x).content.decode("utf-8-sig")
    approve(a, path, run)
    note = "=SUM(1,2)\nGhi chú tiếng Việt"
    for fmt in ("csv", "xlsx", "pdf"):
        x = export(a, [run], fmt, note=note)
        assert worker.run_one()
        info = a.call("/exports/" + x["exportId"])
        r = download(a, x)
        assert r.status_code == 200 and info["status"] == "SUCCEEDED"
        if os.getenv("PULSE_REPORTS"):
            (Path(os.environ["PULSE_REPORTS"]) / ("example." + fmt)).write_bytes(
                r.content
            )
        if fmt == "csv":
            table = list(csv.reader(io.StringIO(r.content.decode("utf-8-sig"))))
            assert table[1][29] == "'" + note and table[1][22] == run
            assert float(next(row[11] for row in table if row[9] == "ch1_mean")) == 0
        elif fmt == "xlsx":
            sheet = load_workbook(io.BytesIO(r.content)).active
            assert sheet["AD2"].value == note and sheet["AD2"].data_type == "s"
            assert next(row[11] for row in sheet.values if row[9] == "ch1_mean") == 0
        else:
            text = " ".join(
                page.extract_text() for page in PdfReader(io.BytesIO(r.content)).pages
            )
            assert (
                run in text
                and "Ghi chú tiếng Việt" in text
                and "SCORING" in text
                and "ch1_mean" in text
            )


def test_31_revocation(setup):
    a, _, p = setup
    nv = Client("admin")
    pairs = [sample(a, p[k]) for k in ["P01", "P03"]]
    ids = [pair[1] for pair in pairs]
    export(Client("p01"), ids, code=403, preview=True)
    done = export(nv, ids, preview=True)
    assert worker.run_one()
    fid = nv.call("/exports/" + done["exportId"])["fileId"]
    assert nv.client.get("/api/v1/files/" + fid + "/download").status_code == 200
    pending = export(nv, ids, preview=True)
    a.call(pairs[1][0] + "/archive", {"reason": "Loại một phiên khỏi phạm vi báo cáo"})
    # Archive cancels pending exports in the same transaction.
    from server import db

    with db.connect() as conn:
        assert (
            conn.execute(
                "SELECT status FROM processing_runs WHERE id=%s", (pending["runId"],)
            ).fetchone()["status"]
            == "CANCELED"
        )
    assert not worker.run_one()
    assert (
        download(nv, done).status_code == 403
        and nv.client.get("/api/v1/files/" + fid + "/download").status_code == 403
    )
    assert a.call("/audit-logs")["items"][0]["action"] == "DENY_EXPORT_DOWNLOAD"
    nv.call("/exports/" + pending["exportId"], status=403)
    export(nv, ids, code=403, preview=True)


def test_32_quarantine(setup):
    a, _, p = setup
    path, run = sample(a, p["P01"])
    c = Client("p01")
    approve(a, path, run)
    raw = c.call(path + "/datasets")["items"][0]["rawFile"]["id"]
    x = export(c, [run], preview=True)
    assert worker.run_one()
    pending = export(c, [run], preview=True)
    r = worker.claim()
    assert str(r["id"]) == pending["runId"]
    a.call(path + "/quarantine", {"reason": "Gán sai người"})
    assert download(c, x).status_code == 403
    with pytest.raises(worker.LeaseLost):
        worker.heartbeat(r, 90)
    for user in (c, Client("admin")):
        user.call(path, status=404)
        user.call("/runs/" + run + "/results", status=404)
        user.call("/files/" + raw + "/download", status=404)
        url = f"/analytics/dashboard?studyId={p['P01']['studyId']}&from=2026-10-29&to=2026-10-29"
        assert all(not path.endswith(x["sessionId"]) for x in user.call(url)["items"])
    records = a.call("/audit-logs")["items"]
    assert any(
        x["action"] == "QUARANTINE" and x["metadata"]["reason"] == "Gán sai người"
        for x in records
    )


def test_dashboard_references(setup):
    a, sid, p = setup
    c = Client("p01")
    path = "/sessions/" + c.call("/sessions", session(p["P01"], "SLEEP"), 201)["id"]
    buf = io.BytesIO()
    Image.new("RGB", (5, 5)).save(buf, "PNG")
    raw = buf.getvalue()
    u = begin(
        c,
        path,
        raw,
        "x.png",
        "image/png",
        reference={
            "referenceDate": "2026-10-29",
            "metricCode": "APP_SLEEP",
            "reportedValue": 115,
        },
    )
    put(c, u, 1, raw)
    finish(c, u)
    day = c.call(path)["currentRevision"]["experimentDate"]
    url = f"/analytics/dashboard?studyId={sid}&from={day}&to={day}"

    def row(user):
        return next(x for x in user.call(url)["items"] if path.endswith(x["sessionId"]))

    assert row(c)["appReadings"][0]["reportedValue"] == 115
    assert "appReadings" not in row(a)
    assert row(c)["metric"] is None


def test_33_profiles(setup):
    a, sid, p = setup
    path = "/sessions/" + a.call("/sessions", session(p["P01"]), 201)["id"]
    body = b"\xef\xbb\xbf" + RAW.replace(b"stage", b"focus")
    _, uploaded = upload(a, p["P01"], body, path)
    first = worker.claim()
    policy = {"maxFindingExamples": 3, "allowBom": False}
    draft = a.call(
        "/analysis-profiles",
        {
            "code": "FOCUS-strict",
            "versionNo": 1,
            "sessionType": "FOCUS",
            "qcPolicy": policy,
        },
        201,
    )
    url = "/analysis-profiles/" + draft["id"]
    published = a.call(url + "/publish", {"version": 1})
    a.call(url, {"qcPolicy": policy, "version": 2}, 409, "PATCH")
    assert published["state"] == "PUBLISHED"
    defaults = a.call("/studies/" + sid + "/analysis-policies")
    sleep = next(x for x in defaults["items"] if x["sessionType"] == "SLEEP")
    next(x for x in defaults["items"] if x["sessionType"] == "FOCUS")[
        "defaultProfileId"
    ] = draft["id"]
    a.call("/studies/" + sid + "/analysis-policies", defaults, 200, "PUT")
    worker.process(first)
    assert worker.run_one()
    old = a.call(path)
    approve(a, path, old["latestAnalysisRunId"])
    url = "/datasets/" + uploaded["datasetId"] + "/check"
    params = {"sessionRevisionId": old["currentRevision"]["id"]}
    a.call(url, params | {"profileId": sleep["defaultProfileId"]}, 404)
    a.call(url, params | {"profileId": draft["id"]}, 202)
    assert worker.run_one()
    assert (
        a.call(path)["qc"] == "BLOCKED"
        and a.call("/runs/" + old["latestAnalysisRunId"])["status"] == "SUCCEEDED"
    )
    person = p["P01"]
    assert a.call(path)["selectedRunId"] == old["latestAnalysisRunId"]
    new_path, new_run = sample(a, person, RAW.replace(b"stage", b"focus"), kind="FOCUS")
    approve(a, new_path, new_run)
    args = f"studyId={sid}&participantId={person['participantId']}&sessionType=FOCUS&from=2026-10-29&to=2026-12-14"
    a.call("/analytics/compare?" + args, status=409)
    rows = a.call("/analytics/dashboard?" + args)["items"]
    assert len({i["profileId"] for i in rows if i["runId"]}) == 2
