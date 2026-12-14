"""Read-only structural profiling of the supplied trial CSVs; no clinical scoring."""

import argparse
from collections import Counter
import csv
import hashlib
import json
import math
from pathlib import Path


def time_ms(value):
    hour, minute, second = value.split(":")
    seconds, millis = second.split(".")
    if not (len(hour) == len(minute) == len(seconds) == 2 and len(millis) == 3
            and all(part.isdigit() for part in (hour, minute, seconds, millis))):
        raise ValueError("Invalid HH:mm:ss.SSS")
    h, m, s = int(hour), int(minute), int(seconds)
    if not (0 <= h < 24 and 0 <= m < 60 and 0 <= s < 60 and len(millis) == 3):
        raise ValueError("Invalid HH:mm:ss.SSS")
    return ((h * 60 + m) * 60 + s) * 1000 + int(millis)


def profile(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    counts = Counter()
    categories = {}
    ranges = {}
    first = last = previous = previous_row = None
    midnight_candidates = []
    largest_forward_gap_ms = 0
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        rows = csv.reader(source, strict=True)
        headers = next(rows)
        if len(headers) != len(set(headers)):
            raise ValueError("Duplicate column names")
        if "time" not in headers:
            raise ValueError("Missing time column")
        for key in headers:
            if key in ("focus", "stage", "sensor", "battery"):
                categories[key] = Counter()
            elif key != "time":
                ranges[key] = [math.inf, -math.inf]
        time_index = headers.index("time")
        for row in rows:
            counts["data_rows"] += 1
            row_number = counts["data_rows"] + 1
            if len(row) != len(headers):
                counts["wrong_column_count"] += 1
                continue
            if row == previous_row:
                counts["adjacent_identical_rows"] += 1
            previous_row = row
            try:
                current = time_ms(row[time_index])
                if first is None:
                    first = row[time_index]
                last = row[time_index]
                if previous is not None:
                    delta = current - previous
                    if delta == 0:
                        counts["equal_adjacent_timestamps"] += 1
                    elif delta < -12 * 60 * 60 * 1000:
                        counts["midnight_candidates"] += 1
                        midnight_candidates.append({"csv_line": row_number, "time": row[time_index]})
                    elif delta < 0:
                        counts["other_backward_timestamps"] += 1
                    else:
                        largest_forward_gap_ms = max(largest_forward_gap_ms, delta)
                previous = current
            except ValueError:
                counts["invalid_time"] += 1
            for key, value in zip(headers, row):
                if not value.strip():
                    counts["blank_" + key] += 1
                    continue
                if key == "time":
                    continue
                try:
                    number = float(value)
                    if not math.isfinite(number):
                        counts["nonfinite_" + key] += 1
                        continue
                except ValueError:
                    counts["nonnumeric_" + key] += 1
                    continue
                if key in categories:
                    categories[key][value] += 1
                else:
                    ranges[key][0] = min(ranges[key][0], number)
                    ranges[key][1] = max(ranges[key][1], number)
    elapsed = None
    if first is not None and not counts["invalid_time"] and not counts["other_backward_timestamps"]:
        elapsed = (time_ms(last) - time_ms(first)) / 1000 + counts["midnight_candidates"] * 86400
    return {
        "filename": path.name,
        "size_bytes": path.stat().st_size,
        "sha256": digest.hexdigest(),
        "headers": headers,
        "counts": dict(counts),
        "first_time": first,
        "last_time": last,
        "observed_elapsed_seconds_assuming_midnight_rollover": elapsed,
        "largest_forward_gap_ms": largest_forward_gap_ms,
        "midnight_candidates": midnight_candidates,
        "value_counts": {key: dict(value) for key, value in categories.items()},
        "numeric_ranges": {key: value if math.isfinite(value[0]) else None for key, value in ranges.items()},
        "limitations": [
            "No stage/focus/sensor semantics or sample-rate assumptions.",
            "Equal timestamps and identical rows are counted, not deleted.",
            "Elapsed time is a clock span, not valid signal or sleep duration.",
        ],
    }


def self_test():
    from tempfile import TemporaryDirectory

    assert time_ms("23:59:59.999") == 86399999
    assert time_ms("00:00:00.001") == 1
    try:
        time_ms("24:00:00.000")
        raise AssertionError("Invalid hour accepted")
    except ValueError:
        pass
    try:
        time_ms("00:00:00.-01")
        raise AssertionError("Negative milliseconds accepted")
    except ValueError:
        pass
    with TemporaryDirectory() as directory:
        sample = Path(directory) / "test.csv"
        sample.write_text(
            "time,ch1,stage\n23:59:59.999,1,-1\n00:00:00.001,2,0\n"
            "00:00:00.001,2,0\n00:00:00.000,nan,1\n",
            encoding="utf-8",
        )
        result = profile(sample)
        assert result["counts"]["data_rows"] == 4
        assert result["counts"]["midnight_candidates"] == 1
        assert result["counts"]["equal_adjacent_timestamps"] == 1
        assert result["counts"]["adjacent_identical_rows"] == 1
        assert result["counts"]["other_backward_timestamps"] == 1
        assert result["counts"]["nonfinite_ch1"] == 1
        assert result["observed_elapsed_seconds_assuming_midnight_rollover"] is None
        sample.write_text("time,ch1\n23:59:59.999,1\n00:00:00.001,2\n", encoding="utf-8")
        assert abs(profile(sample)["observed_elapsed_seconds_assuming_midnight_rollover"] - 0.002) < 1e-8


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", nargs="?", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        print("Self-test: passed", flush=True)
    if args.folder:
        if args.output is None:
            parser.error("--output is required with folder")
        results = []
        for csv_path in sorted(args.folder.glob("*.csv")):
            result = profile(csv_path)
            results.append(result)
            print(json.dumps({"file": result["filename"], "rows": result["counts"]["data_rows"]}), flush=True)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
