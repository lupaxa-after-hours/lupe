"""Command-line interface for the Lupe reference interpreter."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from lupaxa.lupe.engine import execute_source, format_tokens, format_tree, open_source, parse_source, scan
from lupaxa.lupe.errors import LupeError
from lupaxa.lupe.repl import run_repl
from lupaxa.lupe.version import __version__

_COMMANDS = frozenset({"run", "check", "tokens", "ast", "repl"})


def main(argv: list[str] | None = None) -> int:
    """Run the ``lupe`` command and return a process status.

    Parameters
    ----------
    argv:
        Arguments after the program name. Defaults to ``sys.argv[1:]``.
    """
    try:
        return _dispatch(sys.argv[1:] if argv is None else argv)
    except LupeError as exc:
        print(exc.render(), file=sys.stderr)
        return _status(exc)
    except SystemExit as exc:
        return _exit_code(exc)
    except KeyboardInterrupt:
        print("Lupe: interrupted", file=sys.stderr)
        return 130


def _dispatch(argv: list[str]) -> int:
    if argv and not argv[0].startswith("-") and argv[0] not in _COMMANDS:
        execute_source(open_source(Path(argv[0])), args=argv[1:])
        return 0
    parser = argparse.ArgumentParser(
        prog="lupe",
        description="Lupe reference interpreter. A script path may replace run, which is how #!/usr/bin/env lupe starts a file.",
    )
    parser.add_argument("--version", action="version", version=f"Lupe {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    run = commands.add_parser("run", help="Execute a script")
    run.add_argument("file", help="Path to a .lupe source file")
    run.add_argument("script_args", nargs=argparse.REMAINDER, help="Arguments after -- are returned by args()")

    check = commands.add_parser("check", help="Parse a script without executing it")
    check.add_argument("file", help="Path to a .lupe source file")

    tokens = commands.add_parser("tokens", help="Print the tokens from a script")
    tokens.add_argument("file", help="Path to a .lupe source file")

    tree = commands.add_parser("ast", help="Print the abstract syntax tree of a script")
    tree.add_argument("file", help="Path to a .lupe source file")

    commands.add_parser("repl", help="Start the interactive interpreter")

    parsed = parser.parse_args(argv)
    if parsed.command == "repl":
        return run_repl(sys.stdin, sys.stdout, sys.stderr)
    source = open_source(Path(parsed.file))
    if parsed.command == "check":
        parse_source(source)
        return 0
    if parsed.command == "tokens":
        print(format_tokens(scan(source)))
        return 0
    if parsed.command == "ast":
        print(format_tree(parse_source(source)))
        return 0
    script_args = _script_arguments(argv, parser)
    execute_source(source, args=script_args)
    return 0


def _script_arguments(argv: list[str], parser: argparse.ArgumentParser) -> list[str]:
    """Return arguments after ``--``. Anything else after the filename is an error.

    Argparse consumes ``--`` before a remainder list sees it, so this looks at
    the original argument vector.
    """
    if "--" in argv:
        return argv[argv.index("--") + 1 :]
    if len(argv) > 2:
        parser.error("script arguments must follow --")
    return []


def _status(error: LupeError) -> int:
    if error.category in {"LexicalError", "SyntaxError"}:
        return 3
    if error.category == "ImportError":
        return 4
    return 1


def _exit_code(exc: SystemExit) -> int:
    code = exc.code
    if code is None:
        return 0
    if isinstance(code, int):
        return code
    print(code, file=sys.stderr)
    return 1
