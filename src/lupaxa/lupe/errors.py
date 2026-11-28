"""Lupe error categories and rendered diagnostics."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class TraceFrame:
    """One Lupe function call, recorded for a diagnostic."""

    name: str
    filename: str
    line: int


@dataclass
class LupeError(Exception):
    """A lexical, syntax, or runtime failure in a Lupe program.

    Attributes
    ----------
    category:
        The error name shown to the user, such as ``TypeError``.
    message:
        A short description of what went wrong.
    incomplete:
        True when the parser reached the end of input while a statement was still open.
        The REPL uses this to ask for another line.
    """

    category: str
    message: str
    filename: str | None = None
    line: int | None = None
    column: int | None = None
    source_line: str | None = None
    trace: list[TraceFrame] = field(default_factory=list)
    incomplete: bool = False

    def __post_init__(self) -> None:
        """Store the message on the base exception as well as the field."""
        Exception.__init__(self, self.message)

    def render(self) -> str:
        """Format the diagnostic with location, source, and call trace."""
        lines = [f"{self.category}: {self.message}", ""]
        if self.filename is not None:
            lines.append(f"  File: {self.filename}")
        if self.line is not None:
            lines.append(f"  Line: {self.line}")
        if self.column is not None:
            lines.append(f"  Column: {self.column}")
        if self.source_line is not None:
            lines.append("")
            lines.append(f"  {self.source_line}")
            if self.column is not None and self.column >= 1:
                lines.append(f"  {' ' * (self.column - 1)}^")
        if self.trace:
            lines.append("")
            lines.append("  Trace:")
            for frame in self.trace:
                lines.append(f"    {frame.name} at {frame.filename}:{frame.line}")
        return "\n".join(lines)
