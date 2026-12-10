"""Interactive Lupe session.

The session keeps variables, functions, imported modules, and open files between lines.
A trailing expression prints its value. Errors are reported and the session
continues. ``exit(code)`` ends the session.
"""

from __future__ import annotations

from pathlib import Path
from typing import TextIO

from lupaxa.lupe.engine import parse_source, start_interpreter
from lupaxa.lupe.errors import LupeError
from lupaxa.lupe.interpreter import Interpreter
from lupaxa.lupe.source import source_from_text
from lupaxa.lupe.version import get_version


def run_repl(stdin: TextIO, stdout: TextIO, stderr: TextIO) -> int:
    """Read, evaluate, and print until end of input or ``exit()``.

    Returns
    -------
    int
        The process status. End of input on a complete submission is 0.
        End of input in the middle of a block is 3.
    """
    stdout.write(f"Lupe {get_version()}\n")
    stdout.write("Interactive interpreter\n\n")
    interpreter = start_interpreter(source_from_text("", filename="<repl>", directory=Path.cwd()), stdin=stdin, stdout=stdout)
    try:
        return _session(interpreter, stdin, stdout, stderr)
    finally:
        interpreter.runtime.close_open_files()


def _session(interpreter: Interpreter, stdin: TextIO, stdout: TextIO, stderr: TextIO) -> int:
    """Read submissions until end of input. Open files stay open between lines."""
    buffer = ""
    while True:
        stdout.write(">>> " if buffer == "" else "... ")
        stdout.flush()
        line = stdin.readline()
        if line == "":
            if buffer.strip() == "":
                stdout.write("\n")
                return 0
            stderr.write("SyntaxError: Unexpected end of input\n")
            return 3
        text = line[:-1] if line.endswith("\n") else line
        buffer = text if buffer == "" else f"{buffer}\n{text}"
        if buffer.strip() == "":
            buffer = ""
            continue
        source = source_from_text(buffer, filename="<repl>", directory=Path.cwd())
        interpreter.source = source
        try:
            program = parse_source(source)
        except LupeError as exc:
            if exc.incomplete:
                continue
            stderr.write(exc.render() + "\n")
            buffer = ""
            continue
        try:
            interpreter.execute(program, repl=True)
        except LupeError as exc:
            stderr.write(exc.render() + "\n")
        buffer = ""
