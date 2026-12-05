import csv
from collections import Counter
from pathlib import Path

from strict import strict_loads

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
OUT_FILE = RESULTS / "analysis" / "10_strict.csv"
SETS = ["manual", "jsontestsuite", "mutated"]


def main():
    rows = []
    reasons = Counter()
    for s in SETS:
        with (RESULTS / f"{s}.csv").open(encoding="utf-8", newline="") as f:
            results = list(csv.DictReader(f))
        stats = Counter()
        for r in results:
            data = (ROOT / "inputs" / s / r["file"]).read_bytes()
            diff = r["level1"] == "YES" or r["level2"] == "YES"
            all_accept = all(r[p] == "ACCEPT" for p in
                             ["json", "simplejson", "orjson", "ujson", "rapidjson", "node"])
            try:
                strict_loads(data)
                stats["passed"] += 1
                stats["passed_with_diff"] += diff
            except Exception as e:
                stats["blocked"] += 1
                stats["blocked_with_diff"] += diff
                stats["blocked_all_accept"] += all_accept and not diff
                if diff:
                    reasons[str(e) if type(e).__name__ == "StrictError" else type(e).__name__] += 1
        rows.append([s, len(results), stats["passed"], stats["passed_with_diff"],
                     stats["blocked"], stats["blocked_with_diff"], stats["blocked_all_accept"]])

    header = ["set", "inputs", "passed", "passed_with_diff",
              "blocked", "blocked_with_diff", "blocked_all_accept"]
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with OUT_FILE.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)

    widths = [max(len(str(x)) for x in col) for col in zip(header, *rows)]
    for line in [header, *rows]:
        print("  ".join(str(x).ljust(w) for x, w in zip(line, widths)))
    print("\nЧому фільтр заблокував входи з розбіжностями:")
    for reason, n in reasons.most_common():
        print(f"  {n:4}  {reason}")
    print(f"\nРезультати: {OUT_FILE}")


if __name__ == "__main__":
    main()