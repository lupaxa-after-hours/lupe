"""Run Lupe source from a file, a string, or the interactive session."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import TextIO

from lupaxa.lupe.ast import Program, dump_program
from lupaxa.lupe.errors import LupeError
from lupaxa.lupe.interpreter import Interpreter
from lupaxa.lupe.lexer import tokenize
from lupaxa.lupe.modules import ModuleLoader
from lupaxa.lupe.parser import parse
from lupaxa.lupe.runtime import Runtime, ensure_host_stack
from lupaxa.lupe.source import SourceFile, load_source, source_from_text
from lupaxa.lupe.tokens import Token, format_token


def open_source(path: Path) -> SourceFile:
    """Load a source file, reporting a missing file as an import error."""
    if not path.is_file():
        raise LupeError("ImportError", f"Cannot find source file {str(path)!r}", filename=str(path), line=1, column=1)
    return load_source(path, filename=str(path))


def scan(source: SourceFile) -> list[Token]:
    """Tokenise a source file."""
    return tokenize(source)


def parse_source(source: SourceFile) -> Program:
    """Tokenise and parse a source file without executing it."""
    return parse(tokenize(source), source)


def format_tokens(tokens: list[Token]) -> str:
    """Render tokens one per line."""
    return "\n".join(format_token(token) for token in tokens)


def format_tree(program: Program) -> str:
    """Render the abstract syntax tree."""
    return dump_program(program)


def start_interpreter(
    source: SourceFile,
    *,
    args: list[str] | None = None,
    stdin: TextIO | None = None,
    stdout: TextIO | None = None,
) -> Interpreter:
    """Create an interpreter whose module loader shares one runtime."""
    ensure_host_stack()
    runtime = Runtime(
        stdout=stdout if stdout is not None else sys.stdout,
        stdin=stdin if stdin is not None else sys.stdin,
        args=list(args or []),
    )
    runtime.loader = ModuleLoader(runtime)
    return Interpreter(runtime, source)


def execute_source(
    source: SourceFile,
    *,
    args: list[str] | None = None,
    stdin: TextIO | None = None,
    stdout: TextIO | None = None,
) -> None:
    """Parse and execute a source file."""
    interpreter = start_interpreter(source, args=args, stdin=stdin, stdout=stdout)
    try:
        interpreter.execute(parse_source(source))
    finally:
        interpreter.runtime.close_open_files()


def execute_text(
    text: str,
    *,
    filename: str = "<stdin>",
    directory: Path | None = None,
    args: list[str] | None = None,
    stdin: TextIO | None = None,
    stdout: TextIO | None = None,
) -> None:
    """Parse and execute source text."""
    source = source_from_text(text, filename=filename, directory=directory)
    execute_source(source, args=args, stdin=stdin, stdout=stdout)
