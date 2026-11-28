"""Syntax validation and abstract syntax tree shape."""

from __future__ import annotations

import pytest

from lupaxa.lupe.errors import LupeError
from tests.helpers import tree


def test_let_and_arithmetic_tree() -> None:
    """A declaration of an arithmetic expression keeps operator nesting."""
    dumped = tree("let result = (10 + 5) * 2\n")
    assert "Let result" in dumped
    assert "Binary STAR" in dumped
    assert "Binary PLUS" in dumped


def test_exponent_is_right_associative() -> None:
    """``2 ** 3 ** 2`` is ``2 ** (3 ** 2)``."""
    dumped = tree("2 ** 3 ** 2\n")
    assert dumped.index("Literal 2") < dumped.index("Literal 3")
    assert dumped.count("Binary STAR_STAR") == 2


def test_comparison_chaining_is_rejected() -> None:
    """Chained comparisons are a syntax error."""
    with pytest.raises(LupeError) as caught:
        tree("1 < 2 < 3\n")
    assert caught.value.category == "SyntaxError"
    assert "chaining" in caught.value.message


def test_continue_outside_loop_is_syntax() -> None:
    """``continue`` outside a loop is rejected before execution."""
    with pytest.raises(LupeError) as caught:
        tree("continue\n")
    assert caught.value.category == "SyntaxError"


def test_break_outside_loop_is_syntax() -> None:
    """``break`` outside a loop is rejected before execution."""
    with pytest.raises(LupeError) as caught:
        tree("break\n")
    assert caught.value.category == "SyntaxError"


def test_function_inside_block_is_syntax() -> None:
    """Functions are only allowed at the top level of a submission."""
    source = "if true\nfunction inner()\nend\nend\n"
    with pytest.raises(LupeError) as caught:
        tree(source)
    assert "top level" in caught.value.message


def test_const_must_be_initialised() -> None:
    """A constant without a value is a syntax error."""
    with pytest.raises(LupeError) as caught:
        tree("const PI\n")
    assert "initialised" in caught.value.message
