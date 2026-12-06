import csv
import re
from collections import Counter
from pathlib import Path

from parsers import ALL_PARSERS

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
OUT_DIR = RESULTS / "analysis"
CASES_FILE = ROOT / "inputs" / "test_cases.csv"
REQ_FILE = ROOT / "inputs" / "requirements.csv"
SETS = ["manual", "jsontestsuite", "mutated"]
JTS_EXPECTED = {"y": "ACCEPT", "n": "REJECT", "i": "IMPL"}

CAUSES = {
    "K1": ("ujson вигадує значення з «-» без цифр", "дефект реалізації"),
    "K2": ("NaN / Infinity як розширення", "задокументоване розширення"),
    "K3": ("автовизначення кодування (BOM, UTF-16, surrogate у UTF-8)", "сіра зона стандарту"),
    "K4": ("заміна битих байтів UTF-8 у Node.js", "особливість платформи"),
    "K5": ("самотній surrogate у \\u-екрануванні", "сіра зона стандарту"),
    "K6": ("ліміт глибини вкладеності", "сіра зона стандарту"),
    "K7": ("переповнення числа", "сіра зона стандарту"),
    "K8": ("втрата точності великих цілих", "обмеження типу даних"),
    "K9": ("ujson приймає некоректний синтаксис", "незадокументоване розширення"),
}
NAN_PARSERS = {"json", "ujson", "rapidjson"}
LONE_MINUS = re.compile(rb"(^|[\[\s,:])-(\s*[\]},]|$)")


def load_results(name):
    with (RESULTS / f"{name}.csv").open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def load_cases():
    with CASES_FILE.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f, delimiter=";", quoting=csv.QUOTE_NONE)
        return {row["id"]: row for row in reader}


def load_requirements():
    with REQ_FILE.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter=";", quoting=csv.QUOTE_NONE))

    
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


def is_utf8(data):
    try:
        data.decode("utf-8")
        return True
    except UnicodeDecodeError:
        return False


def overflows(data):
    for token in re.findall(rb"-?\d+(?:\.\d+)?[eE][+-]?\d+", data):
        if abs(float(token)) == float("inf"):
            return True
    return False


def classify(row, data):
    accepted = {p for p in ALL_PARSERS if row[p] == "ACCEPT"}
    if data.startswith(b"[" * 1000):
        return "K6"
    if row["level1"] == "no" and row["level2"] == "YES":
        return "K8"
    if accepted == {"ujson"}:
        return "K1" if LONE_MINUS.search(data) else "K9"
    if accepted <= NAN_PARSERS and re.search(rb"nan|inf", data, re.IGNORECASE):
        return "K2"
    if data.startswith((b"\xef\xbb\xbf", b"\xff\xfe", b"\xfe\xff")) or b"\x00" in data \
            or re.search(rb"\xed[\xa0-\xbf]", data):
        return "K3"
    if accepted == {"node"} and not is_utf8(data):
        return "K4"
    if re.search(rb"\\u[dD][89a-fA-F][0-9a-fA-F]{2}", data):
        return "K5"
    if overflows(data):
        return "K7"
    return "??"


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

    triage = []
    for s in SETS:
        for r in data[s]:
            if has_diff(r):
                cause = classify(r, (ROOT / "inputs" / s / r["file"]).read_bytes())
                accepted = " ".join(p for p in ALL_PARSERS if r[p] == "ACCEPT") or "-"
                triage.append([s, r["file"], r["level1"], r["level2"], accepted, cause,
                               CAUSES.get(cause, ("НЕ КЛАСИФІКОВАНО", "?"))[1]])
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with (OUT_DIR / "6_triage.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["set", "file", "level1", "level2", "accepted_by", "cause", "category"])
        writer.writerows(triage)
    print(f"\n=== 6_triage === {len(triage)} входів з розбіжностями -> {OUT_DIR / '6_triage.csv'}")

    by_cause = Counter((t[0], t[5]) for t in triage)
    rows = [[k, CAUSES[k][0], CAUSES[k][1], *(by_cause[(s, k)] for s in SETS),
             sum(by_cause[(s, k)] for s in SETS)] for k in CAUSES]
    unclassified = sum(t[5] == "??" for t in triage)
    rows.append(["??", "НЕ КЛАСИФІКОВАНО", "-", *(by_cause[(s, "??")] for s in SETS), unclassified])
    save("7_causes", ["cause", "description", "category", *SETS, "total"], rows)

    by_category = Counter(t[6] for t in triage)
    save("8_categories", ["category", "inputs", "percent"],
         [[c, n, f"{n / len(triage):.1%}"] for c, n in by_category.most_common()])

    manual_causes = {t[1].removesuffix(".json"): t[5] for t in triage if t[0] == "manual"}
    rows = []
    for req in load_requirements():
        ids = [cid for cid, c in cases.items() if c["req"] == req["id"]]
        found = sorted({manual_causes[cid] for cid in ids if cid in manual_causes})
        with_diff = sum(cid in manual_causes for cid in ids)
        rows.append([req["id"], req["section"], req["type"], req["issue"],
                     len(ids), with_diff, " ".join(found) or "-"])
    save("9_traceability",
         ["req", "section", "type", "issue", "test_cases", "with_diff", "causes"], rows)
    covered = sum(r[4] > 0 for r in rows)
    print(f"Вимог, покритих тест-кейсами: {covered} з {len(rows)}")

    print(f"\nТаблиці збережено в {OUT_DIR}")


if __name__ == "__main__":
    main()