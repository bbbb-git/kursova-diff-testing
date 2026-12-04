import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CASES_FILE = ROOT / "inputs" / "test_cases.csv"
OUT_DIR = ROOT / "inputs" / "manual"


def decode_input(text):
    if text.startswith("@hex:"):
        return bytes.fromhex(text[len("@hex:"):])
    if text.startswith("@depth:"):
        n = int(text[len("@depth:"):])
        return b"[" * n + b"]" * n
    return text.encode("utf-8")


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for old in OUT_DIR.glob("*.json"):
        old.unlink()

    with CASES_FILE.open(encoding="utf-8", newline="") as f:
        cases = list(csv.DictReader(f, delimiter=";", quoting=csv.QUOTE_NONE))

    for case in cases:
        path = OUT_DIR / f"{case['id']}.json"
        path.write_bytes(decode_input(case["input"]))

    print(f"Створено файлів: {len(cases)}")
    for group, count in Counter(c["group"] for c in cases).items():
        print(f"  {group:10} {count}")


if __name__ == "__main__":
    main()