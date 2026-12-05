import json
import re

MAX_DEPTH = 512
MAX_SAFE_INT = 2**53 - 1
SURROGATE = re.compile("[" + chr(0xD800) + "-" + chr(0xDFFF) + "]")


class StrictError(ValueError):
    pass


def check_depth(text):
    depth = 0
    in_string = escaped = False
    for ch in text:
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
        elif ch == '"':
            in_string = True
        elif ch in "[{":
            depth += 1
            if depth > MAX_DEPTH:
                raise StrictError("завелика глибина вкладеності")
        elif ch in "]}":
            depth -= 1


def reject_constant(name):
    raise StrictError(f"заборонене значення {name}")


def no_duplicates(pairs):
    keys = [k for k, _ in pairs]
    if len(keys) != len(set(keys)):
        raise StrictError("дублікати ключів")
    return dict(pairs)


def parse_int(text):
    number = int(text)
    if abs(number) > MAX_SAFE_INT:
        raise StrictError("ціле поза межами точності double")
    return number


def parse_float(text):
    number = float(text)
    if number in (float("inf"), float("-inf")):
        raise StrictError("переповнення числа")
    return number


def check_strings(value):
    if isinstance(value, str):
        if SURROGATE.search(value):
            raise StrictError("самотній surrogate")
    elif isinstance(value, list):
        for item in value:
            check_strings(item)
    elif isinstance(value, dict):
        for key, item in value.items():
            check_strings(key)
            check_strings(item)


def strict_loads(data):
    text = data.decode("utf-8")
    if text.startswith(chr(0xFEFF)):
        raise StrictError("BOM")
    check_depth(text)
    value = json.loads(
        text,
        parse_constant=reject_constant,
        object_pairs_hook=no_duplicates,
        parse_int=parse_int,
        parse_float=parse_float,
    )
    check_strings(value)
    return value