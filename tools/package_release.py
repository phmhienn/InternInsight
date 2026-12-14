"""Create a local source handover. Only approved source and evidence types enter the archive."""

import hashlib
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
BASE = [
    "README.md",
    ".env.example",
    ".dockerignore",
    ".gitignore",
    "Dockerfile",
    "compose.yaml",
    "requirements.txt",
    "requirements-dev.txt",
    "manage.py",
]
PATTERNS = [
    "server/*.py",
    "server/migrations/*.sql",
    "web/*.jsx",
    "web/*.js",
    "web/*.html",
    "web/*.css",
    "web/questions.json",
    "web/package*.json",
    "tools/*.py",
    "tests/*.py",
    "docs/*.md",
    "docs/phase-2/*.sql",
    "docs/phase-2/*.yaml",
    "docs/phase-2/examples.json",
    "docs/phase-2/verification.md",
    "docs/phase-2/sleep-*.csv",
    "docs/evidence/phase-7-*.json",
    "docs/evidence/phase-5-benchmark.json",
    "docs/evidence/sample-profile.json",
    "docs/phase-7/openapi.json",
    "docs/phase-7/NGHIEM-THU.md",
    "docs/phase-7/focus-demo.csv",
    "docs/phase-7/report-demo.csv",
    "prototype/*.js",
    "prototype/*.html",
    "prototype/*.css",
]


def build():
    files = {ROOT / name for name in BASE}
    for pattern in PATTERNS:
        hits = list(ROOT.glob(pattern))
        if not hits:
            raise FileNotFoundError(pattern)
        files.update(hits)
    target = ROOT / ".local" / "release" / "PulseLab-0.7.1.zip"
    target.parent.mkdir(exist_ok=True, parents=True)
    with ZipFile(target, "w", ZIP_DEFLATED) as archive:
        for path in sorted(files):
            if path.resolve() != path or path.stat().st_size > 2_000_000:
                raise ValueError(path)
            name = path.relative_to(ROOT).as_posix()
            data = path.read_bytes()
            if path.suffix == ".md":
                doc = data.decode("utf8")
                doc = re.sub(r"https://(?:drive|docs)\.google\.com/[^)\s]+", "#", doc)
                doc = re.sub(
                    r"(?i)C:[/\\]Users[/\\][^/\\]+[/\\]Downloads[/\\]VKIST[/\\][^/\\]+[/\\]Ngay 29\.10\.2026",
                    "D:/sample",
                    doc,
                )
                doc = re.sub(r"(?i)\bsart_[a-z]+[0-9]+\b", "sart_sample", doc)
                data = doc.encode("utf8")
            archive.writestr(name, data)
    with ZipFile(target) as archive:
        assert archive.testzip() is None
        assert len(archive.namelist()) == len(files)
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    target.with_suffix(".zip.sha256").write_text(
        digest + "  " + target.name + "\n", encoding="ascii"
    )
    print(target, len(files), digest)


if __name__ == "__main__":
    build()
