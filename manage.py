"""Bootstrap a private development instance without touching installed PostgreSQL services."""

import os
import secrets
import shutil
import subprocess
import sys
from pathlib import Path

from server.bootstrap import setup
from server.db import LOCAL, PG_PORT, connect, migrate


def pg(tool, *args, check=True):
    exe = shutil.which(tool) or Path(
        os.getenv("PGBIN", r"C:\Program Files\PostgreSQL\18\bin")
    ) / (tool + ".exe")
    return subprocess.run(
        [exe, *args],
        check=check,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def prepare():
    LOCAL.mkdir(exist_ok=True)
    data = LOCAL / "pgdata"
    if not (data / "PG_VERSION").exists():
        for name in ("pulse_owner", "pulse_app"):
            if not (LOCAL / name).exists():
                (LOCAL / name).write_text(secrets.token_hex(32), encoding="ascii")
        pg(
            "initdb",
            "-D",
            data,
            "-U",
            "pulse_owner",
            "--auth=scram-sha-256",
            "--pwfile=" + str(LOCAL / "pulse_owner"),
            "--encoding=UTF8",
            "--locale=C",
        )
    if pg("pg_ctl", "-D", data, "status", check=False).returncode:
        pg(
            "pg_ctl",
            "-D",
            data,
            "-l",
            LOCAL / "pg.log",
            "-o",
            f"-h 127.0.0.1 -p {PG_PORT}",
            "-w",
            "start",
        )
    setup((LOCAL / "pulse_app").read_text().strip())


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "start"
    if command == "stop":
        pg("pg_ctl", "-D", LOCAL / "pgdata", "-m", "fast", "-w", "stop")
    elif command == "migrate":
        with connect(owner=True) as db:
            migrate(db)
    elif command in ("start", "setup"):
        if os.getenv("DATABASE_URL"):
            raise SystemExit(
                "Use migrate and uvicorn separately for an external database."
            )
        prepare()
        if command == "start":
            import uvicorn

            with (
                subprocess.Popen([sys.executable, "-m", "server.verifier"]) as worker,
                subprocess.Popen([sys.executable, "-m", "server.worker"]) as analysis,
            ):
                try:
                    uvicorn.run(
                        "server.app:app", host="127.0.0.1", port=8713, access_log=False
                    )
                finally:
                    worker.terminate()
                    analysis.terminate()
    else:
        raise SystemExit("Use setup, start, stop or migrate")
