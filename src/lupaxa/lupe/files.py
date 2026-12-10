"""Text files opened by Lupe builtins."""

from __future__ import annotations

from contextlib import suppress
from typing import IO


class LupeFile:
    """One open text file. Assigning the value shares this object."""

    def __init__(self, path: str, mode: str, handle: IO[str]) -> None:
        """Store the path, mode, and open handle."""
        self.path = path
        self.mode = mode
        self._handle: IO[str] | None = handle

    def read(self) -> str:
        """Return the unread remainder, including newline characters."""
        handle = self._readable()
        try:
            return handle.read()
        except UnicodeError as exc:
            raise OSError(f"Cannot read {self.path!r}: invalid UTF-8") from exc

    def read_line(self) -> str | None:
        """Return the next line without its terminator, or None at the end."""
        handle = self._readable()
        try:
            line = handle.readline()
        except UnicodeError as exc:
            raise OSError(f"Cannot read {self.path!r}: invalid UTF-8") from exc
        if line == "":
            return None
        if line.endswith("\n"):
            line = line[:-1]
        if line.endswith("\r"):
            line = line[:-1]
        return line

    def write(self, text: str) -> None:
        """Write text and flush it. No newline is added."""
        handle = self._writable()
        try:
            handle.write(text)
            handle.flush()
        except UnicodeError as exc:
            raise OSError(f"Cannot write {self.path!r}: invalid UTF-8") from exc

    def close(self) -> None:
        """Close the file. A second close fails."""
        handle = self._require_open()
        handle.close()
        self._handle = None

    def close_quietly(self) -> None:
        """Close the file during shutdown. An already closed file is left alone."""
        handle = self._handle
        if handle is None:
            return
        # Shutdown must not hide the script result.
        with suppress(OSError):
            handle.close()
        self._handle = None

    def _readable(self) -> IO[str]:
        handle = self._require_open()
        if self.mode != "read":
            raise OSError("Cannot read a file opened for writing")
        return handle

    def _writable(self) -> IO[str]:
        handle = self._require_open()
        if self.mode == "read":
            raise OSError("Cannot write a file opened for reading")
        return handle

    def _require_open(self) -> IO[str]:
        handle = self._handle
        if handle is None:
            raise OSError("File is closed")
        return handle
