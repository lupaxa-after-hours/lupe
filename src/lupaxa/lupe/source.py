"""Load Lupe source text."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from lupaxa.lupe.errors import LupeError


@dataclass
class SourceFile:
    """One UTF-8 source file with normalised newlines.

    Attributes
    ----------
    filename:
        The name shown in diagnostics. This is the path the user wrote, or the
        import string, not necessarily an absolute path.
    directory:
        The directory relative imports are resolved against.
    """

    filename: str
    directory: Path
    text: str
    lines: list[str]

    def line_text(self, line: int) -> str | None:
        """Return a 1-based source line, or None when it is out of range."""
        if line < 1 or line > len(self.lines):
            return None
        return self.lines[line - 1]


def load_source(path: Path, *, filename: str | None = None) -> SourceFile:
    """Read a source file as UTF-8 and normalise line endings.

    Parameters
    ----------
    path:
        Filesystem path to open.
    filename:
        Diagnostic name. Defaults to ``path.name``.

    Raises
    ------
    LupeError
        The file cannot be read or is not valid UTF-8.
    """
    display = filename if filename is not None else path.name
    try:
        data = path.read_bytes()
    except OSError as exc:
        detail = exc.strerror or "unable to read file"
        raise LupeError("ImportError", f"Cannot read source file: {detail}", filename=display) from exc
    if data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise LupeError("LexicalError", "Source file is not valid UTF-8", filename=display, line=1, column=1) from exc
    return source_from_text(text, filename=display, directory=path.resolve().parent)


def source_from_text(text: str, *, filename: str, directory: Path | None = None) -> SourceFile:
    """Build a source file from an in-memory string."""
    normalised = text.replace("\r\n", "\n").replace("\r", "\n")
    if normalised.startswith("\ufeff"):
        normalised = normalised[1:]
    base = directory if directory is not None else Path.cwd()
    return SourceFile(filename=filename, directory=base, text=normalised, lines=normalised.split("\n"))
