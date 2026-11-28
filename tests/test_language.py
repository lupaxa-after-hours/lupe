"""Execution of the core language."""

from __future__ import annotations

from lupaxa.lupe.runtime import RECURSION_LIMIT
from tests.helpers import fail, run


def test_arithmetic_precedence_and_floor_division() -> None:
    """Division yields a float, and floor division rounds toward negative infinity."""
    assert run("print (10 + 5) * 2\n") == "30\n"
    assert run("print 10 / 4\n") == "2.5\n"
    assert run("print -7 // 2\n") == "-4\n"
    assert run("print 2 ** 3 ** 2\n") == "512\n"
    assert run("print -2 ** 2\n") == "-4\n"
    assert run("let n = 10\nn *= 2\nn //= 3\nprint n\n") == "6\n"


def test_string_concatenation_is_strict() -> None:
    """Strings concatenate with ``+``. A string and a number do not."""
    assert run('print "Hello, " + "World"\n') == "Hello, World\n"
    error = fail('let message = "Count: " + 10\n')
    assert error.category == "TypeError"
    assert "string" in error.message
    assert "integer" in error.message


def test_division_by_zero() -> None:
    """Dividing by zero is an arithmetic error."""
    assert fail("print 1 / 0\n").category == "ArithmeticError"


def test_short_circuit_and_strict_booleans() -> None:
    """``and`` and ``or`` skip the right side, and conditions must be booleans."""
    source = 'function boom()\nprint "no"\nend\nprint false and boom()\nprint true or boom()\n'
    assert run(source) == "false\ntrue\n"
    assert fail("if 1\nprint 1\nend\n").category == "TypeError"


def test_variables_constants_and_dynamic_types() -> None:
    """Declarations, reassignment, constants, and changing types behave as specified."""
    source = 'let value = 100\nvalue = "Hello"\nvalue = true\nprint value\nlet empty\nprint empty\n'
    assert run(source) == "true\nnull\n"
    assert fail("counter = 1\n").category == "RuntimeError"
    assert fail("let name = 1\nlet name = 2\n").category == "RuntimeError"
    const = "const PI = 3.14\nPI = 3\n"
    assert "constant" in fail(const).message
    mutable = "const numbers = [1]\nappend(numbers, 2)\nprint numbers\n"
    assert run(mutable) == "[1, 2]\n"


def test_conditions_and_loops() -> None:
    """If, while, numeric for, and collection for cover the control-flow rules."""
    grades = 'let score = 75\nif score >= 90\nprint "Excellent"\nelseif score >= 70\nprint "Good"\nelse\nprint "Fail"\nend\n'
    assert run(grades) == "Good\n"
    counted = "let counter = 1\nwhile counter <= 3\nprint counter\ncounter += 1\nend\n"
    assert run(counted) == "1\n2\n3\n"
    stepped = "for i = 0 to 4 step 2\nprint i\nend\n"
    assert run(stepped) == "0\n2\n4\n"
    descending = "for i = 3 to 1 step -1\nprint i\nend\n"
    assert run(descending) == "3\n2\n1\n"
    assert fail("for i = 1 to 2 step 0\nend\n").category == "ValueError"
    names = 'let names = ["Ann", "Bo"]\nfor name in names\nprint name\nend\n'
    assert run(names) == "Ann\nBo\n"
    skipped = "for i = 1 to 5\nif i == 3\nbreak\nend\nif i == 2\ncontinue\nend\nprint i\nend\n"
    assert run(skipped) == "1\n"


def test_functions_scope_and_recursion() -> None:
    """Functions return values, locals shadow globals, and recursion is allowed."""
    scope = "let value = 10\nfunction example()\nlet value = 20\nprint value\nend\nexample()\nprint value\n"
    assert run(scope) == "20\n10\n"
    reads = "let value = 10\nfunction example()\nprint value\nend\nexample()\n"
    assert run(reads) == "10\n"
    blocked = "let value = 10\nfunction example()\nvalue = 2\nend\nexample()\n"
    blocked_error = fail(blocked)
    assert blocked_error.category == "RuntimeError"
    assert blocked_error.message == "Cannot assign to global variable 'value' from inside a function"
    assert "example at test.lupe:5" in blocked_error.render()
    assert run("function blank()\nend\nprint blank()\n") == "null\n"
    factorial = "function factorial(n)\nif n <= 1\nreturn 1\nend\nreturn n * factorial(n - 1)\nend\nprint factorial(5)\n"
    assert run(factorial) == "120\n"
    missing = "function add(a, b)\nreturn a + b\nend\nprint add(1)\n"
    assert fail(missing).category == "ArgumentError"
    early = "print later()\nfunction later()\nreturn 1\nend\n"
    assert fail(early).category == "NameError"


def test_collections() -> None:
    """Lists and dictionaries use reference semantics and zero-based indexes."""
    source = "let numbers = [10, 20, 30]\nnumbers[1] = 50\nlet alias = numbers\nalias[0] = 1\nprint numbers\n"
    assert run(source) == "[1, 50, 30]\n"
    user = 'let user = {"name": "Alice"}\nuser["country"] = "UK"\nprint user["name"]\nprint user["country"]\n'
    assert run(user) == "Alice\nUK\n"
    assert fail("let numbers = [1]\nprint numbers[4]\n").category == "IndexError"
    assert fail('let user = {"name": "A"}\nprint user["missing"]\n').category == "KeyError"
    assert fail("let numbers = [1]\nprint numbers[-1]\n").category == "IndexError"


def test_call_trace_names_each_function() -> None:
    """A failure inside a call lists the Lupe functions that led there."""
    source = 'function inner()\nprint "a" + 1\nend\nfunction outer()\ninner()\nend\nouter()\n'
    error = fail(source)
    rendered = error.render()
    assert error.category == "TypeError"
    assert "outer at test.lupe:7" in rendered
    assert "inner at test.lupe:5" in rendered
    assert "Trace:" in rendered


def test_recursion_limit() -> None:
    """A call chain stops at the documented Lupe recursion limit."""
    error = fail("function down(n)\nreturn down(n - 1)\nend\ndown(1)\n")
    assert error.category == "RuntimeError"
    assert error.message == f"Recursion limit of {RECURSION_LIMIT} exceeded"
    assert len(error.trace) == RECURSION_LIMIT


def test_characters_and_dictionary_keys() -> None:
    """Strings yield characters, and dictionaries yield keys in insertion order."""
    source = 'for ch in "ab"\nprint ch\nend\nlet item = {"b": 1, "a": 2}\nfor key in item\nprint key\nend\n'
    assert run(source) == "a\nb\nb\na\n"
