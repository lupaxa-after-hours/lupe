"""Built-in functions."""

from __future__ import annotations

from tests.helpers import fail, run


def test_conversions_and_type_name() -> None:
    """Conversions are explicit, and ``type`` reports the Lupe type name."""
    source = 'print int("10")\nprint int(true)\nprint float(3)\nprint str(null)\nprint bool("")\nprint bool("x")\nprint type([1])\n'
    assert run(source) == "10\n1\n3.0\nnull\nfalse\ntrue\nlist\n"
    assert fail('print int("no")\n').category == "ValueError"


def test_maths_and_strings() -> None:
    """Maths and string helpers cover the initial set."""
    source = 'print abs(-3)\nprint min(3, 1)\nprint max("a", "b")\nprint round(2.5)\nprint round(-2.5)\nprint floor(1.9)\nprint ceil(1.1)\nprint sqrt(9)\n'
    assert run(source) == "3\n1\nb\n3\n-3\n1\n2\n3.0\n"
    text = 'print upper("ab")\nprint lower("AB")\nprint trim("  x  ")\nprint split("a,b", ",")\nprint join(["a", "b"], "-")\nprint replace("aba", "a", "c")\n'
    assert run(text) == 'AB\nab\nx\n["a", "b"]\na-b\ncbc\n'
    assert fail("print sqrt(-1)\n").category == "ValueError"


def test_collection_and_system_helpers() -> None:
    """Collection helpers mutate lists, and ``args`` returns the script arguments."""
    source = "let items = [1]\nappend(items, 2)\nprint pop(items)\nprint len(items)\nprint contains(items, 1)\nremove(items, 0)\nprint len(items)\n"
    assert run(source) == "2\n1\ntrue\n0\n"
    assert run("print args()\n", args=["first", "second"]) == '["first", "second"]\n'
    dictionary = 'let item = {"b": 1, "a": 2}\nprint keys(item)\nprint values(item)\nprint contains(item, "a")\nremove(item, "b")\nprint keys(item)\n'
    assert run(dictionary) == '["b", "a"]\n[1, 2]\ntrue\n["a"]\n'
    assert fail("print len(1)\n").category == "TypeError"
    assert fail("print abs(1, 2)\n").category == "ArgumentError"
    assert fail("let len = 1\n").category == "RuntimeError"
