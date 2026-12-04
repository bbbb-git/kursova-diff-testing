import json
import math
import subprocess
from pathlib import Path

import orjson
import rapidjson
import simplejson
import ujson

PYTHON_PARSERS = {
    "json": json.loads,
    "simplejson": simplejson.loads,
    "orjson": orjson.loads,
    "ujson": ujson.loads,
    "rapidjson": rapidjson.loads,
}
ALL_PARSERS = list(PYTHON_PARSERS) + ["node"]
NODE_RUNNER = Path(__file__).with_name("node_runner.js")
MAX_DEPTH = 500


def decode_node(value):
    if isinstance(value, dict):
        if set(value) == {"$n"}:
            return float(value["$n"])
        return {k: decode_node(v) for k, v in value.items()}
    if isinstance(value, list):
        return [decode_node(v) for v in value]
    return value


def normalize(value, depth=0):
    if depth > MAX_DEPTH:
        return ("deep",)
    if isinstance(value, dict):
        return {k: normalize(value[k], depth + 1) for k in sorted(value)}
    if isinstance(value, list):
        return [normalize(v, depth + 1) for v in value]
    if isinstance(value, bool) or value is None or isinstance(value, str):
        return value
    if isinstance(value, int):
        return ("num", str(value))
    if isinstance(value, float):
        if math.isnan(value):
            return ("num", "NaN")
        if math.isinf(value):
            return ("num", "Infinity" if value > 0 else "-Infinity")
        if value.is_integer():
            return ("num", str(int(value)))
        return ("num", repr(value))
    return ("unknown", repr(value))


def run_python(name, data):
    try:
        value = PYTHON_PARSERS[name](data)
    except Exception as e:
        return {"status": "REJECT", "error": type(e).__name__}
    return {"status": "ACCEPT", "value": repr(normalize(value))}


def run_node(paths):
    proc = subprocess.run(
        ["node", str(NODE_RUNNER)],
        input="\n".join(str(p) for p in paths),
        capture_output=True,
        text=True,
    )
    results = []
    for line in proc.stdout.split("\n"):
        if not line:
            continue
        r = json.loads(line)
        if r["status"] == "ACCEPT":
            r["value"] = repr(normalize(decode_node(r["value"])))
        results.append(r)
    return results