"""Independent SART2 scoring. Never infer a trial participant or date from a file."""

import csv
import math
from collections import defaultdict
from statistics import fmean

from .storage import Rejected

COLUMNS = {
    "test",
    "block",
    "go_trial",
    "rating",
    "attention_rating",
    "reaction_duration",
    "status",
    "key",
}


def summarize(path):
    trials = correct = all_rows = omissions = commissions = 0
    ratings = []
    times = defaultdict(list)
    legacy = defaultdict(list)
    blocks = set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        fields = reader.fieldnames or []
        if not COLUMNS.issubset(fields) or len(set(fields)) != len(fields):
            raise Rejected("SART_HEADER")
        for row in reader:
            if None in row or None in row.values():
                raise Rejected("SART_ROW")
            block = int(row["block"])
            if block <= 0:
                continue
            all_rows += 1
            duration = float(row["reaction_duration"] or 0)
            if not math.isfinite(duration) or not 0 <= duration <= 86400:
                raise Rejected("SART_ROW")
            if duration:
                legacy[block].append(duration)
            if row["rating"]:
                if row["attention_rating"]:
                    rating = float(row["attention_rating"])
                    if not math.isfinite(rating) or not 1 <= rating <= 5:
                        raise Rejected("SART_ROW")
                    ratings.append(rating)
                continue
            if row["test"] != "1":
                continue
            go = float(row["go_trial"])
            status = float(row["status"])
            if go not in (0, 1) or status not in (0, 1):
                raise Rejected("SART_ROW")
            blocks.add(block)
            trials += 1
            right = row["key"] == "space" if go else not row["key"]
            correct += int(right and status == 1)
            omissions += int(go and not row["key"])
            commissions += int(not go and bool(row["key"]))
            if duration:
                times[block].append(duration)
    if not trials:
        raise Rejected("SART_EMPTY")

    def rt(groups):
        values = [fmean(groups[b]) for b in blocks if groups[b]]
        return fmean(values) * 1000 if values else None

    return {
        "method": "sart2-trials-v1",
        "trials": trials,
        "correct": correct,
        "blocks": len(blocks),
        "accuracy": 100 * correct / trials,
        "rtMs": rt(times),
        "rtBlocks": sum(bool(times[b]) for b in blocks),
        "ratings": len(ratings),
        "meanRating": fmean(ratings) if ratings else None,
        "omissions": omissions,
        "commissions": commissions,
        "legacy": {
            "method": "all-rows-v1",
            "rows": all_rows,
            "accuracy": 100 * correct / all_rows,
            "rtMs": rt(legacy),
        },
    }


def report(path):
    try:
        return summarize(path)
    except (ValueError, csv.Error, OverflowError) as exc:
        raise Rejected("SART_ROW") from exc
