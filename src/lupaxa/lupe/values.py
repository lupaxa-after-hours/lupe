"""Runtime value helpers for the Lupe interpreter.

Lupe values are ordinary Python objects. Booleans are checked before integers
because ``bool`` is a subclass of ``int`` in Python.
"""

from __future__ import annotations

import math
from typing import TypeGuard

from lupaxa.lupe.files import LupeFile


def is_int(value: object) -> TypeGuard[int]:
    """Return True for a Lupe integer. Booleans are not integers."""
    return isinstance(value, int) and not isinstance(value, bool)


def is_float(value: object) -> TypeGuard[float]:
    """Return True for a Lupe float."""
    return isinstance(value, float)


def is_number(value: object) -> TypeGuard[int | float]:
    """Return True for a Lupe integer or float."""
    return is_int(value) or is_float(value)


def type_name(value: object) -> str:
    """Return the Lupe type name of a value."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "float"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "list"
    if isinstance(value, dict):
        return "dictionary"
    if isinstance(value, LupeFile):
        return "file"
    return "value"


def format_float(value: float) -> str:
    """Format a float without binary noise, keeping a decimal point when it is whole."""
    if math.isnan(value):
        return "nan"
    if math.isinf(value):
        return "inf" if value > 0 else "-inf"
    text = format(value, ".15g")
    if "e" not in text and "E" not in text and "." not in text:
        text += ".0"
    return text


def format_value(value: object) -> str:
    """Format a value the way ``print`` and ``str()`` show it.

    Strings are written without quotes. Strings nested inside a list or
    dictionary are quoted so the structure stays readable.
    """
    return _format(value, quote_strings=False)


def _format(value: object, *, quote_strings: bool) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return format_float(value)
    if isinstance(value, str):
        if quote_strings:
            return '"' + _escape(value) + '"'
        return value
    if isinstance(value, list):
        inner = ", ".join(_format(item, quote_strings=True) for item in value)
        return f"[{inner}]"
    if isinstance(value, dict):
        parts = [f"{_format(key, quote_strings=True)}: {_format(item, quote_strings=True)}" for key, item in value.items()]
        return "{" + ", ".join(parts) + "}"
    if isinstance(value, LupeFile):
        return "file"
    return str(value)


def _escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t").replace("\r", "\\r")


def values_equal(left: object, right: object) -> bool:
    """Compare two Lupe values.

    Numbers compare numerically, so ``1`` equals ``1.0``. Booleans are not
    numbers. Lists and dictionaries compare by value, not by identity.
    """
    if is_number(left) and is_number(right):
        return left == right
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(values_equal(left[index], right[index]) for index in range(len(left)))
    if isinstance(left, dict) and isinstance(right, dict):
        if len(left) != len(right):
            return False
        return all(key in right and values_equal(item, right[key]) for key, item in left.items())
    if type(left) is not type(right):
        return False
    return left == right
