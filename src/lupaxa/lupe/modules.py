"""Load Lupe modules.

Each resolved file runs at most once. Imports are resolved relative to the
importing file. Circular imports fail with an import error.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import NoReturn

from lupaxa.lupe.ast import Node
from lupaxa.lupe.builtins import BUILTIN_NAMES
from lupaxa.lupe.errors import LupeError
from lupaxa.lupe.interpreter import Interpreter, Module
from lupaxa.lupe.lexer import tokenize
from lupaxa.lupe.parser import parse
from lupaxa.lupe.runtime import Runtime
from lupaxa.lupe.source import SourceFile, load_source
from lupaxa.lupe.tokens import KEYWORDS

_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")


class ModuleLoader:
    """Cache and execute imported Lupe files for one program run."""

    def __init__(self, runtime: Runtime) -> None:
        """Create an empty module cache bound to ``runtime``."""
        self.runtime = runtime
        self.cache: dict[Path, Module] = {}
        self.loading: set[Path] = set()

    def load(self, specifier: str, importer: SourceFile, node: Node) -> Module:
        """Load ``specifier`` relative to ``importer`` and return the module."""
        path = self._resolve(specifier, importer, node)
        cached = self.cache.get(path)
        if cached is not None:
            return cached
        if path in self.loading:
            self._fail(importer, node, f"Circular import of {specifier!r}")
        self.loading.add(path)
        try:
            if not path.is_file():
                self._fail(importer, node, f"Cannot find module {specifier!r}")
            source = load_source(path, filename=specifier)
            interpreter = Interpreter(self.runtime, source)
            interpreter.execute(parse(tokenize(source), source))
            module = Module(self._namespace(specifier, importer, node), str(path), interpreter)
            self.cache[path] = module
            return module
        finally:
            self.loading.discard(path)

    def _resolve(self, specifier: str, importer: SourceFile, node: Node) -> Path:
        if specifier == "":
            self._fail(importer, node, "Import path cannot be empty")
        candidate = Path(specifier)
        if candidate.is_absolute():
            self._fail(importer, node, "Absolute import paths are not supported")
        if candidate.suffix != ".lupe":
            self._fail(importer, node, "Import path must end with .lupe")
        return (importer.directory / candidate).resolve()

    def _namespace(self, specifier: str, importer: SourceFile, node: Node) -> str:
        name = Path(specifier).stem
        if _IDENTIFIER.fullmatch(name) is None or name in KEYWORDS or name in BUILTIN_NAMES:
            self._fail(importer, node, f"Module name '{name}' is not a usable identifier")
        return name

    def _fail(self, importer: SourceFile, node: Node, message: str) -> NoReturn:
        raise LupeError(
            "ImportError",
            message,
            filename=importer.filename,
            line=node.line,
            column=node.column,
            source_line=importer.line_text(node.line),
        )
