"""Text file builtins."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.helpers import fail, run


def test_write_truncates_and_read_returns_the_new_text(tmp_path: Path) -> None:
    """Write mode replaces an existing file, and read returns that text."""
    path = tmp_path / "notes.txt"
    path.write_text("old\n", encoding="utf-8")
    source = f'let notes = open("{path}", "write")\nwrite(notes, "Hello\\n")\nclose(notes)\nlet again = open("{path}", "read")\nprint read(again)\nclose(again)\n'
    assert run(source) == "Hello\n\n"


def test_append_keeps_existing_text(tmp_path: Path) -> None:
    """Append mode adds text after what is already there."""
    path = tmp_path / "notes.txt"
    path.write_text("A", encoding="utf-8")
    source = f'let notes = open("{path}", "append")\nwrite(notes, "B")\nclose(notes)\n'
    run(source)
    assert path.read_text(encoding="utf-8") == "AB"


def test_read_line_strips_terminators_then_returns_null(tmp_path: Path) -> None:
    """Line reads drop newline terminators, then return null."""
    path = tmp_path / "lines.txt"
    path.write_bytes(b"a\r\nb\rc")
    source = f'let notes = open("{path}", "read")\nprint read_line(notes)\nprint read_line(notes)\nprint read_line(notes)\nprint read_line(notes)\nclose(notes)\n'
    assert run(source) == "a\nb\nc\nnull\n"


def test_read_returns_the_remainder_and_then_empty(tmp_path: Path) -> None:
    """Read shares the position with read_line and returns an empty string at the end."""
    path = tmp_path / "rest.txt"
    path.write_text("one\ntwo\n", encoding="utf-8")
    source = f'let notes = open("{path}", "read")\nprint read_line(notes)\nprint read(notes)\nprint read(notes)\nclose(notes)\n'
    assert run(source) == "one\ntwo\n\n\n"


def test_write_does_not_add_a_newline(tmp_path: Path) -> None:
    """Write stores the string it is given."""
    path = tmp_path / "plain.txt"
    source = f'let notes = open("{path}", "write")\nwrite(notes, "ab")\nclose(notes)\n'
    run(source)
    assert path.read_text(encoding="utf-8") == "ab"


def test_write_is_on_disk_without_close(tmp_path: Path) -> None:
    """A write is flushed before the call returns."""
    path = tmp_path / "kept.txt"
    source = f'let notes = open("{path}", "write")\nwrite(notes, "kept")\n'
    run(source)
    assert path.read_text(encoding="utf-8") == "kept"


def test_mode_and_closed_file_errors(tmp_path: Path) -> None:
    """The wrong operation and a second close are IO errors."""
    path = tmp_path / "notes.txt"
    assert fail(f'let notes = open("{path}", "write")\nprint read(notes)\n').category == "IOError"
    assert fail(f'let notes = open("{path}", "read")\nwrite(notes, "x")\n').category == "IOError"
    assert fail(f'let notes = open("{path}", "write")\nclose(notes)\nwrite(notes, "x")\n').category == "IOError"
    assert fail(f'let notes = open("{path}", "write")\nclose(notes)\nclose(notes)\n').category == "IOError"


def test_missing_path_and_parent_are_io_errors(tmp_path: Path) -> None:
    """A missing read target and a missing parent directory name the path."""
    missing = tmp_path / "missing.txt"
    nested = tmp_path / "no-such-dir" / "notes.txt"
    missing_error = fail(f'open("{missing}", "read")\n')
    parent_error = fail(f'open("{nested}", "write")\n')
    assert missing_error.category == "IOError"
    assert "missing.txt" in missing_error.message
    assert parent_error.category == "IOError"
    assert "notes.txt" in parent_error.message


def test_bad_open_arguments(tmp_path: Path) -> None:
    """Empty paths and unknown modes are value errors. Wrong types and arity are their own errors."""
    path = tmp_path / "notes.txt"
    assert fail('open("", "read")\n').category == "ValueError"
    assert fail(f'open("{path}", "update")\n').category == "ValueError"
    assert fail('open(1, "read")\n').category == "TypeError"
    assert fail(f'open("{path}")\n').category == "ArgumentError"


def test_relative_path_uses_the_working_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A relative path is opened from the process working directory."""
    monkeypatch.chdir(tmp_path)
    run('let notes = open("note.txt", "write")\nwrite(notes, "hi")\nclose(notes)\n')
    assert (tmp_path / "note.txt").read_text(encoding="utf-8") == "hi"


def test_two_names_share_one_file(tmp_path: Path) -> None:
    """Closing one name closes the other name for the same file."""
    path = tmp_path / "notes.txt"
    source = f'let notes = open("{path}", "write")\nlet alias = notes\nclose(alias)\nwrite(notes, "x")\n'
    assert fail(source).category == "IOError"


def test_type_and_print_show_file(tmp_path: Path) -> None:
    """A file prints as the word file and does not read the disk."""
    path = tmp_path / "notes.txt"
    source = f'let notes = open("{path}", "write")\nprint type(notes)\nprint str(notes)\nprint notes\nclose(notes)\n'
    assert run(source) == "file\nfile\nfile\n"


def test_file_comparison_is_a_type_error(tmp_path: Path) -> None:
    """Files are not compared with ==."""
    path = tmp_path / "notes.txt"
    error = fail(f'let notes = open("{path}", "write")\nlet alias = notes\nprint alias == notes\n')
    assert error.category == "TypeError"


def test_open_cannot_be_redeclared() -> None:
    """The new builtin names are protected."""
    assert fail("let open = 1\n").category == "RuntimeError"


def test_invalid_utf8_is_an_io_error(tmp_path: Path) -> None:
    """Bytes that are not UTF-8 fail when they are read."""
    path = tmp_path / "bad.txt"
    path.write_bytes(b"\xff")
    error = fail(f'let notes = open("{path}", "read")\nprint read(notes)\n')
    assert error.category == "IOError"
    assert "invalid UTF-8" in error.message
