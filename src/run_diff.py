import csv
import sys
from pathlib import Path

from parsers import ALL_PARSERS, PYTHON_PARSERS, run_node, run_python


def compare(results):
    statuses = {r["status"] for r in results.values()}
    values = {r["value"] for r in results.values() if r["status"] == "ACCEPT"}
    return len(statuses) > 1, len(values) > 1


def main(input_dir, output_csv):
    files = sorted(Path(input_dir).glob("*.json"))
    node_results = run_node(files)
    if len(node_results) != len(files):
        sys.exit(f"Помилка: Node.js повернув {len(node_results)} результатів замість {len(files)}")

    rows = []
    for path, node_res in zip(files, node_results):
        data = path.read_bytes()
        results = {name: run_python(name, data) for name in PYTHON_PARSERS}
        results["node"] = node_res
        level1, level2 = compare(results)

        row = {"file": path.name}
        for name in ALL_PARSERS:
            row[name] = results[name]["status"]
        row["level1"] = "YES" if level1 else "no"
        row["level2"] = "YES" if level2 else "no"
        for name in ALL_PARSERS:
            r = results[name]
            row[f"{name}_detail"] = r.get("value", r.get("error", ""))[:80]
        rows.append(row)

    Path(output_csv).parent.mkdir(parents=True, exist_ok=True)
    with open(output_csv, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    total = len(rows)
    l1 = sum(r["level1"] == "YES" for r in rows)
    l2 = sum(r["level2"] == "YES" for r in rows)
    any_diff = sum(r["level1"] == "YES" or r["level2"] == "YES" for r in rows)
    print(f"Набір: {input_dir}")
    print(f"Перевірено входів:                      {total}")
    print(f"Розбіжність рівня 1 (прийняв/відхилив): {l1}")
    print(f"Розбіжність рівня 2 (різне значення):   {l2}")
    print(f"Входів хоча б з однією розбіжністю:     {any_diff} ({any_diff / total:.1%})")
    print(f"Результати: {output_csv}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Використання: python src/run_diff.py <папка_входів> <файл_результатів.csv>")
    main(sys.argv[1], sys.argv[2])