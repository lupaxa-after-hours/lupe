"""Command-line execution."""

from __future__ import annotations

import io
from pathlib import Path

from lupaxa.lupe.cli import main


def test_run_check_tokens_and_ast(tmp_path: Path, capsys: object) -> None:
    """The inspection commands succeed, and a script can read arguments."""
    script = tmp_path / "example.lupe"
    script.write_text('print "Result:", args()[0]\n', encoding="utf-8")
    assert main(["run", str(script), "--", "42"]) == 0
    captured = capsys.readouterr()
    assert captured.out == "Result: 42\n"

    assert main(["check", str(script)]) == 0
    assert main(["tokens", str(script)]) == 0
    assert "PRINT" in capsys.readouterr().out
    assert main(["ast", str(script)]) == 0
    assert "Print" in capsys.readouterr().out


def test_exit_codes(tmp_path: Path, capsys: object) -> None:
    """Status codes distinguish usage, syntax, runtime, and missing files."""
    del capsys
    assert main(["run", str(tmp_path / "missing.lupe")]) == 4
    broken = tmp_path / "broken.lupe"
    broken.write_text("let =\n", encoding="utf-8")
    assert main(["check", str(broken)]) == 3
    runtime = tmp_path / "runtime.lupe"
    runtime.write_text('print "a" + 1\n', encoding="utf-8")
    assert main(["run", str(runtime)]) == 1
    assert main(["run", str(runtime), "extra"]) == 2
    assert main(["--help"]) == 0
    assert main(["--version"]) == 0
    assert main([]) == 2


def test_exit_function(tmp_path: Path) -> None:
    """``exit(code)`` becomes the process status."""
    script = tmp_path / "stop.lupe"
    script.write_text("exit(7)\n", encoding="utf-8")
    assert main(["run", str(script)]) == 7


def test_error_report_includes_location(tmp_path: Path, capsys: object) -> None:
    """A runtime failure names the category, file, line, and source."""
    script = tmp_path / "example.lupe"
    script.write_text('let result = "Total: " + 42\n', encoding="utf-8")
    assert main(["run", str(script)]) == 1
    captured = capsys.readouterr()
    assert "TypeError:" in captured.err
    assert "Line: 1" in captured.err
    assert "^" in captured.err


def test_direct_script_passes_arguments(tmp_path: Path, capsys: object) -> None:
    """A shebang invokes ``lupe script.lupe`` and passes the remaining arguments."""
    script = tmp_path / "hello.lupe"
    script.write_text("#!/usr/bin/env lupe\nprint args()\n", encoding="utf-8")
    assert main([str(script), "Ada", "Bob"]) == 0
    assert capsys.readouterr().out == '["Ada", "Bob"]\n'
    assert main([str(tmp_path / "missing.lupe")]) == 4


def test_input_strips_the_newline(tmp_path: Path, monkeypatch: object, capsys: object) -> None:
    """``input`` writes the prompt and returns the line without its newline."""
    script = tmp_path / "ask.lupe"
    script.write_text('let name = input("Name: ")\nprint "Hello, " + name\n', encoding="utf-8")
    monkeypatch.setattr("sys.stdin", io.StringIO("Ada\n"))
    assert main(["run", str(script)]) == 0
    captured = capsys.readouterr()
    assert captured.out == "Name: Hello, Ada\n"
