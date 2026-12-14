"""Opt-in local acceptance measurement. Run explicitly with pytest -s."""

import asyncio
import json
import math
import os
import platform
import socket
import sys
import time
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

import httpx
import psutil
import uvicorn
from clients import DAY, PW, session

from server import db, storage
from server.app import app

USERS = 20
OUT = db.ROOT / "docs/evidence"
WARM = 60
DURATION = 300
CLOCK = time.perf_counter


def record(name, value):
    (OUT / ("phase-7-final-" + name + ".json")).write_text(
        json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf8"
    )
    print(name, flush=True)


def describe(values):
    times = sorted(t for t, _ in values)
    errors = Counter(code for _, code in values if code != "200")
    return {
        "requests": len(times),
        "p95Ms": round(times[math.ceil(0.95 * len(times)) - 1], 2),
        "errors": dict(errors),
        "errorRate": sum(errors.values()) / len(times),
    }


async def measure(users, paths):
    rows = {k: [] for k in paths}
    start = CLOCK()

    async def visitor(i, c):
        n = i
        while CLOCK() < start + WARM + DURATION:
            k = list(paths)[n % len(paths)]
            t = CLOCK()
            try:
                response = await c.get(paths[k])
                code = str(response.status_code)
                if code == "200" and not response.json().get(
                    {"calendar": "days", "list": "items", "detail": "id"}[k]
                ):
                    code = "empty"
            except (httpx.HTTPError, ValueError) as ex:
                code = type(ex).__name__
            elapsed = CLOCK() - t
            if t >= start + WARM:
                rows[k].append((1000 * elapsed, code))
            n += 1
            await asyncio.sleep(max(0, 1 - elapsed))

    await asyncio.gather(*(visitor(i, c) for i, c in enumerate(users)))
    return {k: describe(v) for k, v in rows.items()}


async def sleep_loop(samples):
    start = CLOCK()
    while CLOCK() - start < WARM + DURATION or len(samples) < 3:
        proc = await asyncio.create_subprocess_exec(
            sys.executable,
            "-c",
            "import json,sys; from tools.benchmark_phase5 import benchmark,db,Path; refs=json.loads((db.ROOT/'docs/evidence/sample-profile.json').read_text(encoding='utf8')); benchmark(Path(sys.argv[1]),next(x for x in refs if x['headers'][-1]=='stage'))",
            os.environ["PULSE_SLEEP_DIR"],
            stdout=asyncio.subprocess.PIPE,
        )
        data, _ = await proc.communicate()
        assert proc.returncode == 0
        x = json.loads(data)
        assert x["counts"]["dataRows"] == 6319250
        if samples:
            for key in (
                "counts",
                "labelCounts",
                "channelStatistics",
                "sha256",
                "signalBytes",
                "maxGraphBytes",
            ):
                assert x[key] == samples[0][key]
        samples.append(x)
        record("sleep", samples)


async def suite(url, paths):
    users = []
    try:
        for i in range(USERS):
            c = httpx.AsyncClient(base_url=url + "/api/v1/", timeout=8, trust_env=False)
            users.append(c)
            token = (await c.get("auth/csrf")).raise_for_status().json()["token"]
            (
                await c.post(
                    "auth/login",
                    headers={"Origin": url, "X-CSRF-Token": token},
                    json={"username": f"trial{i}", "password": PW},
                )
            ).raise_for_status()
            for path in paths.values():
                (await c.get(path)).raise_for_status()
        print("Starting idle trial", flush=True)
        idle = await measure(users, paths)
        record("idle", idle)
        samples = []
        task = asyncio.create_task(sleep_loop(samples))
        busy = await measure(users, paths)
        record("busy", busy)
        await task
        assert all(x["peakRSSMiB"] < 1024 for x in samples)
        assert all(
            not x["errors"] and x["p95Ms"] < 1000
            for trial in [idle, busy]
            for x in trial.values()
        )
    finally:
        for c in users:
            await c.aclose()


def test_measure(setup, monkeypatch):
    admin, sid, people = setup
    e = people["P01"]
    assert (
        Path(os.environ["PULSE_SLEEP_DIR"]) / "2026-10-29_225727_sleep_sound_raw.csv"
    ).is_file()
    ids = [
        admin.call("/sessions", session(e, k), 201)["id"] for k in ("FOCUS", "SLEEP")
    ]
    with db.connect() as conn:
        for i in range(USERS):
            conn.execute(
                "INSERT INTO users(username,password_hash,role,must_change_password) SELECT %s,password_hash,'ADMIN',false FROM users WHERE username='admin'",
                (f"trial{i}",),
            )
        pg = conn.execute("SHOW server_version").fetchone()["server_version"]
    record(
        "host",
        {
            "os": platform.platform(),
            "cpu": platform.processor(),
            "logical": psutil.cpu_count(),
            "ramGiB": round(psutil.virtual_memory().total / 2**30, 1),
            "python": platform.python_version(),
            "postgres": pg,
            "uvicorn": uvicorn.__version__,
            "app": app.version,
            "users": USERS,
            "role": "ADMIN",
            "poolMax": 12,
            "warmSeconds": WARM,
            "measureSeconds": DURATION,
            "sessions": 2,
            "targetIntervalPerUserMs": 1000,
        },
    )
    scope = f"studyId={sid}&participantId={e['participantId']}"
    paths = {
        "calendar": f"calendar?{scope}&from=2026-12-01&to=2026-12-31",
        "list": f"sessions?{scope}&experimentDate={DAY}",
        "detail": "sessions/" + ids[0],
    }
    with TemporaryDirectory() as tmp, socket.socket() as sock:
        monkeypatch.setattr(storage, "ROOT", Path(tmp))
        sock.bind(("127.0.0.1", 0))
        http = uvicorn.Server(uvicorn.Config(app, access_log=False, log_level="error"))
        thread = Thread(target=http.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(120):
                if http.started:
                    break
                time.sleep(0.05)
            assert http.started
            asyncio.run(suite(f"http://127.0.0.1:{sock.getsockname()[1]}", paths))
        finally:
            http.should_exit = True
            thread.join(timeout=10)
