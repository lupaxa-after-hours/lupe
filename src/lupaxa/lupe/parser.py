"""Recursive-descent parser for Lupe.

The grammar is documented in the language reference. Comparison operators do
not chain. Exponentiation is right-associative. Other binary operators are
left-associative.
"""

from __future__ import annotations

from typing import NoReturn

from lupaxa.lupe.ast import (
    AssignStmt,
    Binary,
    BreakStmt,
    CallExpr,
    ConstStmt,
    ContinueStmt,
    DictExpr,
    Expr,
    ExprStmt,
    ForInStmt,
    ForStmt,
    FunctionStmt,
    Identifier,
    IfBranch,
    IfStmt,
    ImportStmt,
    IndexExpr,
    LetStmt,
    ListExpr,
    Literal,
    Logical,
    MemberExpr,
    PrintStmt,
    Program,
    ReturnStmt,
    Stmt,
    Unary,
    WhileStmt,
)
from lupaxa.lupe.errors import LupeError
from lupaxa.lupe.source import SourceFile
from lupaxa.lupe.tokens import ASSIGN_OPERATORS, COMPARISON_OPERATORS, Token, TokenKind

_BLOCK_ENDS = frozenset({TokenKind.END, TokenKind.ELSE, TokenKind.ELSEIF, TokenKind.EOF})


class Parser:
    """Parse a token stream into a program."""

    def __init__(self, tokens: list[Token], source: SourceFile) -> None:
        """Prepare to parse ``tokens`` from ``source``."""
        self.tokens = tokens
        self.source = source
        self.index = 0
        self.loop_depth = 0
        self.function_depth = 0

    def parse_program(self) -> Program:
        """Parse a whole file or REPL submission."""
        self._skip_newlines()
        statements: list[Stmt] = []
        while not self._check(TokenKind.EOF):
            statements.append(self._statement(top_level=True))
            if self._check(TokenKind.EOF):
                break
            if not self._match(TokenKind.NEWLINE):
                self._error("Expected a line break after the statement")
            self._skip_newlines()
        return Program(statements)

    def _block(self) -> list[Stmt]:
        self._skip_newlines()
        statements: list[Stmt] = []
        while not self._check_any(_BLOCK_ENDS):
            statements.append(self._statement(top_level=False))
            if self._check_any(_BLOCK_ENDS):
                break
            if not self._match(TokenKind.NEWLINE):
                self._error("Expected a line break after the statement")
            self._skip_newlines()
        if self._check(TokenKind.EOF):
            self._error("Expected 'end' before the end of the file")
        return statements

    def _statement(self, *, top_level: bool) -> Stmt:
        if self._check(TokenKind.LET):
            return self._let_statement()
        if self._check(TokenKind.CONST):
            return self._const_statement()
        if self._check(TokenKind.PRINT):
            return self._print_statement()
        if self._check(TokenKind.IF):
            return self._if_statement()
        if self._check(TokenKind.WHILE):
            return self._while_statement()
        if self._check(TokenKind.FOR):
            return self._for_statement()
        if self._check(TokenKind.FUNCTION):
            return self._function_statement(top_level=top_level)
        if self._check(TokenKind.RETURN):
            return self._return_statement()
        if self._check(TokenKind.BREAK):
            return self._break_statement()
        if self._check(TokenKind.CONTINUE):
            return self._continue_statement()
        if self._check(TokenKind.IMPORT):
            return self._import_statement(top_level=top_level)
        return self._assignment_or_expression()

    def _let_statement(self) -> LetStmt:
        start = self._advance()
        name = self._consume(TokenKind.IDENTIFIER, "Expected a variable name")
        value: Expr | None = None
        if self._match(TokenKind.EQUAL):
            value = self._expression()
        return LetStmt(start.line, start.column, name.lexeme, value)

    def _const_statement(self) -> ConstStmt:
        start = self._advance()
        name = self._consume(TokenKind.IDENTIFIER, "Expected a constant name")
        self._consume(TokenKind.EQUAL, "Constants must be initialised")
        return ConstStmt(start.line, start.column, name.lexeme, self._expression())

    def _print_statement(self) -> PrintStmt:
        start = self._advance()
        values: list[Expr] = []
        if self._at_expression():
            values.append(self._expression())
            while self._match(TokenKind.COMMA):
                values.append(self._expression())
        return PrintStmt(start.line, start.column, values)

    def _if_statement(self) -> IfStmt:
        start = self._advance()
        branches = [self._condition_branch()]
        while self._match(TokenKind.ELSEIF):
            branches.append(self._condition_branch())
        else_body: list[Stmt] | None = None
        if self._match(TokenKind.ELSE):
            self._expect_newline()
            else_body = self._block()
        self._consume(TokenKind.END, "Expected 'end' to close 'if'")
        return IfStmt(start.line, start.column, branches, else_body)

    def _condition_branch(self) -> IfBranch:
        condition = self._expression()
        self._expect_newline()
        return IfBranch(condition, self._block())

    def _while_statement(self) -> WhileStmt:
        start = self._advance()
        condition = self._expression()
        self._expect_newline()
        self.loop_depth += 1
        body = self._block()
        self.loop_depth -= 1
        self._consume(TokenKind.END, "Expected 'end' to close 'while'")
        return WhileStmt(start.line, start.column, condition, body)

    def _for_statement(self) -> ForStmt | ForInStmt:
        start = self._advance()
        name = self._consume(TokenKind.IDENTIFIER, "Expected a loop variable name")
        if self._match(TokenKind.EQUAL):
            start_expr = self._expression()
            self._consume(TokenKind.TO, "Expected 'to' in a numeric for loop")
            end_expr = self._expression()
            step: Expr | None = None
            if self._match(TokenKind.STEP):
                step = self._expression()
            self._expect_newline()
            self.loop_depth += 1
            body = self._block()
            self.loop_depth -= 1
            self._consume(TokenKind.END, "Expected 'end' to close 'for'")
            return ForStmt(start.line, start.column, name.lexeme, start_expr, end_expr, step, body)
        if self._match(TokenKind.IN):
            collection = self._expression()
            self._expect_newline()
            self.loop_depth += 1
            body = self._block()
            self.loop_depth -= 1
            self._consume(TokenKind.END, "Expected 'end' to close 'for'")
            return ForInStmt(start.line, start.column, name.lexeme, collection, body)
        self._error("Expected '=' or 'in' after the loop variable")
        raise AssertionError

    def _function_statement(self, *, top_level: bool) -> FunctionStmt:
        start = self._advance()
        if not top_level:
            self._error("Functions can only be declared at the top level", token=start)
        name = self._consume(TokenKind.IDENTIFIER, "Expected a function name")
        self._consume(TokenKind.LPAREN, "Expected '(' after the function name")
        params: list[str] = []
        if not self._check(TokenKind.RPAREN):
            params.append(self._consume(TokenKind.IDENTIFIER, "Expected a parameter name").lexeme)
            while self._match(TokenKind.COMMA):
                if self._check(TokenKind.RPAREN):
                    break
                param = self._consume(TokenKind.IDENTIFIER, "Expected a parameter name").lexeme
                if param in params:
                    self._error(f"Duplicate parameter '{param}'")
                params.append(param)
        self._consume(TokenKind.RPAREN, "Expected ')' after the parameter list")
        self._expect_newline()
        self.function_depth += 1
        body = self._block()
        self.function_depth -= 1
        self._consume(TokenKind.END, "Expected 'end' to close 'function'")
        return FunctionStmt(start.line, start.column, name.lexeme, params, body)

    def _return_statement(self) -> ReturnStmt:
        start = self._advance()
        if self.function_depth == 0:
            self._error("'return' is only allowed inside a function", token=start)
        value: Expr | None = None
        if self._at_expression():
            value = self._expression()
        return ReturnStmt(start.line, start.column, value)

    def _break_statement(self) -> BreakStmt:
        start = self._advance()
        if self.loop_depth == 0:
            self._error("'break' is only allowed inside a loop", token=start)
        return BreakStmt(start.line, start.column)

    def _continue_statement(self) -> ContinueStmt:
        start = self._advance()
        if self.loop_depth == 0:
            self._error("'continue' is only allowed inside a loop", token=start)
        return ContinueStmt(start.line, start.column)

    def _import_statement(self, *, top_level: bool) -> ImportStmt:
        start = self._advance()
        if not top_level:
            self._error("'import' is only allowed at the top level", token=start)
        if not self._check(TokenKind.STRING):
            self._error("Expected a string literal after 'import'")
        path = self._advance()
        if not isinstance(path.literal, str):
            self._error("Expected a string literal after 'import'", token=path)
        return ImportStmt(start.line, start.column, path.literal)

    def _assignment_or_expression(self) -> Stmt:
        expr = self._expression()
        if self._check_any(ASSIGN_OPERATORS):
            operator = self._advance()
            if isinstance(expr, (Identifier, IndexExpr)):
                value = self._expression()
                return AssignStmt(expr.line, expr.column, expr, operator.kind, value)
            self._error("Invalid assignment target", token=operator)
        return ExprStmt(expr.line, expr.column, expr)

    def _expression(self) -> Expr:
        return self._or()

    def _or(self) -> Expr:
        expr = self._and()
        while self._match(TokenKind.OR):
            operator = self._previous()
            right = self._and()
            expr = Logical(operator.line, operator.column, TokenKind.OR, expr, right)
        return expr

    def _and(self) -> Expr:
        expr = self._not()
        while self._match(TokenKind.AND):
            operator = self._previous()
            right = self._not()
            expr = Logical(operator.line, operator.column, TokenKind.AND, expr, right)
        return expr

    def _not(self) -> Expr:
        if self._match(TokenKind.NOT):
            operator = self._previous()
            operand = self._not()
            return Unary(operator.line, operator.column, TokenKind.NOT, operand)
        return self._comparison()

    def _comparison(self) -> Expr:
        expr = self._term()
        if self._check_any(COMPARISON_OPERATORS):
            operator = self._advance()
            right = self._term()
            if self._check_any(COMPARISON_OPERATORS):
                self._error("Comparison chaining is not supported")
            return Binary(operator.line, operator.column, operator.kind, expr, right)
        return expr

    def _term(self) -> Expr:
        expr = self._factor()
        while self._match(TokenKind.PLUS, TokenKind.MINUS):
            operator = self._previous()
            right = self._factor()
            expr = Binary(operator.line, operator.column, operator.kind, expr, right)
        return expr

    def _factor(self) -> Expr:
        expr = self._unary()
        while self._match(TokenKind.STAR, TokenKind.SLASH, TokenKind.SLASH_SLASH, TokenKind.PERCENT):
            operator = self._previous()
            right = self._unary()
            expr = Binary(operator.line, operator.column, operator.kind, expr, right)
        return expr

    def _unary(self) -> Expr:
        if self._match(TokenKind.PLUS, TokenKind.MINUS):
            operator = self._previous()
            operand = self._unary()
            return Unary(operator.line, operator.column, operator.kind, operand)
        return self._power()

    def _power(self) -> Expr:
        expr = self._postfix()
        if self._match(TokenKind.STAR_STAR):
            operator = self._previous()
            right = self._unary()
            return Binary(operator.line, operator.column, TokenKind.STAR_STAR, expr, right)
        return expr

    def _postfix(self) -> Expr:
        expr = self._primary()
        while True:
            if self._match(TokenKind.LPAREN):
                opener = self._previous()
                arguments = self._arguments()
                self._consume(TokenKind.RPAREN, "Expected ')' after the argument list")
                expr = CallExpr(opener.line, opener.column, expr, arguments)
                continue
            if self._match(TokenKind.LBRACKET):
                opener = self._previous()
                index = self._expression()
                self._consume(TokenKind.RBRACKET, "Expected ']' after the index")
                expr = IndexExpr(opener.line, opener.column, expr, index)
                continue
            if self._match(TokenKind.DOT):
                dot = self._previous()
                name = self._consume(TokenKind.IDENTIFIER, "Expected a name after '.'")
                expr = MemberExpr(dot.line, dot.column, expr, name.lexeme)
                continue
            break
        return expr

    def _arguments(self) -> list[Expr]:
        arguments: list[Expr] = []
        if self._check(TokenKind.RPAREN):
            return arguments
        arguments.append(self._expression())
        while self._match(TokenKind.COMMA):
            if self._check(TokenKind.RPAREN):
                break
            arguments.append(self._expression())
        return arguments

    def _primary(self) -> Expr:
        if self._match(TokenKind.INTEGER, TokenKind.FLOAT, TokenKind.STRING, TokenKind.TRUE, TokenKind.FALSE):
            token = self._previous()
            return Literal(token.line, token.column, token.literal)
        if self._match(TokenKind.NULL):
            token = self._previous()
            return Literal(token.line, token.column, None)
        if self._match(TokenKind.IDENTIFIER):
            token = self._previous()
            return Identifier(token.line, token.column, token.lexeme)
        if self._match(TokenKind.LPAREN):
            expr = self._expression()
            self._consume(TokenKind.RPAREN, "Expected ')' after the expression")
            return expr
        if self._match(TokenKind.LBRACKET):
            opener = self._previous()
            return self._list_literal(opener)
        if self._match(TokenKind.LBRACE):
            opener = self._previous()
            return self._dict_literal(opener)
        self._error("Expected an expression")
        raise AssertionError

    def _list_literal(self, opener: Token) -> ListExpr:
        elements: list[Expr] = []
        if not self._check(TokenKind.RBRACKET):
            elements.append(self._expression())
            while self._match(TokenKind.COMMA):
                if self._check(TokenKind.RBRACKET):
                    break
                elements.append(self._expression())
        self._consume(TokenKind.RBRACKET, "Expected ']' after the list")
        return ListExpr(opener.line, opener.column, elements)

    def _dict_literal(self, opener: Token) -> DictExpr:
        pairs: list[tuple[Expr, Expr]] = []
        if not self._check(TokenKind.RBRACE):
            pairs.append(self._dict_pair())
            while self._match(TokenKind.COMMA):
                if self._check(TokenKind.RBRACE):
                    break
                pairs.append(self._dict_pair())
        self._consume(TokenKind.RBRACE, "Expected '}' after the dictionary")
        return DictExpr(opener.line, opener.column, pairs)

    def _dict_pair(self) -> tuple[Expr, Expr]:
        key = self._expression()
        self._consume(TokenKind.COLON, "Expected ':' after the dictionary key")
        return key, self._expression()

    def _at_expression(self) -> bool:
        return self._check_any(
            frozenset(
                {
                    TokenKind.INTEGER,
                    TokenKind.FLOAT,
                    TokenKind.STRING,
                    TokenKind.IDENTIFIER,
                    TokenKind.TRUE,
                    TokenKind.FALSE,
                    TokenKind.NULL,
                    TokenKind.LPAREN,
                    TokenKind.LBRACKET,
                    TokenKind.LBRACE,
                    TokenKind.PLUS,
                    TokenKind.MINUS,
                    TokenKind.NOT,
                }
            )
        )

    def _expect_newline(self) -> None:
        if not self._match(TokenKind.NEWLINE):
            self._error("Expected a line break")
        self._skip_newlines()

    def _skip_newlines(self) -> None:
        while self._match(TokenKind.NEWLINE):
            continue

    def _match(self, *kinds: TokenKind) -> bool:
        if self._check_any(frozenset(kinds)):
            self._advance()
            return True
        return False

    def _consume(self, kind: TokenKind, message: str) -> Token:
        if self._check(kind):
            return self._advance()
        self._error(message)
        raise AssertionError

    def _check(self, kind: TokenKind) -> bool:
        return self._current().kind is kind

    def _check_any(self, kinds: frozenset[TokenKind]) -> bool:
        return self._current().kind in kinds

    def _advance(self) -> Token:
        token = self._current()
        if token.kind is not TokenKind.EOF:
            self.index += 1
        return token

    def _previous(self) -> Token:
        return self.tokens[self.index - 1]

    def _current(self) -> Token:
        return self.tokens[self.index]

    def _error(self, message: str, *, token: Token | None = None) -> NoReturn:
        current = self._current() if token is None else token
        incomplete = current.kind is TokenKind.EOF
        raise LupeError(
            "SyntaxError",
            message,
            filename=self.source.filename,
            line=current.line,
            column=current.column,
            source_line=self.source.line_text(current.line),
            incomplete=incomplete,
        )


def parse(tokens: list[Token], source: SourceFile) -> Program:
    """Parse ``tokens`` into a program."""
    return Parser(tokens, source).parse_program()
