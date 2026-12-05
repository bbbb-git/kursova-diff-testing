import csv
from collections import Counter
from pathlib import Path

from parsers import ALL_PARSERS

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
OUT_DIR = RESULTS / "analysis"
CASES_FILE = ROOT / "inputs" / "test_cases.csv"
SETS = ["manual", "jsontestsuite", "mutated"]
JTS_EXPECTED = {"y": "ACCEPT", "n": "REJECT", "i": "IMPL"}


def load_results(name):
    with (RESULTS / f"{name}.csv").open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def load_cases():
    with CASES_FILE.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f, delimiter=";", quoting=csv.QUOTE_NONE)
        return {row["id"]: row for row in reader}


def has_diff(row):
    return row["level1"] == "YES" or row["level2"] == "YES"


def pattern(row):
    return tuple(row[p] for p in ALL_PARSERS)


def minority(row):
    counts = Counter(pattern(row))
    if len(counts) < 2:
        return []
    (status_a, count_a), (status_b, count_b) = counts.most_common()
    if count_a == count_b:
        return []
    return [p for p in ALL_PARSERS if row[p] == status_b]


def expected(set_name, row, cases):
    if set_name == "manual":
        return cases[row["file"].removesuffix(".json")]["expected"]
    if set_name == "jsontestsuite":
        return JTS_EXPECTED.get(row["file"][0])
    return None


def save(name, header, rows):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with (OUT_DIR / f"{name}.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)
    print(f"\n=== {name} ===")
    widths = [max(len(str(x)) for x in col) for col in zip(header, *rows)]
    for line in [header, *rows]:
        print("  ".join(str(x).ljust(w) for x, w in zip(line, widths)))


def main():
    cases = load_cases()
    data = {s: load_results(s) for s in SETS}

    patterns = {s: {pattern(r) for r in data[s] if r["level1"] == "YES"} for s in SETS}
    rows = []
    for s in SETS:
        total = len(data[s])
        diff = sum(has_diff(r) for r in data[s])
        others = set().union(*(patterns[o] for o in SETS if o != s))
        rows.append([
            s, total,
            sum(r["level1"] == "YES" for r in data[s]),
            sum(r["level2"] == "YES" for r in data[s]),
            diff, f"{diff / total:.1%}",
            len(patterns[s]), len(patterns[s] - others),
        ])
    save("1_sources",
         ["set", "inputs", "level1", "level2", "with_diff", "percent", "patterns", "unique_patterns"],
         rows)

    groups = Counter(), Counter()
    for r in data["manual"]:
        g = cases[r["file"].removesuffix(".json")]["group"]
        groups[0][g] += 1
        groups[1][g] += has_diff(r)
    save("2_manual_groups", ["group", "cases", "with_diff", "percent"],
         [[g, n, groups[1][g], f"{groups[1][g] / n:.1%}"] for g, n in groups[0].items()])

    rows = []
    for s in ["manual", "jsontestsuite"]:
        total, diff = Counter(), Counter()
        for r in data[s]:
            e = expected(s, r, cases)
            total[e] += 1
            diff[e] += has_diff(r)
        for e in ["ACCEPT", "REJECT", "IMPL"]:
            rows.append([s, e, total[e], diff[e], f"{diff[e] / total[e]:.1%}"])
    save("3_by_expected", ["set", "expected", "inputs", "with_diff", "percent"], rows)

    counts = {s: Counter(p for r in data[s] for p in minority(r)) for s in SETS}
    save("4_minority", ["parser", *SETS, "total"],
         [[p, *(counts[s][p] for s in SETS), sum(counts[s][p] for s in SETS)] for p in ALL_PARSERS])

    rows = []
    for p in ALL_PARSERS:
        line = [p]
        for s in ["manual", "jsontestsuite"]:
            line.append(sum(expected(s, r, cases) == "REJECT" and r[p] == "ACCEPT" for r in data[s]))
            line.append(sum(expected(s, r, cases) == "ACCEPT" and r[p] == "REJECT" for r in data[s]))
        rows.append(line)
    save("5_conformance",
         ["parser", "manual_accepts_invalid", "manual_rejects_valid",
          "jts_accepts_invalid", "jts_rejects_valid"],
         rows)

    print(f"\nТаблиці збережено в {OUT_DIR}")


if __name__ == "__main__":
    main()