"""Handwritten lexer for Lupe.

The lexer does not use Python's ``eval`` or ``exec``. Indentation is ignored.
A newline ends a statement only when it is outside parentheses, brackets, and braces.
"""

from __future__ import annotations

from typing import NoReturn

from lupaxa.lupe.errors import LupeError
from lupaxa.lupe.source import SourceFile
from lupaxa.lupe.tokens import KEYWORDS, Token, TokenKind

_ESCAPES: dict[str, str] = {
    "n": "\n",
    "t": "\t",
    "r": "\r",
    "\\": "\\",
    '"': '"',
    "'": "'",
}


class Lexer:
    """Scan source text into tokens."""

    def __init__(self, source: SourceFile) -> None:
        """Prepare to scan ``source``."""
        self.source = source
        self.text = source.text
        self.length = len(source.text)
        self.index = 0
        self.line = 1
        self.column = 1
        self.depth = 0
        self.tokens: list[Token] = []

    def scan(self) -> list[Token]:
        """Return every token, ending with EOF."""
        while not self._at_end():
            self._skip_spaces_and_comments()
            if self._at_end():
                break
            self._scan_token()
        self.tokens.append(Token(TokenKind.EOF, "", self.line, self.column))
        return self.tokens

    def _scan_token(self) -> None:
        char = self._peek()
        if char == "\n":
            self._newline()
            return
        if char in {'"', "'"}:
            self._string()
            return
        if char.isascii() and char.isdigit():
            self._number()
            return
        if char.isascii() and (char.isalpha() or char == "_"):
            self._identifier()
            return
        operator = self._match_operator()
        if operator is None:
            self._fail(f"Unexpected character {char!r}")
            return
        kind, width = operator
        start_line, start_column = self.line, self.column
        lexeme = self.text[self.index : self.index + width]
        self._advance(width)
        self._adjust_depth(kind)
        self.tokens.append(Token(kind, lexeme, start_line, start_column))

    def _newline(self) -> None:
        start_line, start_column = self.line, self.column
        self._advance()
        if self.depth > 0:
            return
        while not self._at_end():
            self._skip_spaces_and_comments()
            if self._peek() != "\n":
                break
            self._advance()
        self.tokens.append(Token(TokenKind.NEWLINE, "\\n", start_line, start_column))

    def _string(self) -> None:
        quote = self._peek()
        start_line, start_column = self.line, self.column
        start_index = self.index
        self._advance()
        pieces: list[str] = []
        while not self._at_end() and self._peek() != quote:
            if self._peek() == "\n":
                self._fail("Unterminated string", line=start_line, column=start_column)
            if self._peek() == "\\":
                self._advance()
                if self._at_end() or self._peek() == "\n":
                    self._fail("Unterminated string", line=start_line, column=start_column)
                escape = self._advance()
                mapped = _ESCAPES.get(escape)
                if mapped is None:
                    self._fail(f"Unknown escape sequence '\\{escape}'", line=self.line, column=self.column - 1)
                pieces.append(mapped)
                continue
            pieces.append(self._advance())
        if self._at_end():
            self._fail("Unterminated string", line=start_line, column=start_column)
        self._advance()
        lexeme = self.text[start_index : self.index]
        self.tokens.append(Token(TokenKind.STRING, lexeme, start_line, start_column, "".join(pieces)))

    def _number(self) -> None:
        start_line, start_column = self.line, self.column
        start_index = self.index
        while self._peek().isascii() and self._peek().isdigit():
            self._advance()
        is_float = False
        if self._peek() == "." and self._peek(1).isascii() and self._peek(1).isdigit():
            is_float = True
            self._advance()
            while self._peek().isascii() and self._peek().isdigit():
                self._advance()
        lexeme = self.text[start_index : self.index]
        if is_float:
            literal: object = float(lexeme)
            kind = TokenKind.FLOAT
        else:
            literal = int(lexeme)
            kind = TokenKind.INTEGER
        self.tokens.append(Token(kind, lexeme, start_line, start_column, literal))

    def _identifier(self) -> None:
        start_line, start_column = self.line, self.column
        start_index = self.index
        while True:
            char = self._peek()
            if not char.isascii() or not (char.isalnum() or char == "_"):
                break
            self._advance()
        lexeme = self.text[start_index : self.index]
        kind = KEYWORDS.get(lexeme, TokenKind.IDENTIFIER)
        literal: object = None
        if kind is TokenKind.TRUE:
            literal = True
        elif kind is TokenKind.FALSE:
            literal = False
        self.tokens.append(Token(kind, lexeme, start_line, start_column, literal))

    def _match_operator(self) -> tuple[TokenKind, int] | None:
        char = self._peek()
        nxt = self._peek(1)
        third = self._peek(2)
        three = {
            ("*", "*", "="): (TokenKind.STAR_STAR_EQUAL, 3),
            ("/", "/", "="): (TokenKind.SLASH_SLASH_EQUAL, 3),
        }
        matched = three.get((char, nxt, third))
        if matched is not None:
            return matched
        pairs = {
            ("*", "*"): (TokenKind.STAR_STAR, 2),
            ("/", "/"): (TokenKind.SLASH_SLASH, 2),
            ("=", "="): (TokenKind.EQUAL_EQUAL, 2),
            ("!", "="): (TokenKind.BANG_EQUAL, 2),
            (">", "="): (TokenKind.GREATER_EQUAL, 2),
            ("<", "="): (TokenKind.LESS_EQUAL, 2),
            ("+", "="): (TokenKind.PLUS_EQUAL, 2),
            ("-", "="): (TokenKind.MINUS_EQUAL, 2),
            ("*", "="): (TokenKind.STAR_EQUAL, 2),
            ("/", "="): (TokenKind.SLASH_EQUAL, 2),
            ("%", "="): (TokenKind.PERCENT_EQUAL, 2),
        }
        paired = pairs.get((char, nxt))
        if paired is not None:
            return paired
        singles = {
            "+": TokenKind.PLUS,
            "-": TokenKind.MINUS,
            "*": TokenKind.STAR,
            "/": TokenKind.SLASH,
            "%": TokenKind.PERCENT,
            "=": TokenKind.EQUAL,
            ">": TokenKind.GREATER,
            "<": TokenKind.LESS,
            "(": TokenKind.LPAREN,
            ")": TokenKind.RPAREN,
            "[": TokenKind.LBRACKET,
            "]": TokenKind.RBRACKET,
            "{": TokenKind.LBRACE,
            "}": TokenKind.RBRACE,
            ",": TokenKind.COMMA,
            ":": TokenKind.COLON,
            ".": TokenKind.DOT,
        }
        kind = singles.get(char)
        if kind is None:
            return None
        return kind, 1

    def _adjust_depth(self, kind: TokenKind) -> None:
        if kind in {TokenKind.LPAREN, TokenKind.LBRACKET, TokenKind.LBRACE}:
            self.depth += 1
        elif kind in {TokenKind.RPAREN, TokenKind.RBRACKET, TokenKind.RBRACE} and self.depth > 0:
            self.depth -= 1

    def _skip_spaces_and_comments(self) -> None:
        while not self._at_end():
            char = self._peek()
            if char in {" ", "\t"}:
                self._advance()
                continue
            if char == "#":
                while not self._at_end() and self._peek() != "\n":
                    self._advance()
                continue
            break

    def _peek(self, offset: int = 0) -> str:
        position = self.index + offset
        if position >= self.length:
            return ""
        return self.text[position]

    def _advance(self, count: int = 1) -> str:
        last = ""
        for _ in range(count):
            if self._at_end():
                break
            last = self.text[self.index]
            self.index += 1
            if last == "\n":
                self.line += 1
                self.column = 1
            else:
                self.column += 1
        return last

    def _at_end(self) -> bool:
        return self.index >= self.length

    def _fail(self, message: str, *, line: int | None = None, column: int | None = None) -> NoReturn:
        error_line = self.line if line is None else line
        error_column = self.column if column is None else column
        raise LupeError(
            "LexicalError",
            message,
            filename=self.source.filename,
            line=error_line,
            column=error_column,
            source_line=self.source.line_text(error_line),
        )


def tokenize(source: SourceFile) -> list[Token]:
    """Scan ``source`` and return its tokens."""
    return Lexer(source).scan()
