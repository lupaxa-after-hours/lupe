"""Module imports."""

from __future__ import annotations

from pathlib import Path

import pytest

from lupaxa.lupe.engine import execute_source, open_source
from lupaxa.lupe.errors import LupeError


def test_import_runs_once_and_uses_the_filename_namespace(tmp_path: Path) -> None:
    """A module keeps its own globals and can be called through its stem."""
    (tmp_path / "maths.lupe").write_text("function add(a, b)\nreturn a + b\nend\nlet calls = 1\n", encoding="utf-8")
    (tmp_path / "main.lupe").write_text('import "maths.lupe"\nimport "maths.lupe"\nprint maths.add(10, 20)\nprint maths.calls\n', encoding="utf-8")
    import io

    stdout = io.StringIO()
    execute_source(open_source(tmp_path / "main.lupe"), stdout=stdout)
    assert stdout.getvalue() == "30\n1\n"


def test_relative_import_and_circular_import(tmp_path: Path) -> None:
    """Imports resolve beside the importing file, and a cycle is an import error."""
    library = tmp_path / "lib"
    library.mkdir()
    (library / "other.lupe").write_text("function value()\nreturn 7\nend\n", encoding="utf-8")
    (library / "main.lupe").write_text('import "other.lupe"\nprint other.value()\n', encoding="utf-8")
    import io

    stdout = io.StringIO()
    execute_source(open_source(library / "main.lupe"), stdout=stdout)
    assert stdout.getvalue() == "7\n"

    (tmp_path / "a.lupe").write_text('import "b.lupe"\n', encoding="utf-8")
    (tmp_path / "b.lupe").write_text('import "a.lupe"\n', encoding="utf-8")
    with pytest.raises(LupeError) as caught:
        execute_source(open_source(tmp_path / "a.lupe"))
    assert caught.value.category == "ImportError"
    assert "Circular" in caught.value.message
