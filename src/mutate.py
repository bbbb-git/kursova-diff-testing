import csv
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED_DIR = ROOT / "inputs" / "jsontestsuite"
OUT_DIR = ROOT / "inputs" / "mutated"
COUNT = 3000
MAX_MUTATIONS = 3
RANDOM_SEED = 2026


def delete_random_byte(data, rng):
    if not data:
        return data
    pos = rng.randrange(len(data))
    return data[:pos] + data[pos + 1:]


def insert_random_byte(data, rng):
    pos = rng.randrange(len(data) + 1)
    return data[:pos] + bytes([rng.randrange(32, 127)]) + data[pos:]


def flip_random_bit(data, rng):
    if not data:
        return data
    pos = rng.randrange(len(data))
    flipped = data[pos] ^ (1 << rng.randrange(7))
    return data[:pos] + bytes([flipped]) + data[pos + 1:]


MUTATORS = [delete_random_byte, insert_random_byte, flip_random_bit]


def main():
    rng = random.Random(RANDOM_SEED)
    seeds = sorted(SEED_DIR.glob("y_*.json"))
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for old in OUT_DIR.glob("*"):
        old.unlink()

    seen = {s.read_bytes() for s in seeds}
    log = []
    while len(log) < COUNT:
        seed = rng.choice(seeds)
        data = seed.read_bytes()
        ops = []
        for _ in range(rng.randint(1, MAX_MUTATIONS)):
            mutator = rng.choice(MUTATORS)
            data = mutator(data, rng)
            ops.append(mutator.__name__)
        if data in seen:
            continue
        seen.add(data)
        name = f"MUT-{len(log) + 1:05d}.json"
        (OUT_DIR / name).write_bytes(data)
        log.append({"id": name, "seed": seed.name, "mutations": "+".join(ops)})

    with (OUT_DIR / "log.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "seed", "mutations"], delimiter=";")
        writer.writeheader()
        writer.writerows(log)

    print(f"Взято валідних файлів-зразків: {len(seeds)}")
    print(f"Згенеровано унікальних мутантів: {len(log)}")


if __name__ == "__main__":
    main()