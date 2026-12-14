"""Offline snapshot. Restore only into a new Compose project and empty volumes."""

import argparse
import hashlib
import json
import os
import re
import secrets
import subprocess
import tarfile
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / ".local"
DB = ("exec", "-T", "db")
PSQL = (
    *DB,
    "psql",
    "-X",
    "-v",
    "ON_ERROR_STOP=1",
    "-U",
    "pulse_owner",
    "-d",
    "pulse",
    "-Atc",
)
TAR = ("run", "--rm", "--no-deps", "-T", "web", "tar", "-C", "/srv/objects")
WRITERS = ("web", "verifier", "analysis")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def validate_archive(path):
    result = {}
    with tarfile.open(path, mode="r|") as ar:
        for ent in ar:
            name = ent.name.removeprefix("./")
            if name == "." and ent.isdir():
                continue
            if not re.fullmatch(
                r"(files|parts|signals|reports)(/[a-zA-Z0-9.-]+){0,2}", name
            ) or any(x in {".", ".."} for x in name.split("/")):
                raise ValueError("Unexpected storage path")
            if ent.isdir():
                continue
            if not ent.isfile() or name in result:
                raise ValueError("Unexpected archive entry")
            with ar.extractfile(ent) as fh:
                h = hashlib.sha256()
                while block := fh.read(1024 * 1024):
                    h.update(block)
                result[name] = h.hexdigest()
    return result


class Stack:
    def __init__(self, project="pulselab3", image=None):
        if project != "pulselab3" and not re.fullmatch(r"pulse7[a-f0-9]{12}", project):
            raise ValueError("Unknown project")
        self.name = project
        self.folder = LOCAL / ("docker" if project == "pulselab3" else project)
        self.envfile = (
            ROOT / ".env" if project == "pulselab3" else self.folder / "compose.env"
        )
        self.image = image

    @classmethod
    def fresh(cls, port, image):
        if not (1024 <= port <= 65535) or port == 8713:
            raise ValueError("Use a different local port")
        obj = cls("pulse7" + uuid4().hex[:12])
        obj.folder.mkdir(mode=0o700, parents=True, exist_ok=False)
        with obj.envfile.open("x", encoding="utf8") as f:
            f.write(
                f"PULSE_PORT={port}\nPULSE_IMAGE={image}\nPULSE_LOCAL=./.local/{obj.name}\n"
            )
            for key in ("PL_APP", "PL_OWNER"):
                f.write(key + "=" + secrets.token_hex(32) + "\n")
        print("New local project", obj.name, flush=True)
        return obj

    def compose(self, *args, stdin=None, stdout=None):
        env = os.environ.copy()
        if self.name != "pulselab3":
            for key in (
                "PL_APP",
                "PL_OWNER",
                "PULSE_IMAGE",
                "PULSE_LOCAL",
                "PULSE_PORT",
            ):
                env.pop(key, None)
        if self.image:
            env["PULSE_IMAGE"] = self.image
        cmd = [
            "docker",
            "compose",
            "-f",
            "compose.yaml",
            "--env-file",
            str(self.envfile),
            "-p",
            self.name,
            *args,
        ]
        r = subprocess.run(
            cmd,
            cwd=ROOT,
            env=env,
            check=True,
            stdin=stdin,
            stdout=stdout or subprocess.PIPE,
        )
        return r.stdout.decode("utf8").strip() if stdout is None else None

    def quiet(self):
        active = set(
            self.compose("ps", "--status", "running", "--services").splitlines()
        )
        if active != {"db"}:
            raise RuntimeError("Keep only db running during snapshot or restore")

    def inventory(self):
        rows = self.compose(
            *PSQL,
            """SELECT CASE WHEN purpose<>'ARTIFACT' THEN 'files/'
              WHEN session_id IS NULL THEN 'reports/' ELSE 'signals/' END||object_key||'|'||sha256
              FROM file_objects WHERE storage_status='READY' ORDER BY object_key""",
        )
        return dict(line.split("|") for line in rows.splitlines())

    def verify_store(self):
        code = """import hashlib,json,pathlib
root=pathlib.Path('/srv/objects')
out={}
for p in root.rglob('*'):
 if p.is_file():
  with p.open('rb') as f:out[p.relative_to(root).as_posix()]=hashlib.file_digest(f,'sha256').hexdigest()
print(json.dumps(out))"""
        actual = json.loads(
            self.compose("run", "--rm", "--no-deps", "-T", "web", "python", "-c", code)
        )
        if not self.inventory().items() <= actual.items():
            raise RuntimeError("Restored objects differ from database")
        return actual

    def backup(self, folder):
        self.quiet()
        folder.mkdir(parents=True, mode=0o700, exist_ok=False)
        with (folder / "db.dump").open("xb") as f:
            self.compose(
                *DB,
                "pg_dump",
                "-U",
                "pulse_owner",
                "-d",
                "pulse",
                "-Fc",
                "--no-acl",
                "--no-owner",
                stdout=f,
            )
        with (folder / "objects.tar").open("xb") as f:
            self.compose(*TAR, "-cf", "-", ".", stdout=f)
        self.quiet()
        objects = validate_archive(folder / "objects.tar")
        if not self.inventory().items() <= objects.items():
            raise RuntimeError("Missing or damaged object")
        manifest = {
            "utc": datetime.now(UTC).isoformat(),
            "files": len(objects),
            "sha256": {k: digest(folder / k) for k in ("db.dump", "objects.tar")},
        }
        (folder / "manifest.json").write_text(
            json.dumps(manifest, indent=2), encoding="utf8"
        )
        return manifest

    def restore(self, folder):
        if self.name == "pulselab3":
            raise ValueError("Restore requires a new project")
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf8"))
        for key in ("db.dump", "objects.tar"):
            if digest(folder / key) != manifest["sha256"][key]:
                raise ValueError("Damaged backup")
        objects = validate_archive(folder / "objects.tar")
        self.compose("up", "-d", "--wait", "db")
        self.quiet()
        if (
            self.compose(
                *PSQL, "SELECT count(*) FROM pg_tables WHERE schemaname='public'"
            )
            != "0"
        ):
            raise RuntimeError("Database must be empty")
        if self.compose(
            "run", "--rm", "--no-deps", "-T", "web", "ls", "-A", "/srv/objects"
        ):
            raise RuntimeError("Object store must be empty")
        with (folder / "db.dump").open("rb") as f:
            self.compose(
                *DB,
                "pg_restore",
                "-U",
                "pulse_owner",
                "-d",
                "pulse",
                "--single-transaction",
                "--no-owner",
                "--no-acl",
                stdin=f,
            )
        with (folder / "objects.tar").open("rb") as f:
            self.compose(*TAR, "--no-same-owner", "-xf", "-", stdin=f)
        if objects != self.verify_store():
            raise RuntimeError("Restored storage does not match snapshot")
        self.compose(
            *PSQL, "UPDATE auth_sessions SET revoked_at=now() WHERE revoked_at IS NULL"
        )
        self.compose("up", "--no-build", "-d", "--wait")
        return len(objects)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["backup", "restore"])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--port", type=int, default=18713)
    parser.add_argument("--image", default="pulselab3-web:local")
    opt = parser.parse_args()
    if opt.action == "backup":
        print(Stack().backup(opt.folder))
    else:
        print("Verified files", Stack.fresh(opt.port, opt.image).restore(opt.folder))
