"""QC, analytical math, lease fencing, permissions and calendar regression."""

import io
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo

import pytest
from clients import DAY, Client, session
from test_phase4 import begin, finish, put, query

from server import analysis, db, storage, worker

RAW = (db.ROOT / "docs/phase-2/sleep-4.csv").read_bytes()
HEADER = RAW.splitlines()[0]
ZONE = ZoneInfo("Asia/Ho_Chi_Minh")
START = datetime(2026, 10, 29, 23, 59, 59, 999000, tzinfo=ZONE)
END = datetime(2026, 10, 30, 0, 0, 0, 1000, tzinfo=ZONE)
META = {
    "started_at": START,
    "ended_at": END,
    "timezone": ZONE.key,
    "experiment_date": START.date(),
}


@pytest.fixture(autouse=True)
def root(monkeypatch):
    with TemporaryDirectory() as folder:
        monkeypatch.setattr(storage, "ROOT", Path(folder))
        yield Path(folder)


def check(root, data=RAW, meta=META, kind="SLEEP"):
    path = root / "input.csv"
    path.write_bytes(data)
    return analysis.qc(path, kind, meta)


def test_18_structure(root):
    for data, code in [
        (b"", "EMPTY_FILE"),
        (HEADER, "NO_RECORDS"),
        (RAW.replace(b",ch2", b""), "MISSING_COLUMN"),
        (RAW.replace(b"ch2", b"ch1"), "DUPLICATE_COLUMN"),
        (RAW + b"\n1,2", "FIELD_COUNT"),
        (b"\xff" + RAW, "ENCODING"),
        (HEADER + b'\n"abc', "CSV_FORMAT"),
    ]:
        report = check(root, data)
        assert report["verdict"] == "BLOCKED" and code in [
            i["code"] for i in report["findings"]
        ]
    assert check(root, kind="FOCUS")["verdict"] == "BLOCKED"
    assert check(root, b"\xef\xbb\xbf" + RAW)["verdict"] == "PASS"


def test_19_invalid(root):
    data = (
        HEADER
        + b"\n"
        + b"\n".join(b",".join([v] * 9) for v in [b"", b"x", b"NaN", b"Infinity"])
    )
    qc = check(root, data)
    assert qc["counts"]["invalidTimes"] == 4 and qc["excluded"] == dict.fromkeys(
        analysis.BASE[1:] + ["stage"], 4
    )
    metrics, _ = analysis.analyze(root / "input.csv", "SLEEP", qc, io.BytesIO())
    assert all(
        m["value"] is None and m["nExcluded"] == 4
        for m in metrics
        if m["code"].startswith("ch")
    )
    qc = check(root, RAW.replace(b"-3", b"NaN"))
    metrics, _ = analysis.analyze(root / "input.csv", "SLEEP", qc, io.BytesIO())
    m = next(m for m in metrics if m["code"] == "ch1_mean")
    assert m["value"] == 3 and m["nUsed"] == m["nExcluded"] == 2


def test_20_clock(root):
    q = check(root)
    assert q["clock"]["spanMs"] == 2 and q["counts"]["equalAdjacentTimestamps"] == 2
    assert q["counts"]["midnightCandidates"] == 1
    assert check(root, meta={})["clock"]["spanMs"] is None
    for t in (b"23:59:59.800", b"24:00:00.001", b"01:00:00.001"):
        changed = check(root, RAW.replace(b"00:00:00.001", t))
        assert changed["clock"]["spanMs"] is None and changed["verdict"] == "WARN"


def test_22_23_statistics(root):
    qc = check(root)
    for size in (1, 3, 4):
        metrics, _ = analysis.analyze(
            root / "input.csv", "SLEEP", qc, io.BytesIO(), chunk_size=size
        )
        values = {m["code"]: m["value"] for m in metrics}
        assert values["stage_counts"] == {"-1": 1, "0": 1, "1": 2}
        assert values["observed_clock_span"] == 0.002
        assert values["sleep_score"] is None and values["label_durations"] is None
        for key, expected in (("ch1", [-3, 3, 0, 3, 3]), ("ch2", [0, 4, 2, 2, 8**0.5])):
            assert [
                values[key + "_" + stat]
                for stat in ["min", "max", "mean", "std", "rms"]
            ] == pytest.approx(expected, abs=1e-6)


def upload(c, e, body=RAW, path=None):
    if not path:
        info = session(e, "SLEEP") | {
            "experimentDate": "2026-10-29",
            "startedAt": START.isoformat(),
            "endedAt": END.isoformat(),
        }
        path = "/sessions/" + c.call("/sessions", info, 201)["id"]
    u = begin(c, path, body)
    put(c, u, 1, body)
    return path, finish(c, u)


def test_24_leases(setup):
    _, _, p = setup
    c = Client("p01")
    path, res = upload(c, p["P01"])
    qc = "/runs/" + res["qcRunId"]
    old = worker.claim()
    query(
        "UPDATE processing_runs SET lease_expires_at=now()-interval '1 second' WHERE id=%s",
        old["id"],
    )
    assert worker.run_one()
    assert c.call(qc)["attempt"] == 2
    with pytest.raises(worker.LeaseLost):
        worker.process(old)
    current = worker.claim()
    url = "/runs/" + str(current["id"])
    c.call(url + "/cancel", {"reason": "test"})
    with pytest.raises(worker.LeaseLost):
        worker.process(current)
    worker.sweep()
    assert not worker.artifact_path(current["lease_owner"]).exists()
    c.call(url + "/results", status=409)
    c.call(url + "/retry", {"reason": "again"}, 202)
    assert worker.run_one()
    assert c.call(url)["status"] == "SUCCEEDED"
    assert c.call(path)["latestAnalysisRunId"] == str(current["id"])


def test_25_signal_and_rights(setup):
    _, _, p = setup
    c = Client("p01")
    path, res = upload(c, p["P01"])
    assert worker.run_one() and worker.run_one()
    s = c.call(path)
    url = "/runs/" + s["latestAnalysisRunId"]
    report = c.call("/runs/" + res["qcRunId"] + "/qc-report")
    assert report["clock"]["spanMs"] == 2
    result = c.call(url + "/results")
    assert result["provenance"]["metadataRevision"] == 1
    assert next(m["value"] for m in result["metrics"] if m["code"] == "ch1_mean") == 0
    signal = url + "/signal?channel=ch2&axis=sampleIndex&from=1&to=3&maxBuckets="
    assert c.call(signal + "1")["buckets"][0] == {
        "from": 1,
        "to": 3,
        "min": 0,
        "max": 4,
        "mean": pytest.approx(8 / 3),
        "n": 3,
    }
    c.call(signal + "5001", status=422)
    Client("p02").call(signal + "1", status=404)
    base = "/datasets/" + res["datasetId"]
    check_data = {
        "profileId": c.call(url)["profileId"],
        "sessionRevisionId": s["currentRevision"]["id"],
    }
    assert c.call(base + "/check", check_data, 202)["runId"] == res["qcRunId"]
    data = check_data | {"qcRunId": res["qcRunId"]}
    assert c.call(base + "/analyze", data, 202)["runId"] == s["latestAnalysisRunId"]
    Client("p02").call(base + "/analyze", data, 404)
    c.call(
        path + "/metadata",
        {
            "fields": {"deviceModel": "V2"},
            "changeReason": "update",
            "version": s["version"],
        },
        200,
        "PATCH",
    )
    assert c.call(url)["stale"]
    c.call(base + "/analyze", data, 409)
    assert worker.run_one() and worker.run_one()


def test_26_calendar(setup):
    a, sid, p = setup
    e = p["P02"]
    path, res = upload(a, e, b"time,ch1\n1,2")
    assert worker.run_one() and not worker.run_one()
    q = a.call("/runs/" + res["qcRunId"])
    assert q["status"] == "SUCCEEDED"
    a.call(
        "/datasets/" + res["datasetId"] + "/analyze",
        {
            "qcRunId": res["qcRunId"],
            "profileId": q["profileId"],
            "sessionRevisionId": q["sessionRevisionId"],
        },
        409,
    )
    url = f"/calendar?studyId={sid}&participantId={e['participantId']}&from=2026-10-29&to=2026-10-29"
    day = a.call(url)["days"][1]
    assert (
        day["expectedCount"] is None
        and day["sessions"][0]["submitted"]
        and day["sessions"][0]["qc"] == "BLOCKED"
    )
    upload(a, e, RAW, path)
    assert worker.run_one() and worker.run_one()
    assert len(a.call(url)["days"][1]["sessions"]) == 1
    a.call(path + "/archive", {"reason": "test"})
    assert not a.call(url)["days"][1]["sessions"]
    path, res = upload(a, e)
    a.call(path + "/quarantine", {"reason": "test"})
    Client("p02").call("/runs/" + res["qcRunId"], status=404)
    assert not a.call(url)["days"][1]["sessions"] and not worker.run_one()


def test_survey_links(setup):
    _, _, p = setup
    c = Client("p01")
    e = p["P01"]
    path = "/sessions/" + c.call("/sessions", session(e), 201)["id"]
    url = "/enrollments/" + e["id"] + "/surveys"
    pre = {
        "kind": "PRE",
        "experimentDate": DAY,
        "recordedAt": DAY + "T20:00:00+07:00",
        "answers": {"focus": 6},
    }
    before = c.call(url, pre, 201)
    c.call(
        url,
        {
            "kind": "FOCUS",
            "experimentDate": DAY,
            "sessionId": path.split("/")[-1],
            "priorId": before["id"],
            "recordedAt": DAY + "T23:00:00+07:00",
            "answers": {"focus": 7, "now": 8},
        },
        201,
    )
    assert c.call(path + "/survey-summary")["focusDelta"] == 2
    Client("admin").call(path + "/survey-summary", status=403)
    c.call(url, pre | {"replacesId": before["id"]}, 201)
    assert c.call(path + "/survey-summary")["status"] == "STALE"


def test_sart_separate_from_signal(setup):
    _, _, p = setup
    c = Client("p01")
    path = "/sessions/" + c.call("/sessions", session(p["P01"]), 201)["id"]
    raw = (
        b"test,block,go_trial,rating,attention_rating,reaction_duration,status,key\n"
        b"0,0,1,,,0.1,1,space\n1,1,1,,,0.25,1,space\n1,1,0,,,,1,\n1,1,,1,4,1,,\n"
        b"1,2,1,,,,0,\n1,2,0,,,0.35,0,space\n1,2,,1,2,1,,\n"
    )
    u = begin(c, path, raw, purpose="SART", schemaVersion="sart2-v1")
    put(c, u, 1, raw)
    result = finish(c, u)
    assert result["qcRunId"] is None and not c.call(path)["selectedDatasetId"]
    r = c.call(path + "/sart")[0]["summary"]
    assert r["trials"] == 4 and r["correct"] == 2 and r["accuracy"] == 50
    assert r["rtMs"] == 300 and r["meanRating"] == 3 and r["legacy"]["rows"] == 6
    assert r["commissions"] == r["omissions"] == 1
    Client("p02").call(path + "/sart", status=404)
    u = begin(c, path, RAW, purpose="SART", schemaVersion="sart2-v1")
    put(c, u, 1, RAW)
    assert finish(c, u, "FAILED")["errorCode"] == "SART_HEADER"
