"""Shared execution state for one Lupe program."""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from typing import TextIO

from lupaxa.lupe.errors import TraceFrame
from lupaxa.lupe.files import LupeFile


@dataclass
class Runtime:
    """Streams, arguments, and the call stack shared by every module."""

    stdout: TextIO
    stdin: TextIO
    args: list[str]
    trace: list[TraceFrame] = field(default_factory=list)
    depth: int = 0
    loader: object | None = None
    files: list[LupeFile] = field(default_factory=list)

    def close_open_files(self) -> None:
        """Close files still open at the end of a script or REPL session."""
        for item in self.files:
            item.close_quietly()


# The interpreter enforces this limit on Lupe function calls, not on Python frames.
RECURSION_LIMIT = 1000

# One Lupe call keeps several Python frames alive. Reserve enough host stack
# that this limit is reported before CPython raises RecursionError.
_HOST_FRAMES_PER_CALL = 8
_HOST_STACK_MARGIN = 2000


def ensure_host_stack() -> None:
    """Raise CPython's recursion limit when it would hide the Lupe limit."""
    needed = RECURSION_LIMIT * _HOST_FRAMES_PER_CALL + _HOST_STACK_MARGIN
    if sys.getrecursionlimit() < needed:
        sys.setrecursionlimit(needed)
