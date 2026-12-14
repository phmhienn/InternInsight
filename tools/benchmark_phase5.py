"""Read local CSV samples, validate the reference and measure parse/graph cost."""

import argparse
import json
import time
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo

import psutil

from server import analysis, db


def benchmark(root, sample):
    path = root / sample["filename"]
    assert path.stat().st_size == sample["size_bytes"]
    kind = "SLEEP" if sample["headers"][-1] == "stage" else "FOCUS"
    zone = ZoneInfo("Asia/Ho_Chi_Minh")
    start = datetime.fromisoformat("2026-10-29T" + sample["first_time"]).replace(
        tzinfo=zone
    )
    end = datetime.fromisoformat("2026-10-29T" + sample["last_time"]).replace(
        tzinfo=zone
    )
    if kind == "SLEEP":
        end += timedelta(days=1)
    meta = {
        "experiment_date": start.date(),
        "started_at": start,
        "ended_at": end,
        "timezone": zone.key,
    }
    proc = psutil.Process()
    peak = 0

    def measure(_):
        nonlocal peak
        peak = max(peak, proc.memory_info().rss)

    t0 = time.perf_counter()
    report = analysis.qc(path, kind, meta, measure, sample["sha256"])
    t1 = time.perf_counter()
    ct = sample["counts"]
    counts = report["counts"]
    assert report["verdict"] == "PASS", report["findings"]
    for key, col in (
        ("dataRows", "data_rows"),
        ("equalAdjacentTimestamps", "equal_adjacent_timestamps"),
        ("adjacentIdenticalRows", "adjacent_identical_rows"),
        ("midnightCandidates", "midnight_candidates"),
    ):
        assert counts[key] == ct.get(col, 0), (key, counts[key])
    assert report["distributions"] == sample["value_counts"]
    assert counts["largestForwardGapMs"] == sample["largest_forward_gap_ms"]
    assert report["clock"]["spanMs"] == round(
        sample["observed_elapsed_seconds_assuming_midnight_rollover"] * 1000
    )
    with TemporaryDirectory() as directory:
        binary = Path(directory) / "signal"
        with binary.open("wb") as f:
            metrics, _ = analysis.analyze(
                path, kind, report, f, measure, sample["sha256"]
            )
        t2 = time.perf_counter()
        sizes = []
        for channel in ("ch1", "ch2"):
            graph = analysis.envelope(binary, channel, 0, counts["dataRows"] - 1, 5000)
            assert len(graph) == 5000
            assert [
                min(b["min"] for b in graph),
                max(b["max"] for b in graph),
            ] == sample["numeric_ranges"][channel]
            sizes.append(len(json.dumps(graph, separators=(",", ":"))))
            import numpy as np

            pos = counts["dataRows"] // 2
            region = analysis.envelope(binary, channel, pos, pos + 513, 47)
            original = np.fromfile(
                binary, dtype="<f8", count=1028, offset=pos * 16
            ).reshape((-1, 2))[:, 0 if channel == "ch1" else 1]
            for b in region:
                x = original[b["from"] - pos : b["to"] - pos + 1]
                assert b["min"] == min(x) and b["max"] == max(x)
        t3 = time.perf_counter()
        mem = proc.memory_info()
        print(
            json.dumps(
                {
                    "kind": kind,
                    "counts": counts,
                    "labelCounts": report["distributions"][analysis.LABEL[kind]],
                    "qcSeconds": round(t1 - t0, 3),
                    "analysisSeconds": round(t2 - t1, 3),
                    "graphSeconds": round(t3 - t2, 3),
                    "peakRSSMiB": round(
                        max(peak, getattr(mem, "peak_wset", mem.rss)) / 2**20, 1
                    ),
                    "maxGraphBytes": sizes,
                    "sha256": sample["sha256"],
                    "signalBytes": binary.stat().st_size,
                    "channelStatistics": {
                        m["code"]: m["value"]
                        for m in metrics
                        if m["code"].startswith("ch")
                    },
                }
            ),
            flush=True,
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    for reference in json.loads(
        (db.ROOT / "docs/evidence/sample-profile.json").read_text(encoding="utf8")
    ):
        benchmark(args.folder, reference)
