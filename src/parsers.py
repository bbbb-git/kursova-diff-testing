import json
import math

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


def decode_node(value):
    if isinstance(value, dict):
        if set(value) == {"$n"}:
            return float(value["$n"])
        return {k: decode_node(v) for k, v in value.items()}
    if isinstance(value, list):
        return [decode_node(v) for v in value]
    return value


def normalize(value):
    if isinstance(value, dict):
        return {k: normalize(value[k]) for k in sorted(value)}
    if isinstance(value, list):
        return [normalize(v) for v in value]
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