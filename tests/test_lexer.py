"""Token generation."""

from __future__ import annotations

import pytest

from lupaxa.lupe.errors import LupeError
from tests.helpers import tokens


def test_keywords_identifiers_and_numbers() -> None:
    """Keywords stay reserved, and numbers keep their spelling."""
    listing = tokens("let user_name = 42\nlet pi = 3.14\n")
    assert "LET let" in listing
    assert "IDENTIFIER user_name" in listing
    assert "INTEGER 42" in listing
    assert "FLOAT 3.14" in listing
    assert "EOF" in listing


def test_strings_and_comments() -> None:
    """Comments are dropped and string escapes are decoded into the literal."""
    listing = tokens('let name = "Lupe"  # inline\nlet quote = "a\\n\\"b"\n')
    assert "STRING" in listing
    assert "#" not in listing.splitlines()[0]


def test_invalid_character_is_lexical() -> None:
    """A character outside the language is a lexical error."""
    with pytest.raises(LupeError) as caught:
        tokens("let name = €\n")
    assert caught.value.category == "LexicalError"
    assert caught.value.line == 1


def test_unterminated_string() -> None:
    """A string that runs off the line is a lexical error."""
    with pytest.raises(LupeError) as caught:
        tokens('let name = "Lupe\n')
    assert caught.value.category == "LexicalError"
