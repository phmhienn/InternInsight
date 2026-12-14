"""Descriptive v1. A CSV record is a single line, sample order is immutable."""

import csv
import hashlib
import math
import re
from collections import Counter
from zoneinfo import ZoneInfo

import numpy as np

DAY = 86400000
CLOCK = re.compile(r"([01][0-9]|2[0-3]):([0-5][0-9]):([0-5][0-9])\.([0-9]{3})")
BASE = ["time", "ch1", "ch2", "sensor", "x", "y", "z", "battery"]
LABEL = {"FOCUS": "focus", "SLEEP": "stage"}
MAX_LINE = 8192
MAX_CODES = 1024


class Invalid(Exception):
    pass


def records(path, beat, sha=None):
    digest = hashlib.sha256()
    with path.open("rb") as file:
        line = 0
        while raw := file.readline(MAX_LINE + 1):
            line += 1
            if len(raw) > MAX_LINE:
                raise Invalid(
                    "LINE_LIMIT", line, "Rút ngắn dòng CSV xuống tối đa 8192 byte."
                )
            digest.update(raw)
            try:
                text = raw.decode("utf-8" if line > 1 else "utf-8-sig")
                if "\x00" in text:
                    raise csv.Error
                row = next(csv.reader([text], strict=True))
            except UnicodeDecodeError as exc:
                raise Invalid(
                    "ENCODING", line, "Lưu lại tệp với mã hóa UTF-8."
                ) from exc
            except csv.Error as exc:
                raise Invalid(
                    "CSV_FORMAT", line, "Kiểm tra dấu ngoặc kép và dấu phẩy."
                ) from exc
            if line % 16384 == 0:
                beat(file.tell())
            yield line, row
    if sha and digest.hexdigest() != sha:
        raise Invalid(
            "HASH_MISMATCH", 1, "Tệp đã thay đổi sau xác minh. Hãy nộp lại bản gốc."
        )


def clock_info(meta, first, last, rollovers, bad):
    info = {"first": first, "last": last, "spanMs": None, "reason": None}
    if bad or first is None or last is None or rollovers > 1:
        info["reason"] = "CLOCK_AMBIGUOUS"
        return info
    if not all(
        meta.get(k) for k in ["started_at", "ended_at", "experiment_date", "timezone"]
    ):
        info["reason"] = "CONFIRM_DATES"
        return info
    zone = ZoneInfo(meta["timezone"])
    start, end = (meta[k].astimezone(zone) for k in ("started_at", "ended_at"))

    def ms(dt):
        return (
            (dt.hour * 60 + dt.minute) * 60 + dt.second
        ) * 1000 + dt.microsecond // 1000

    def parse(t):
        h, m, s, f = map(int, CLOCK.fullmatch(t).groups())
        return ((h * 60 + m) * 60 + s) * 1000 + f

    a, b = parse(first), parse(last)
    # The form captures minutes. Do not infer dates solely from a backwards step.
    if (
        start.date() != meta["experiment_date"]
        or (end.date() - start.date()).days != rollovers
        or abs(ms(start) - a) >= 60000
        or abs(ms(end) - b) >= 60000
        or start.utcoffset() != end.utcoffset()
    ):
        info["reason"] = "CLOCK_METADATA_MISMATCH"
    else:
        info["spanMs"] = b - a + rollovers * DAY
    return info


def numeric(cell):
    if not cell.strip():
        return "EMPTY"
    if "_" in cell or not cell.isascii():
        return "TEXT"
    try:
        value = float(cell)
    except ValueError:
        return "TEXT"
    if not math.isfinite(value):
        return "NON_FINITE"
    if abs(value) > 1e140:
        return "OUT_OF_RANGE"
    return value


def qc(path, kind, meta, beat=lambda _: None, sha=None):
    columns = [*BASE, LABEL[kind]]
    dist = {k: Counter() for k in ("sensor", "battery", columns[-1])}
    issues = {}
    counts = {
        "dataRows": 0,
        "equalAdjacentTimestamps": 0,
        "adjacentIdenticalRows": 0,
        "midnightCandidates": 0,
        "backwardSteps": 0,
        "invalidTimes": 0,
        "largestForwardGapMs": 0,
    }
    excluded = Counter()

    def issue(code, action, row=None, col=None, level="WARN"):
        event = issues.setdefault(
            (code, col),
            {"code": code, "severity": level, "action": action, "count": 0, "rows": []},
        )
        if col:
            event["column"] = col
        event["count"] += 1
        if row and len(event["rows"]) < 20:
            event["rows"].append(row)

    previous = last = first = prev_time = None
    blocked = False
    try:
        if not meta.get("qc_policy_json", {}).get("allowBom", True):
            with path.open("rb") as raw:
                if raw.read(3) == b"\xef\xbb\xbf":
                    raise Invalid(
                        "BOM", 1, "Lưu CSV không BOM hoặc chọn cấu hình cho phép BOM."
                    )
        it = records(path, beat, sha)
        _, header = next(it, (0, []))
        if not header:
            raise Invalid("EMPTY_FILE", 1, "Chọn tệp có tiêu đề và dữ liệu.")
        if len(header) != len(set(header)):
            raise Invalid(
                "DUPLICATE_COLUMN", 1, "Mỗi tên cột chỉ được xuất hiện một lần."
            )
        if header != columns:
            for col in columns:
                if col not in header:
                    issue(
                        "MISSING_COLUMN",
                        "Bổ sung cột bị thiếu hoặc kiểm tra loại phiên.",
                        1,
                        col,
                        "BLOCKED",
                    )
            raise Invalid(
                "SCHEMA_MISMATCH", 1, "Dùng đúng thứ tự cột " + ", ".join(columns) + "."
            )
        for line, row in it:
            if len(row) != len(columns):
                raise Invalid(
                    "FIELD_COUNT", line, "Cần đúng 9 trường phân cách bằng dấu phẩy."
                )
            counts["dataRows"] += 1
            if row == previous:
                counts["adjacentIdenticalRows"] += 1
            previous = row
            match = CLOCK.fullmatch(row[0])
            if not match:
                counts["invalidTimes"] += 1
                issue("INVALID_TIME", "Sửa giờ theo HH:mm:ss.SSS.", line, "time")
                prev_time = None
            else:
                h, m, s, f = map(int, match.groups())
                t = ((h * 60 + m) * 60 + s) * 1000 + f
                last = row[0]
                if first is None:
                    first = last
                if prev_time is not None:
                    delta = t - prev_time
                    if delta == 0:
                        counts["equalAdjacentTimestamps"] += 1
                    elif delta < -DAY // 2:
                        counts["midnightCandidates"] += 1
                        issue(
                            "MIDNIGHT",
                            "Đối chiếu ngày kết thúc phiên qua đêm.",
                            line,
                            "time",
                            "INFO",
                        )
                        delta += DAY
                    elif delta < 0:
                        counts["backwardSteps"] += 1
                        issue(
                            "BACKWARDS",
                            "Kiểm tra thiết bị đặt lại giờ hoặc dòng sai thứ tự.",
                            line,
                            "time",
                        )
                    counts["largestForwardGapMs"] = max(
                        counts["largestForwardGapMs"], delta
                    )
                prev_time = t
            for idx in range(1, 9):
                cell = row[idx]
                value = numeric(cell)
                name = columns[idx]
                if isinstance(value, str):
                    excluded[name] += 1
                    issue(
                        value,
                        "Kiểm tra ô số. Loại riêng ô lỗi khỏi thống kê của cột.",
                        line,
                        name,
                    )
                elif name in dist:
                    key = cell.strip()
                    if len(key) > 48 or (
                        len(dist[name]) >= MAX_CODES and key not in dist[name]
                    ):
                        raise Invalid(
                            "CODE_LIMIT",
                            line,
                            "Kiểm tra cột mã. Tối đa 1024 mã mỗi cột, 48 ký tự mỗi mã.",
                        )
                    dist[name][key] += 1
        if not counts["dataRows"]:
            raise Invalid("NO_RECORDS", 1, "Tệp chỉ có tiêu đề. Nộp bản có dữ liệu đo.")
    except Invalid as exc:
        code, line, action = exc.args
        issue(code, action, line, level="BLOCKED")
        blocked = True
    clock = clock_info(
        meta,
        first,
        last,
        counts["midnightCandidates"],
        blocked or counts["invalidTimes"] or counts["backwardSteps"],
    )
    if not blocked:
        if clock["reason"]:
            issue(
                clock["reason"],
                "Đối chiếu ngày, giờ bắt đầu và kết thúc với CSV. Chưa tính khoảng đồng hồ.",
            )
        for col, n in excluded.items():
            if n == counts["dataRows"]:
                issue(
                    "NO_VALID_VALUES",
                    "Không có mẫu số hợp lệ. Kiểm tra cột và nộp bản sửa.",
                    col=col,
                )
        if counts["equalAdjacentTimestamps"]:
            issue(
                "EQUAL_TIMES",
                "Giữ đủ các mẫu trùng thời gian, dùng thứ tự mẫu trên đồ thị.",
                col="time",
                level="INFO",
            )
            issues["EQUAL_TIMES", "time"]["count"] = counts["equalAdjacentTimestamps"]
        issue(
            "NO_MAPPING",
            "Chưa có bảng quy đổi. Các tỷ lệ tính theo dòng, không theo thời lượng.",
            level="INFO",
        )
    verdict = (
        "BLOCKED"
        if blocked
        else "WARN"
        if any(x["severity"] == "WARN" for x in issues.values())
        else "PASS"
    )
    return {
        "verdict": verdict,
        "counts": counts,
        "findings": list(issues.values()),
        "clock": clock,
        "capabilities": {
            "rowStatistics": not blocked,
            "clockSpan": clock["spanMs"] is not None,
            "stageDurations": False,
            "domainScore": False,
        },
        "excluded": dict(excluded),
        "distributions": {k: dict(v) for k, v in dist.items()},
    }


class Moments:
    def __init__(self):
        self.n = 0
        self.mean = self.m2 = self.ss = 0.0
        self.low = math.inf
        self.high = -math.inf

    def add(self, values):
        x = values[np.isfinite(values)]
        k = len(x)
        if not k:
            return
        self.low = min(self.low, float(x.min()))
        self.high = max(self.high, float(x.max()))
        avg = float(x.mean())
        delta = avg - self.mean
        n = self.n + k
        self.m2 += float(np.square(x - avg).sum()) + delta * delta * self.n * k / n
        self.mean += delta * k / n
        self.n = n
        self.ss += float(np.square(x).sum())

    def values(self):
        if not self.n:
            return [None] * 5
        return [
            self.low,
            self.high,
            self.mean,
            math.sqrt(self.m2 / self.n),
            math.sqrt(self.ss / self.n),
        ]


def analyze(path, kind, report, out, beat=lambda _: None, sha=None, chunk_size=32768):
    if report["verdict"] == "BLOCKED":
        raise ValueError("Blocked QC")
    moments = [Moments(), Moments()]
    total = report["counts"]["dataRows"]
    digest = hashlib.sha256()
    batch = []

    def flush():
        values = np.array(batch, dtype="<f8")
        for i, acc in enumerate(moments):
            acc.add(values[:, i])
        raw = values.tobytes()
        out.write(raw)
        digest.update(raw)
        batch.clear()

    def channel(cell):
        value = numeric(cell)
        return math.nan if isinstance(value, str) else value

    for line, row in records(path, beat, sha):
        if line == 1:
            continue
        if len(row) != 9:
            raise Invalid("INPUT_CHANGED")
        batch.append((channel(row[1]), channel(row[2])))
        if len(batch) == chunk_size:
            flush()
    if batch:
        flush()
    if out.tell() != total * 16:
        raise Invalid("INPUT_CHANGED")
    metrics = []

    def add(code, value, unit=None, used=None, reason=None):
        metric = {
            "code": code,
            "value": value,
            "unit": unit,
            "status": "AVAILABLE" if value is not None else "NOT_COMPUTABLE",
        }
        if used is not None:
            metric.update(nUsed=used, nExcluded=total - used)
        if value is None:
            metric["reasonCode"] = reason
        metrics.append(metric)

    add("raw_row_count", total, "row", total)
    for ch, acc in zip(("ch1", "ch2"), moments, strict=True):
        for stat, value in zip(
            ("min", "max", "mean", "std", "rms"), acc.values(), strict=True
        ):
            add(ch + "_" + stat, value, "raw", acc.n, "NO_VALID_VALUES")
    for col, freq in report["distributions"].items():
        add(col + "_counts", freq, "row", sum(freq.values()))
    span = report["clock"]["spanMs"]
    add(
        "observed_clock_span",
        span / 1000 if span is not None else None,
        "s",
        reason=report["clock"]["reason"],
    )
    add(kind.lower() + "_score", None, reason="SCORING_METHOD_UNDEFINED")
    add("label_durations", None, "s", reason="LABEL_MAPPING_AND_TIMEBASE_REQUIRED")
    return metrics, digest.hexdigest()


def envelope(path, channel, start, end, limit):
    """Inclusive row indices. Empty buckets remain visible as gaps."""
    length = end - start + 1
    edges = np.linspace(0, length, min(limit, length) + 1, dtype=np.int64)
    x = np.memmap(path, mode="r", dtype="<f8", offset=start * 16, shape=(length, 2))[
        :, 0 if channel == "ch1" else 1
    ]
    idx = edges[:-1]
    lows = np.fmin.reduceat(x, idx)
    highs = np.fmax.reduceat(x, idx)
    counts = np.add.reduceat(np.isfinite(x), idx, dtype=np.int64)
    sums = np.add.reduceat(np.where(np.isfinite(x), x, 0.0), idx)
    return [
        {
            "from": int(left) + start,
            "to": int(edges[i + 1]) + start - 1,
            "min": float(lows[i]) if counts[i] else None,
            "max": float(highs[i]) if counts[i] else None,
            "mean": float(sums[i] / counts[i]) if counts[i] else None,
            "n": int(counts[i]),
        }
        for i, left in enumerate(idx)
    ]
