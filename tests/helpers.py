"""Shared helpers for executing Lupe source in tests."""

from __future__ import annotations

import io
from pathlib import Path

from lupaxa.lupe.engine import execute_text, format_tokens, format_tree, parse_source, scan
from lupaxa.lupe.errors import LupeError
from lupaxa.lupe.source import source_from_text


def run(source: str, *, args: list[str] | None = None, stdin: str = "", filename: str = "test.lupe") -> str:
    """Execute source and return captured standard output."""
    stdout = io.StringIO()
    execute_text(source, filename=filename, args=args, stdin=io.StringIO(stdin), stdout=stdout)
    return stdout.getvalue()


def fail(source: str, *, filename: str = "test.lupe") -> LupeError:
    """Execute source and return the Lupe error it raises."""
    try:
        run(source, filename=filename)
    except LupeError as exc:
        return exc
    raise AssertionError("expected a Lupe error")


def tokens(source: str) -> str:
    """Return the token listing for source."""
    text = source_from_text(source, filename="test.lupe", directory=Path.cwd())
    return format_tokens(scan(text))


def tree(source: str) -> str:
    """Return the syntax tree for source."""
    text = source_from_text(source, filename="test.lupe", directory=Path.cwd())
    return format_tree(parse_source(text))
