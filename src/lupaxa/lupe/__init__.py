"""Lupe reference interpreter.

Lupe is a small interpreted scripting language. This package is the Python
reference implementation: a handwritten lexer, a recursive-descent parser, and
a tree-walking interpreter. It does not execute Lupe source with Python's
``eval`` or ``exec``.
"""

from __future__ import annotations

from lupaxa.lupe.version import __version__, get_version

__all__ = ["__version__", "get_version"]
