"""Example scripts that ship with the repository."""

from __future__ import annotations

import io
from pathlib import Path

from lupaxa.lupe.engine import execute_source, open_source

_EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def test_hello_example() -> None:
    """The hello sample asks for a name and greets that name."""
    stdout = io.StringIO()
    execute_source(open_source(_EXAMPLES / "hello.lupe"), stdin=io.StringIO("Ada\n"), stdout=stdout)
    assert stdout.getvalue() == "Enter your name: Hello, Ada\n"


def test_fibonacci_example() -> None:
    """The Fibonacci sample prints the first ten numbers."""
    stdout = io.StringIO()
    execute_source(open_source(_EXAMPLES / "fibonacci.lupe"), stdout=stdout)
    assert stdout.getvalue() == "Lupe Fibonacci Generator\n------------------------\n0\n1\n1\n2\n3\n5\n8\n13\n21\n34\n"


def test_module_example() -> None:
    """The maths sample adds a constant from the imported file."""
    stdout = io.StringIO()
    execute_source(open_source(_EXAMPLES / "use_maths.lupe"), stdout=stdout)
    assert stdout.getvalue() == "52\n"
