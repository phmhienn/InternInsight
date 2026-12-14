"""Read-only comparison for UTT Part 2. Prints counts and group results only."""
import argparse
import csv
import io
import math
import statistics as stats
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

from openpyxl import load_workbook


def read_table(path, tab):
    book = load_workbook(path, read_only=True, data_only=True)
    try:
        sheet = book.worksheets[0] if tab is None else book[tab]
        return list(sheet.values)
    finally:
        book.close()


def require(test, message):
    if not test:
        raise ValueError(message)


def number(x):
    return type(x) in (int, float) and math.isfinite(x)


def unique(rows, i, j):
    out = {(r[i], r[j]): r for r in rows}
    require(len(rows) == len(out), "Duplicate key. Inspect source version before pairing.")
    return out


def audio(rows, column, filtered):
    results = []
    for code in sorted({r[0] for r in rows}):
        on, off = ([r[column] for r in rows if r[0] == code and number(r[column])
                    and r[25] == condition and (not filtered or r[27] == "Yes")]
                   for condition in ("Audio", "No audio"))
        if on and off:
            results.append((len(on) + len(off), stats.mean(on) - stats.mean(off)))
    if results:
        return len(results), sum(x[0] for x in results), round(stats.mean(x[1] for x in results), 4)


def sart(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        data = list(csv.DictReader(stream))
    trials = [r for r in data if r["test"] == "1" and int(r["block"]) > 0
              and r["go_trial"] in ("1", "0", "1.0", "0.0") and not r["rating"]]
    blocks = {r["block"] for r in trials}
    hits = sum(float(r["status"]) == 1 and
               (r["key"] == "space" if float(r["go_trial"]) else not r["key"]) for r in trials)
    rt = [stats.mean(float(r["reaction_duration"]) for r in trials
                     if r["block"] == b and float(r["reaction_duration"] or 0) > 0) for b in blocks]
    ratings = [float(r["attention_rating"]) for r in data
               if int(r["block"]) > 0 and r["rating"] and r["attention_rating"]]
    # Reconstruct the old denominator and RT with rating rows for comparison only.
    legacy = [r for r in data if int(r["block"]) > 0]
    legacy_rt = [stats.mean(float(r["reaction_duration"]) for r in legacy
                            if r["block"] == b and float(r["reaction_duration"] or 0) > 0) for b in blocks]
    return (len(trials), hits, stats.mean(rt) * 1000, 100 * hits / len(trials), stats.mean(ratings),
            len(legacy), stats.mean(legacy_rt) * 1000)


def audit(args):
    with ZipFile(args.drive) as archive:
        files = [p for p in archive.namelist() if p.endswith(".xlsx")]
        master, = [p for p in files if "Summary of 10 Participants" in p]
        tables = {p: read_table(io.BytesIO(archive.read(p)), "01_Session_Data") for p in files}
    merged = tables.pop(master)
    individual = [r for t in tables.values() for r in t[1:] if r and r[0]]
    rows = [r for r in merged[1:] if r and r[0]]
    require(unique(individual, 0, 2).keys() == unique(rows, 0, 2).keys(), "Roster mismatch")
    print("Individual files, columns, person-days:", len(tables), Counter(len(t[0]) for t in tables.values()), len(rows))
    print("Date span:", min(r[2] for r in rows), max(r[2] for r in rows))
    keyset = unique(rows, 0, 44).keys()
    results = read_table(args.utt, "Results (EN)")
    def section(label):
        idx, = [j for j, r in enumerate(results) if len(r)>5 and r[0] == "Participant" and r[1] == "Night" and r[5] == label]
        data = results[idx+1:idx+1+len(keyset)]
        require(unique(data, 0, 1).keys() == keyset, "UTT audit key mismatch")
        return data
    focus, sleep = section("Focus Form row"), section("Sleep Form row")
    base = read_table(args.report, "Final")
    header, = [i for i, r in enumerate(base) if len(r)>30 and r[0] == "No." and r[1] == "Participant ID" and r[30] == "Source Night"]
    prior = unique(base[header+1:header+1+len(keyset)], 1, 30)
    require(prior.keys() == keyset, "Final key mismatch")
    print("Sleep >100 vs Final=100:", sum(number(r[9]) and r[9] > 100 and prior[r[:2]][7] == 100 for r in sleep))
    for name, data, columns in [("Focus", focus, [9, 10, 16, 17, 18]), ("Sleep", sleep, [9, 11, 12, 21])]:
        print(name, "pre, post, both, both+app, both+app+quality:", [
            sum(all(number(r[i]) for i in fields) and (not quality or r[27] == "Yes") for r in data)
            for fields, quality in [([7], False), ([5], False), ([7, 5], False), ([7, 5, 9], False), ([7, 5, 9], True)]])
        for c in columns:
            print(name, c, "audio (people, sessions, difference) all / filtered:", audio(data, c, False), audio(data, c, True))
    print("Shared pre references:", len({r[7] for r in focus if number(r[7])} & {r[7] for r in sleep if number(r[7])}))
    gaps = [abs(r[9] - r[10] * 10) for r in focus if number(r[9]) and number(r[10])]
    print("Focus pairs and matches at 10/20/30:", len(gaps), [sum(x <= k for x in gaps) for k in (10, 20, 30)])
    print("Sleep matches and Q11:", Counter(r[14] for r in sleep), Counter(r[22] for r in sleep))
    if args.forms:
        forms = {}
        for p in sorted(args.forms.glob("*.xlsx")):
            form = read_table(p, None)
            width = len(form[0])
            if width not in (8, 13, 18):
                continue
            require(width not in forms, "More than one local copy of a form")
            forms[width] = form
            data, link = {8: (focus, 5), 13: (focus + sleep, 7), 18: (sleep, 5)}[width]
            refs = {(r[0], int(r[link])) for r in data if number(r[link])}
            matches = sum(2 <= i <= len(form) and str(form[i-1][1]).strip().lower() == code for code, i in refs)
            print("Form columns, responses, matching IDs, links:", width, len(form)-1, matches, len(refs))
        if 13 in forms and 8 in forms:
            before, after = forms[13], forms[8]
            pairs = []
            for r in focus:
                if r[6] != "Post-Focus timestamp (within 4 h)":
                    continue
                if not (r[7] and r[5] and 2 <= r[7] <= len(before) and 2 <= r[5] <= len(after)):
                    continue
                first, last = before[int(r[7])-1], after[int(r[5])-1]
                if (str(first[1]).strip().lower() == str(last[1]).strip().lower() == r[0]
                        and first[0] < last[0] and last[2] == r[10] and number(first[5]) and number(last[2])):
                    pairs.append((r[0], first[5], last[2]))
            if pairs:
                people = {x[0] for x in pairs}
                delta = stats.mean(stats.mean(c-b for who, b, c in pairs if who == k) for k in people)
                print("Focus pairs, people, pre, post, mean within-person delta:", len(pairs), len(people),
                      stats.mean(b for _, b, _ in pairs), stats.mean(c for _, _, c in pairs), delta)
    if args.sart:
        index = unique(focus, 0, 2)
        pairs = []
        for p in args.sart.glob("sart2_*.csv"):
            _, code, date, _ = p.stem.split("_", 3)
            candidates = [r for (who, day), r in index.items() if who == code and str(day)[:10] == date]
            if len(candidates) == 1 and all(number(x) for x in candidates[0][16:19]):
                pairs.append((sart(p), candidates[0]))
        print("Candidate CSVs, trials:", len(pairs), Counter(m[0] for m, _ in pairs))
        if pairs:
            print("RT, accuracy, attention (raw / published):",
                  [(round(stats.mean(m[i] for m, _ in pairs), 4),
                    round(stats.mean(r[i+14] for _, r in pairs), 4)) for i in (2, 3, 4)])
            print("Including rating rows: counts, matching accuracy, matching RT (0.001 ms):",
                  Counter(m[5] for m, _ in pairs), sum(abs(r[17] - m[1]*100/m[5]) < 0.0002 for m, r in pairs),
                  sum(abs(r[16] - m[6]) < 0.001 for m, r in pairs))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("drive", "utt", "report", "forms", "sart"):
        parser.add_argument("--"+name, type=Path, required=name not in ("forms", "sart"))
    audit(parser.parse_args())
