"""Interactive execution."""

from __future__ import annotations

import io

import pytest

from lupaxa.lupe.repl import run_repl


def _session(text: str) -> tuple[str, str, int]:
    stdout = io.StringIO()
    stderr = io.StringIO()
    status = run_repl(io.StringIO(text), stdout, stderr)
    return stdout.getvalue(), stderr.getvalue(), status


def test_repl_keeps_state_and_prints_expressions() -> None:
    """Values survive between lines, and a bare expression prints."""
    stdout, stderr, status = _session('let x = 10\nlet y = 20\nx + y\nprint "Hello"\n')
    assert status == 0
    assert "Lupe " in stdout
    assert "Interactive interpreter" in stdout
    assert "30" in stdout
    assert "Hello" in stdout
    assert stderr == ""


def test_repl_exit_stops_the_session() -> None:
    """``exit(code)`` ends the session with that status and skips later lines."""
    stdout = io.StringIO()
    stderr = io.StringIO()
    with pytest.raises(SystemExit) as caught:
        run_repl(io.StringIO("exit(4)\nprint 1\n"), stdout, stderr)
    assert caught.value.code == 4
    assert stderr.getvalue() == ""
    assert "\n1\n" not in stdout.getvalue()


def test_repl_end_of_input_inside_a_block_is_syntax() -> None:
    """Closing the input in the middle of a block is a syntax failure."""
    stdout, stderr, status = _session("if true\n")
    del stdout
    assert status == 3
    assert "SyntaxError" in stderr


def test_repl_accepts_a_multiline_function_and_survives_errors() -> None:
    """A block can span lines, and a bad line does not end the session."""
    source = "function add(a, b)\nreturn a + b\nend\nadd(2, 3)\nlet =\nprint 1\n"
    stdout, stderr, status = _session(source)
    assert status == 0
    assert "5" in stdout
    assert "SyntaxError" in stderr
    assert "1" in stdout
