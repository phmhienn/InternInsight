"""KT-34/38/39 live Docker drill. Only disposable, uniquely named stacks."""

import argparse
import csv
import hashlib
import io
import json
import time
from uuid import uuid4

import httpx

from tools.recovery import PSQL, ROOT, WRITERS, Stack

DAY = "2026-10-29"
NOW = time.perf_counter
DATA = ROOT / "docs/phase-7"
EVIDENCE = ROOT / "docs/evidence/phase-7-drill.json"


def wait(get, ready, seconds=55):
    limit = NOW() + seconds
    while NOW() < limit:
        result = get()
        if ready(result):
            return result
        time.sleep(0.8)
    raise RuntimeError("Timed out waiting for test worker")


class User:
    def __init__(self, port, user, accounts):
        self.url = f"http://127.0.0.1:{port}"
        self.c = httpx.Client(
            base_url=self.url + "/api/v1/", trust_env=False, timeout=15
        )
        self.token = self.call("auth/csrf")["token"]
        self.c.headers.update({"Origin": self.url, "X-CSRF-Token": self.token})
        self.call("auth/login", {"username": user, "password": accounts[user]})

    def call(self, path, body=None, status=200):
        r = self.c.request(
            "POST" if body is not None else "GET",
            path,
            json=body,
            headers={"Idempotency-Key": str(uuid4())},
        )
        if r.status_code != status:
            raise RuntimeError(
                f"{path.split('?')[0]} returned {r.status_code}, expected {status}"
            )
        return r.json() if r.content else None

    def upload(self, session, data, name):
        u = self.call(
            session + "/uploads",
            {
                "filename": name,
                "purpose": "RAW",
                "mediaType": "text/csv",
                "byteSize": len(data),
                "expectedSha256": hashlib.sha256(data).hexdigest(),
                "schemaVersion": "v1",
            },
            201,
        )
        path = "uploads/" + u["id"]
        url = self.call(path + "/part-urls", {"partNumbers": [1]})["items"][0]["url"]
        assert url.startswith(self.url + "/api/v1/")
        assert self.c.put(url, content=data).status_code == 200
        self.call(path + "/complete", {}, 202)
        return wait(lambda: self.call(path), lambda x: x["status"] == "COMPLETED")


def seed(stack, accounts, port):
    person, operator, reviewer = [
        User(port, u, accounts) for u in ("p01", "admin", "admin")
    ]
    sid = next(s["id"] for s in person.call("studies")["items"] if s["code"] == "UTT")
    participant = person.call("studies/" + sid + "/participants")["items"][0]
    scope = {"studyId": sid, "participantId": participant["participantId"]}
    rows = []
    stack.compose("stop", "analysis")
    for kind, client, filename, start, end in [
        ("FOCUS", person, DATA / "focus-demo.csv", "22:00:00", "2026-10-29T22:01:00"),
        (
            "SLEEP",
            operator,
            ROOT / "docs/phase-2/sleep-4.csv",
            "23:59:00",
            "2026-10-30T00:01:00",
        ),
    ]:
        raw = filename.read_bytes()
        body = {
            **scope,
            "sessionType": kind,
            "experimentDate": DAY,
            "timezone": "Asia/Ho_Chi_Minh",
            "audio": {"condition": "SOUND" if kind == "SLEEP" else "NO_SOUND"},
            "startedAt": DAY + "T" + start + "+07:00",
            "endedAt": end + "+07:00",
        }
        session = "sessions/" + client.call("sessions", body, 201)["id"]
        r = client.upload(session, raw, filename.name)
        rows.append(
            {
                "session": session,
                "kind": kind,
                "file": r["fileId"],
                "sha": hashlib.sha256(raw).hexdigest(),
                "end": body["endedAt"],
                "qc": r["qcRunId"],
            }
        )
    # The ephemeral worker terminates immediately after committing its claim.
    lost = stack.compose(
        "run",
        "--rm",
        "--no-deps",
        "-T",
        "analysis",
        "python",
        "-c",
        "from server.worker import claim; import os; print(claim()['id'],flush=True); os._exit(0)",
    )
    assert lost in [r["qc"] for r in rows]
    stack.compose("start", "analysis")
    for row in rows:
        path = row["session"]
        s = wait(
            lambda path=path: reviewer.call(path),
            lambda x: x["latestAnalysisRunId"] and x["processing"] == "SUCCEEDED",
            180,
        )
        row["run"] = s["latestAnalysisRunId"]
        decision = reviewer.call(
            "runs/" + row["run"] + "/reviews",
            {
                "decision": "ACCEPTED",
                "version": s["version"],
                "reason": "Đã kiểm tra dữ liệu mô phỏng",
            },
            201,
        )
        reviewer.call(
            path + "/result-selections",
            {
                "version": decision["sessionVersion"],
                "runId": row["run"],
                "reason": "Chọn cho báo cáo thử nghiệm",
            },
            201,
        )
    assert reviewer.call("runs/" + lost)["attempt"] == 2
    job = reviewer.call(
        "exports",
        {
            "runIds": [x["run"] for x in rows],
            "format": "csv",
            "note": "Dữ liệu giả lập phục vụ nghiệm thu",
        },
        202,
    )
    key = "exports/" + job["exportId"]
    wait(lambda: reviewer.call(key), lambda x: x["status"] == "SUCCEEDED")
    report = reviewer.c.get(key + "/download").raise_for_status().content
    parsed = list(csv.reader(io.StringIO(report.decode("utf-8-sig"))))
    assert {r[7] for r in parsed[1:]} == {"FOCUS", "SLEEP"}
    assert {r[22] for r in parsed[1:]} == {x["run"] for x in rows}
    assert all(
        r[4] == "P01" and r[5] == DAY and r[24] == "ACCEPTED" for r in parsed[1:]
    )
    (DATA / "report-demo.csv").write_bytes(report)
    return {
        "scope": scope,
        "rows": rows,
        "report": key,
        "sha": hashlib.sha256(report).hexdigest(),
    }


def verify(stack, accounts, port, ref, version):
    p, nv, out, admin = [
        User(port, u, accounts) for u in ("p01", "admin", "p02", "admin")
    ]
    assert p.c.get(p.url + "/openapi.json").json()["info"]["version"] == version
    assert (
        p.c.post("sessions", headers={"X-CSRF-Token": ""}, json={}).status_code == 403
    )
    assert p.c.get(p.url + "/objects/").status_code == 404
    assert (
        stack.compose(
            "exec",
            "-T",
            "web",
            "python",
            "-c",
            "from pathlib import Path; print(not any(x.name in {'.env','accounts.txt','objects'} for x in Path('web/dist').rglob('*')))",
        )
        == "True"
    )
    scope = ref["scope"]
    url = f"studyId={scope['studyId']}&participantId={scope['participantId']}"
    assert len(p.call("sessions?" + url + "&experimentDate=" + DAY)["items"]) == 2
    days = p.call("calendar?" + url + "&from=" + DAY + "&to=" + DAY)["days"]
    assert len(days) == 2 and all(len(x["sessions"]) == 1 for x in days)
    for row in ref["rows"]:
        path = row["session"]
        result = nv.call(path)
        assert (
            result["participantId"] == scope["participantId"]
            and result["selectedRunId"] == row["run"]
        )
        assert result["currentRevision"]["endedAt"] == row["end"]
        item = p.call(path + "/datasets")["items"][0]["rawFile"]
        assert item["uploader"] == ("p01" if row["kind"] == "FOCUS" else "admin")
        file = "files/" + row["file"] + "/download"
        assert (
            hashlib.sha256(p.c.get(file).raise_for_status().content).hexdigest()
            == row["sha"]
        )
        assert (
            len(
                p.call(
                    "runs/"
                    + row["run"]
                    + "/signal?channel=ch1&from=0&to=3&maxBuckets=4"
                )["buckets"]
            )
            == 4
        )
        assert p.call("runs/" + row["run"] + "/reviews")["selected"]
        for forbidden in (path, file, "runs/" + row["run"] + "/results"):
            out.call(forbidden, status=404)
    assert (
        hashlib.sha256(
            nv.c.get(ref["report"] + "/download").raise_for_status().content
        ).hexdigest()
        == ref["sha"]
    )
    out.call(ref["report"] + "/download", status=404)
    assert any(
        x["username"] == "admin" and x["action"] == "SELECT_RESULT" and x["occurredAt"]
        for x in admin.call("audit-logs?size=100")["items"]
    )
    logs = stack.compose("logs", "--no-color", "web", "verifier", "analysis")
    assert all(
        value not in logs
        for value in [
            *accounts.values(),
            p.token,
            p.c.cookies["session"],
            "22:00:00.000,-3",
            "23:59:59.999,-3",
            "?until=",
            "Traceback",
        ]
    )
    assert stack.compose(*PSQL, "SELECT count(*) FROM current_choices") == "2"
    return True


def main(previous):
    current = "pulselab3-web:0.7.1"
    a = Stack.fresh(18731, current)
    b = None
    record = {
        "versions": ["0.7.1", "0.6.0", "0.7.1"],
        "samples": "synthetic",
        "sessions": 2,
    }
    try:
        t = NOW()
        a.compose("up", "--no-build", "-d", "--wait")
        record["freshInstallSeconds"] = round(NOW() - t, 2)
        accounts = dict(
            line.split()
            for line in (a.folder / "accounts.txt").read_text().splitlines()
        )
        ref = seed(a, accounts, 18731)
        record["interruptedQcAttemptRecovered"] = True
        record["source"] = verify(a, accounts, 18731, ref, "0.7.1")
        print("Source verified", flush=True)
        folder = a.folder / "snapshot"
        t = NOW()
        a.compose("stop", *WRITERS)
        info = a.backup(folder)
        record["backupSeconds"] = round(NOW() - t, 2)
        a.compose("stop", "db")
        b = Stack.fresh(18732, current)
        t = NOW()
        record["verifiedObjects"] = b.restore(folder)
        assert record["verifiedObjects"] == info["files"] == 5
        record["restoreSeconds"] = round(NOW() - t, 2)
        record["restored"] = verify(b, accounts, 18732, ref, "0.7.1")
        for img, version, key in [
            (previous, "0.6.0", "rollback"),
            (current, "0.7.1", "reupgrade"),
        ]:
            b.image = img
            t = NOW()
            b.compose("up", "-d", "--wait", "--no-build")
            record[key + "Seconds"] = round(NOW() - t, 2)
            record[key] = verify(b, accounts, 18732, ref, version)
        record["reportSha256"] = ref["sha"]
        EVIDENCE.write_text(json.dumps(record, indent=2) + "\n")
        print(record)
    finally:
        for stack in (a, b):
            if stack:
                stack.compose("stop")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("previous")
    main(parser.parse_args().previous)
