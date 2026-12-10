"""Built-in functions for the Lupe interpreter.

Built-in names are not keywords. They are protected from redeclaration.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import NoReturn, TextIO

from lupaxa.lupe.errors import LupeError, TraceFrame
from lupaxa.lupe.files import LupeFile
from lupaxa.lupe.values import format_value, is_int, is_number, type_name, values_equal

BUILTIN_NAMES: frozenset[str] = frozenset(
    {
        "int",
        "float",
        "str",
        "bool",
        "type",
        "abs",
        "min",
        "max",
        "round",
        "floor",
        "ceil",
        "sqrt",
        "upper",
        "lower",
        "trim",
        "split",
        "join",
        "replace",
        "len",
        "append",
        "pop",
        "keys",
        "values",
        "contains",
        "remove",
        "input",
        "exit",
        "args",
        "open",
        "read",
        "read_line",
        "write",
        "close",
    }
)


@dataclass
class CallSite:
    """Where a built-in was called, used when it fails."""

    filename: str
    line: int
    column: int
    source_line: str | None
    trace: list[TraceFrame]


@dataclass
class BuiltinContext:
    """Streams, arguments, and open files a built-in may use."""

    site: CallSite
    stdin: TextIO
    stdout: TextIO
    args: list[str]
    files: list[LupeFile]


def invoke(name: str, args: list[object], context: BuiltinContext) -> object:
    """Call a built-in by name after checking its arity."""
    handler = _HANDLERS[name]
    expected = _ARITY[name]
    if len(args) != expected:
        noun = "argument" if expected == 1 else "arguments"
        _fail(context, "ArgumentError", f"{name}() expects {expected} {noun}, got {len(args)}")
    return handler(args, context)


def _fail(context: BuiltinContext, category: str, message: str) -> NoReturn:
    site = context.site
    raise LupeError(
        category,
        message,
        filename=site.filename,
        line=site.line,
        column=site.column,
        source_line=site.source_line,
        trace=list(site.trace),
    )


def _expect_type(context: BuiltinContext, value: object, label: str, predicate: Callable[[object], bool], expected: str) -> None:
    if not predicate(value):
        _fail(context, "TypeError", f"{label} must be {expected}, got {type_name(value)}")


def _builtin_int(args: list[object], context: BuiltinContext) -> object:
    value = args[0]
    if isinstance(value, bool):
        return 1 if value else 0
    if is_int(value):
        return value
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            _fail(context, "ValueError", "Cannot convert this float to an integer")
        return int(value)
    if isinstance(value, str):
        text = value.strip()
        digits = text[1:] if text.startswith(("+", "-")) else text
        if digits.isdigit() and text not in {"+", "-", ""}:
            return int(text)
        _fail(context, "ValueError", f"Cannot convert {value!r} to an integer")
    _fail(context, "TypeError", f"Cannot convert {type_name(value)} to an integer")
    return None


def _builtin_float(args: list[object], context: BuiltinContext) -> object:
    value = args[0]
    if isinstance(value, bool):
        return 1.0 if value else 0.0
    if isinstance(value, int):
        return float(value)
    if isinstance(value, float):
        return value
    if isinstance(value, str):
        text = value.strip()
        try:
            number = float(text)
        except ValueError:
            _fail(context, "ValueError", f"Cannot convert {value!r} to a float")
        if not _is_float_text(text):
            _fail(context, "ValueError", f"Cannot convert {value!r} to a float")
        return number
    _fail(context, "TypeError", f"Cannot convert {type_name(value)} to a float")
    return None


def _is_float_text(text: str) -> bool:
    body = text[1:] if text.startswith(("+", "-")) else text
    if not body or body in {".", "+", "-"}:
        return False
    if body.count(".") > 1:
        return False
    left, dot, right = body.partition(".")
    return left.isdigit() and (not dot or right.isdigit())


def _builtin_str(args: list[object], context: BuiltinContext) -> object:
    del context
    return format_value(args[0])


def _builtin_bool(args: list[object], context: BuiltinContext) -> object:
    del context
    value = args[0]
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    if is_number(value):
        return value != 0
    if isinstance(value, str):
        return value != ""
    if isinstance(value, (list, dict)):
        return len(value) != 0
    return False


def _builtin_type(args: list[object], context: BuiltinContext) -> object:
    del context
    return type_name(args[0])


def _builtin_abs(args: list[object], context: BuiltinContext) -> object:
    value = args[0]
    _expect_type(context, value, "abs()", is_number, "a number")
    if isinstance(value, float):
        return abs(value)
    if isinstance(value, int):
        return abs(value)
    return None


def _builtin_min(args: list[object], context: BuiltinContext) -> object:
    return _min_max(args, context, pick_min=True)


def _builtin_max(args: list[object], context: BuiltinContext) -> object:
    return _min_max(args, context, pick_min=False)


def _min_max(args: list[object], context: BuiltinContext, *, pick_min: bool) -> object:
    left, right = args
    name = "min" if pick_min else "max"
    numeric = is_number(left) and is_number(right)
    textual = isinstance(left, str) and isinstance(right, str)
    if not numeric and not textual:
        _fail(context, "TypeError", f"{name}() expects two numbers or two strings")
    if pick_min:
        return left if left <= right else right  # type: ignore[operator]
    return left if left >= right else right  # type: ignore[operator]


def _builtin_round(args: list[object], context: BuiltinContext) -> object:
    value = args[0]
    _expect_type(context, value, "round()", is_number, "a number")
    if is_int(value):
        return value
    if not isinstance(value, float):
        return None
    if math.isnan(value) or math.isinf(value):
        _fail(context, "ValueError", "Cannot round this float")
    if value >= 0:
        return int(math.floor(value + 0.5))
    return int(math.ceil(value - 0.5))


def _builtin_floor(args: list[object], context: BuiltinContext) -> object:
    return _round_direction(args, context, "floor", math.floor)


def _builtin_ceil(args: list[object], context: BuiltinContext) -> object:
    return _round_direction(args, context, "ceil", math.ceil)


def _round_direction(args: list[object], context: BuiltinContext, name: str, function: Callable[[float], int]) -> object:
    value = args[0]
    _expect_type(context, value, f"{name}()", is_number, "a number")
    if is_int(value):
        return value
    if not isinstance(value, float) or math.isnan(value) or math.isinf(value):
        _fail(context, "ValueError", f"Cannot apply {name}() to this float")
    return int(function(value))


def _builtin_sqrt(args: list[object], context: BuiltinContext) -> object:
    value = args[0]
    _expect_type(context, value, "sqrt()", is_number, "a number")
    if isinstance(value, (int, float)) and value < 0:
        _fail(context, "ValueError", "Cannot take the square root of a negative number")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return math.sqrt(value)


def _string_one(args: list[object], context: BuiltinContext, name: str, function: Callable[[str], str]) -> object:
    value = args[0]
    _expect_type(context, value, f"{name}()", lambda item: isinstance(item, str), "a string")
    if not isinstance(value, str):
        return None
    return function(value)


def _builtin_upper(args: list[object], context: BuiltinContext) -> object:
    return _string_one(args, context, "upper", str.upper)


def _builtin_lower(args: list[object], context: BuiltinContext) -> object:
    return _string_one(args, context, "lower", str.lower)


def _builtin_trim(args: list[object], context: BuiltinContext) -> object:
    return _string_one(args, context, "trim", str.strip)


def _builtin_split(args: list[object], context: BuiltinContext) -> object:
    value, separator = args
    _expect_type(context, value, "split() value", lambda item: isinstance(item, str), "a string")
    _expect_type(context, separator, "split() separator", lambda item: isinstance(item, str), "a string")
    if not isinstance(value, str) or not isinstance(separator, str):
        return None
    if separator == "":
        _fail(context, "ValueError", "split() separator cannot be empty")
    return value.split(separator)


def _builtin_join(args: list[object], context: BuiltinContext) -> object:
    values, separator = args
    _expect_type(context, values, "join() values", lambda item: isinstance(item, list), "a list")
    _expect_type(context, separator, "join() separator", lambda item: isinstance(item, str), "a string")
    if not isinstance(values, list) or not isinstance(separator, str):
        return None
    parts: list[str] = []
    for item in values:
        if not isinstance(item, str):
            _fail(context, "TypeError", f"join() list elements must be strings, got {type_name(item)}")
        parts.append(item)
    return separator.join(parts)


def _builtin_replace(args: list[object], context: BuiltinContext) -> object:
    value, old, new = args
    _expect_type(context, value, "replace() value", lambda item: isinstance(item, str), "a string")
    _expect_type(context, old, "replace() old text", lambda item: isinstance(item, str), "a string")
    _expect_type(context, new, "replace() new text", lambda item: isinstance(item, str), "a string")
    if not isinstance(value, str) or not isinstance(old, str) or not isinstance(new, str):
        return None
    return value.replace(old, new)


def _builtin_len(args: list[object], context: BuiltinContext) -> object:
    value = args[0]
    if isinstance(value, (str, list, dict)):
        return len(value)
    _fail(context, "TypeError", f"len() expects a string, list, or dictionary, got {type_name(value)}")
    return None


def _builtin_append(args: list[object], context: BuiltinContext) -> object:
    collection, value = args
    _expect_type(context, collection, "append() list", lambda item: isinstance(item, list), "a list")
    if isinstance(collection, list):
        collection.append(value)
    return None


def _builtin_pop(args: list[object], context: BuiltinContext) -> object:
    collection = args[0]
    _expect_type(context, collection, "pop() list", lambda item: isinstance(item, list), "a list")
    if not isinstance(collection, list):
        return None
    if not collection:
        _fail(context, "IndexError", "Cannot pop from an empty list")
    return collection.pop()


def _builtin_keys(args: list[object], context: BuiltinContext) -> object:
    collection = args[0]
    _expect_type(context, collection, "keys()", lambda item: isinstance(item, dict), "a dictionary")
    if not isinstance(collection, dict):
        return None
    return list(collection.keys())


def _builtin_values(args: list[object], context: BuiltinContext) -> object:
    collection = args[0]
    _expect_type(context, collection, "values()", lambda item: isinstance(item, dict), "a dictionary")
    if not isinstance(collection, dict):
        return None
    return list(collection.values())


def _builtin_contains(args: list[object], context: BuiltinContext) -> object:
    collection, value = args
    if isinstance(collection, list):
        return any(values_equal(item, value) for item in collection)
    if isinstance(collection, dict):
        return isinstance(value, str) and value in collection
    if isinstance(collection, str):
        _expect_type(context, value, "contains() value", lambda item: isinstance(item, str), "a string")
        return isinstance(value, str) and value in collection
    _fail(context, "TypeError", f"contains() expects a list, dictionary, or string, got {type_name(collection)}")
    return None


def _builtin_remove(args: list[object], context: BuiltinContext) -> object:
    collection, key = args
    if isinstance(collection, list):
        if not is_int(key):
            _fail(context, "TypeError", f"List index must be an integer, got {type_name(key)}")
        if isinstance(key, int) and (key < 0 or key >= len(collection)):
            _fail(context, "IndexError", f"List index {key} is out of range")
        if isinstance(key, int):
            del collection[key]
        return None
    if isinstance(collection, dict):
        if not isinstance(key, str):
            _fail(context, "TypeError", f"Dictionary key must be a string, got {type_name(key)}")
        if key not in collection:
            _fail(context, "KeyError", f"Unknown key {key!r}")
        del collection[key]
        return None
    _fail(context, "TypeError", f"remove() expects a list or dictionary, got {type_name(collection)}")
    return None


def _builtin_input(args: list[object], context: BuiltinContext) -> object:
    prompt = args[0]
    _expect_type(context, prompt, "input() prompt", lambda item: isinstance(item, str), "a string")
    if not isinstance(prompt, str):
        return None
    context.stdout.write(prompt)
    context.stdout.flush()
    line = context.stdin.readline()
    if line == "":
        _fail(context, "RuntimeError", "End of input")
    if line.endswith("\n"):
        line = line[:-1]
    if line.endswith("\r"):
        line = line[:-1]
    return line


def _builtin_exit(args: list[object], context: BuiltinContext) -> object:
    code = args[0]
    if not is_int(code):
        _fail(context, "TypeError", f"exit() code must be an integer, got {type_name(code)}")
    if isinstance(code, int):
        raise SystemExit(code)
    return None


def _builtin_args(args: list[object], context: BuiltinContext) -> object:
    del args
    return list(context.args)


def _builtin_open(args: list[object], context: BuiltinContext) -> object:
    path = args[0]
    mode = args[1]
    _expect_type(context, path, "open() path", lambda item: isinstance(item, str), "a string")
    _expect_type(context, mode, "open() mode", lambda item: isinstance(item, str), "a string")
    if not isinstance(path, str) or not isinstance(mode, str):
        return None
    if path == "":
        _fail(context, "ValueError", "open() path must not be empty")
    if mode not in {"read", "write", "append"}:
        _fail(context, "ValueError", f"Unknown file mode {mode!r}")
    python_mode = {"read": "r", "write": "w", "append": "a"}[mode]
    try:
        handle = Path(path).open(python_mode, encoding="utf-8")  # noqa: SIM115  The caller closes this file.
    except OSError as exc:
        detail = exc.strerror or "cannot open file"
        _fail(context, "IOError", f"Cannot open {path!r}: {detail}")
    opened = LupeFile(path, mode, handle)
    context.files.append(opened)
    return opened


def _builtin_read(args: list[object], context: BuiltinContext) -> object:
    return _file_call(context, args[0], "read", lambda item: item.read())


def _builtin_read_line(args: list[object], context: BuiltinContext) -> object:
    return _file_call(context, args[0], "read_line", lambda item: item.read_line())


def _builtin_write(args: list[object], context: BuiltinContext) -> object:
    file = args[0]
    text = args[1]
    _expect_file(context, file, "write")
    _expect_type(context, text, "write() text", lambda item: isinstance(item, str), "a string")
    if not isinstance(file, LupeFile) or not isinstance(text, str):
        return None
    try:
        file.write(text)
    except OSError as exc:
        _fail(context, "IOError", str(exc))
    return None


def _builtin_close(args: list[object], context: BuiltinContext) -> object:
    return _file_call(context, args[0], "close", lambda item: item.close())


def _file_call(context: BuiltinContext, file: object, name: str, action: Callable[[LupeFile], object]) -> object:
    _expect_file(context, file, name)
    if not isinstance(file, LupeFile):
        return None
    try:
        return action(file)
    except OSError as exc:
        _fail(context, "IOError", str(exc))
    return None


def _expect_file(context: BuiltinContext, file: object, name: str) -> None:
    _expect_type(context, file, f"{name}() file", lambda item: isinstance(item, LupeFile), "a file")


_ARITY: dict[str, int] = {
    "int": 1,
    "float": 1,
    "str": 1,
    "bool": 1,
    "type": 1,
    "abs": 1,
    "min": 2,
    "max": 2,
    "round": 1,
    "floor": 1,
    "ceil": 1,
    "sqrt": 1,
    "upper": 1,
    "lower": 1,
    "trim": 1,
    "split": 2,
    "join": 2,
    "replace": 3,
    "len": 1,
    "append": 2,
    "pop": 1,
    "keys": 1,
    "values": 1,
    "contains": 2,
    "remove": 2,
    "input": 1,
    "exit": 1,
    "args": 0,
    "open": 2,
    "read": 1,
    "read_line": 1,
    "write": 2,
    "close": 1,
}

_HANDLERS: dict[str, Callable[[list[object], BuiltinContext], object]] = {
    "int": _builtin_int,
    "float": _builtin_float,
    "str": _builtin_str,
    "bool": _builtin_bool,
    "type": _builtin_type,
    "abs": _builtin_abs,
    "min": _builtin_min,
    "max": _builtin_max,
    "round": _builtin_round,
    "floor": _builtin_floor,
    "ceil": _builtin_ceil,
    "sqrt": _builtin_sqrt,
    "upper": _builtin_upper,
    "lower": _builtin_lower,
    "trim": _builtin_trim,
    "split": _builtin_split,
    "join": _builtin_join,
    "replace": _builtin_replace,
    "len": _builtin_len,
    "append": _builtin_append,
    "pop": _builtin_pop,
    "keys": _builtin_keys,
    "values": _builtin_values,
    "contains": _builtin_contains,
    "remove": _builtin_remove,
    "input": _builtin_input,
    "exit": _builtin_exit,
    "args": _builtin_args,
    "open": _builtin_open,
    "read": _builtin_read,
    "read_line": _builtin_read_line,
    "write": _builtin_write,
    "close": _builtin_close,
}
