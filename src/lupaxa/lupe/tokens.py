"""Token kinds produced by the Lupe lexer."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto


class TokenKind(Enum):
    """Every token the lexer can produce."""

    EOF = auto()
    NEWLINE = auto()
    IDENTIFIER = auto()
    INTEGER = auto()
    FLOAT = auto()
    STRING = auto()

    LET = auto()
    CONST = auto()
    IF = auto()
    ELSEIF = auto()
    ELSE = auto()
    END = auto()
    WHILE = auto()
    FOR = auto()
    TO = auto()
    STEP = auto()
    IN = auto()
    FUNCTION = auto()
    RETURN = auto()
    BREAK = auto()
    CONTINUE = auto()
    IMPORT = auto()
    PRINT = auto()
    AND = auto()
    OR = auto()
    NOT = auto()
    TRUE = auto()
    FALSE = auto()
    NULL = auto()

    PLUS = auto()
    MINUS = auto()
    STAR = auto()
    SLASH = auto()
    SLASH_SLASH = auto()
    PERCENT = auto()
    STAR_STAR = auto()
    EQUAL_EQUAL = auto()
    BANG_EQUAL = auto()
    GREATER = auto()
    LESS = auto()
    GREATER_EQUAL = auto()
    LESS_EQUAL = auto()
    EQUAL = auto()
    PLUS_EQUAL = auto()
    MINUS_EQUAL = auto()
    STAR_EQUAL = auto()
    SLASH_EQUAL = auto()
    SLASH_SLASH_EQUAL = auto()
    PERCENT_EQUAL = auto()
    STAR_STAR_EQUAL = auto()

    LPAREN = auto()
    RPAREN = auto()
    LBRACKET = auto()
    RBRACKET = auto()
    LBRACE = auto()
    RBRACE = auto()
    COMMA = auto()
    COLON = auto()
    DOT = auto()


KEYWORDS: dict[str, TokenKind] = {
    "and": TokenKind.AND,
    "break": TokenKind.BREAK,
    "const": TokenKind.CONST,
    "continue": TokenKind.CONTINUE,
    "else": TokenKind.ELSE,
    "elseif": TokenKind.ELSEIF,
    "end": TokenKind.END,
    "false": TokenKind.FALSE,
    "for": TokenKind.FOR,
    "function": TokenKind.FUNCTION,
    "if": TokenKind.IF,
    "import": TokenKind.IMPORT,
    "in": TokenKind.IN,
    "let": TokenKind.LET,
    "not": TokenKind.NOT,
    "null": TokenKind.NULL,
    "or": TokenKind.OR,
    "print": TokenKind.PRINT,
    "return": TokenKind.RETURN,
    "step": TokenKind.STEP,
    "to": TokenKind.TO,
    "true": TokenKind.TRUE,
    "while": TokenKind.WHILE,
}


ASSIGN_OPERATORS: frozenset[TokenKind] = frozenset(
    {
        TokenKind.EQUAL,
        TokenKind.PLUS_EQUAL,
        TokenKind.MINUS_EQUAL,
        TokenKind.STAR_EQUAL,
        TokenKind.SLASH_EQUAL,
        TokenKind.SLASH_SLASH_EQUAL,
        TokenKind.PERCENT_EQUAL,
        TokenKind.STAR_STAR_EQUAL,
    }
)

COMPARISON_OPERATORS: frozenset[TokenKind] = frozenset(
    {
        TokenKind.EQUAL_EQUAL,
        TokenKind.BANG_EQUAL,
        TokenKind.GREATER,
        TokenKind.LESS,
        TokenKind.GREATER_EQUAL,
        TokenKind.LESS_EQUAL,
    }
)


@dataclass(frozen=True)
class Token:
    """One lexical token, including its source position.

    Attributes
    ----------
    value:
        The decoded literal for strings, numbers, and booleans. Keywords that
        are not literals leave this as None. ``null`` uses None as its value
        and is distinguished by ``kind``.
    """

    kind: TokenKind
    lexeme: str
    line: int
    column: int
    literal: object = None


def format_token(token: Token) -> str:
    """Render one token for ``lupe tokens``."""
    if token.kind is TokenKind.EOF:
        return f"{token.line}:{token.column} EOF"
    return f"{token.line}:{token.column} {token.kind.name} {token.lexeme}"
