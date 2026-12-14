"""Private, UUID-addressed multipart storage shared by the API and verifier."""

import hashlib
import os
import shutil
from pathlib import Path

from PIL import Image

from . import db

ROOT = Path(os.getenv("PULSE_STORAGE", db.LOCAL / "objects"))
PART = 16 * 1024**2
LIMITS = {
    "SART": min(10 * 1024**2, int(os.getenv("CSV_LIMIT", "1073741824"))),
    "RAW": min(2**30, int(os.getenv("CSV_LIMIT", "1073741824"))),
    "REFERENCE": min(10 * 1024**2, int(os.getenv("IMAGE_LIMIT", "10485760"))),
}


class Rejected(Exception):
    pass


def directory(u):
    return ROOT / "parts" / str(u["id"])


def target(u):
    return ROOT / "files" / str(u["id"])


def count(u):
    return (u["expected_size"] - 1) // u["part_size"] + 1


def length(u, n):
    return min(u["part_size"], u["expected_size"] - (n - 1) * u["part_size"])


def parts(u):
    result = []
    for path in directory(u).glob("*.part"):
        number, tag, _ = path.name.split(".")
        result.append(
            {"partNumber": int(number), "etag": tag, "byteSize": path.stat().st_size}
        )
    return sorted(result, key=lambda x: x["partNumber"])


def complete(u, entries):
    return len(entries) == count(u) and all(
        p["partNumber"] == i and p["byteSize"] == length(u, i)
        for i, p in enumerate(entries, 1)
    )


def store(u, n, data):
    root = directory(u)
    root.mkdir(parents=True, exist_ok=True)
    tag = hashlib.sha256(data).hexdigest()
    name = root / f"{n}.{tag}.part"
    existing = next(root.glob(f"{n}.*.part"), None)
    if existing and existing != name:
        raise Rejected("PART_CONFLICT")
    temp = root / f"{n}.tmp"
    with temp.open("wb") as out:
        out.write(data)
        out.flush()
        os.fsync(out.fileno())
    temp.replace(name)
    return tag


def validate_image(path, media):
    expected = {"image/jpeg": "JPEG", "image/png": "PNG"}[media]
    try:
        with Image.open(path, formats=[expected]) as img:
            if img.width * img.height > 20000000 or getattr(img, "is_animated", False):
                raise Rejected("IMAGE_LIMIT")
            img.verify()
        with Image.open(path, formats=[expected]) as img:
            img.load()
    except (
        Image.DecompressionBombError,
        OSError,
        ValueError,
        SyntaxError,
        OverflowError,
        EOFError,
    ) as exc:
        raise Rejected("INVALID_IMAGE") from exc


def assemble(u):
    """Keep parts until DB commit. A crash can only leave a private unlinked object."""
    path = target(u)
    path.parent.mkdir(parents=True, exist_ok=True)
    entries = parts(u)
    if not complete(u, entries):
        raise Rejected("SIZE_MISMATCH")
    digest = hashlib.sha256()
    tmp = path.with_suffix(".tmp")
    with tmp.open("wb") as out:
        for item in entries:
            tag = item["etag"]
            part = directory(u) / f"{item['partNumber']}.{tag}.part"
            check = hashlib.sha256()
            with part.open("rb") as stream:
                while chunk := stream.read(1024**2):
                    digest.update(chunk)
                    check.update(chunk)
                    out.write(chunk)
            if check.hexdigest() != tag:
                raise Rejected("CHECKSUM_MISMATCH")
        if out.tell() != u["expected_size"]:
            raise Rejected("SIZE_MISMATCH")
        out.flush()
        os.fsync(out.fileno())
    sha = digest.hexdigest()
    if u["expected_sha256"] and sha != u["expected_sha256"]:
        raise Rejected("CHECKSUM_MISMATCH")
    if u["purpose"] == "REFERENCE":
        validate_image(tmp, u["media_type"])
    tmp.replace(path)
    return sha


def cleanup(u):
    root = directory(u)
    if root.exists():
        shutil.rmtree(root)
    target(u).with_suffix(".tmp").unlink(missing_ok=True)
    if u["status"] != "COMPLETED":
        target(u).unlink(missing_ok=True)
