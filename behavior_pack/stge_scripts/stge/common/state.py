# coding=utf-8
"""Native NBT snapshots; no JSON state and no Python long in saved integers."""
import math

INT_MAX = 0x7fffffff
# Version-compatible builtins without importing the platform-restricted sys.
try:
    STRING_TYPES = (basestring,)
    INTEGER_TYPES = (int, long)
except NameError:
    STRING_TYPES = (str,)
    INTEGER_TYPES = (int,)


def safe_int(value, minimum=0, maximum=INT_MAX):
    if isinstance(value, bool) or not isinstance(value, INTEGER_TYPES):
        raise ValueError("Expected an integer")
    if value < minimum or value > maximum:
        raise ValueError("Integer outside native NBT range")
    return int(value)


def split_rf(value):
    if isinstance(value, bool) or not isinstance(value, INTEGER_TYPES) or value < 0:
        raise ValueError("Invalid cumulative RF")
    return {"high": safe_int(value >> 31), "low": int(value & INT_MAX)}


def join_rf(record):
    if not isinstance(record, dict):
        raise ValueError("Invalid split RF record")
    return (safe_int(record["high"]) << 31) + safe_int(record["low"])


def _kind(value):
    if value is None:
        return type(None)
    if isinstance(value, bool):
        return bool
    if isinstance(value, INTEGER_TYPES):
        return int
    if isinstance(value, STRING_TYPES):
        return str
    if isinstance(value, (tuple, list)):
        return list
    return type(value)


def snapshot(value):
    if value is None or isinstance(value, (bool,) + STRING_TYPES):
        return value
    if isinstance(value, INTEGER_TYPES):
        return safe_int(value, -INT_MAX - 1)
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            raise ValueError("Non-finite native NBT float")
        return value
    if isinstance(value, dict):
        result = {}
        for key, child in value.items():
            if not isinstance(key, STRING_TYPES):
                raise ValueError("Native NBT dictionary keys must be strings")
            result[key] = snapshot(child)
        return result
    if isinstance(value, (list, tuple)):
        if value and any(_kind(child) != _kind(value[0]) for child in value):
            raise ValueError("Native NBT lists must be homogeneous")
        return [snapshot(child) for child in value]
    raise ValueError("Unsupported native NBT value: " + type(value).__name__)
