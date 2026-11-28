"""Abstract syntax tree for Lupe.

Parentheses are not stored. They only control how the parser builds the tree.
"""

from __future__ import annotations

from dataclasses import dataclass

from lupaxa.lupe.tokens import TokenKind


@dataclass
class Node:
    """A syntax node with the position of its first token."""

    line: int
    column: int


@dataclass
class Identifier(Node):
    """A name used as a value or an assignment target."""

    name: str


@dataclass
class Literal(Node):
    """A number, string, boolean, or null literal."""

    value: object


@dataclass
class ListExpr(Node):
    """A list literal."""

    elements: list[Expr]


@dataclass
class DictExpr(Node):
    """A dictionary literal. Keys are expressions and must evaluate to strings."""

    pairs: list[tuple[Expr, Expr]]


@dataclass
class Unary(Node):
    """A prefix operator: ``not``, unary ``+``, or unary ``-``."""

    operator: TokenKind
    operand: Expr


@dataclass
class Binary(Node):
    """A binary operator, including comparisons and arithmetic."""

    operator: TokenKind
    left: Expr
    right: Expr


@dataclass
class Logical(Node):
    """``and`` or ``or``, evaluated with short-circuit rules."""

    operator: TokenKind
    left: Expr
    right: Expr


@dataclass
class IndexExpr(Node):
    """Index into a list or dictionary."""

    object: Expr
    index: Expr


@dataclass
class MemberExpr(Node):
    """Attribute access on a module, such as ``maths.add``."""

    object: Expr
    name: str


@dataclass
class CallExpr(Node):
    """A function or built-in call."""

    callee: Expr
    arguments: list[Expr]


Expr = Identifier | Literal | ListExpr | DictExpr | Unary | Binary | Logical | IndexExpr | MemberExpr | CallExpr


@dataclass
class LetStmt(Node):
    """A ``let`` declaration. ``value`` is None when the variable starts as null."""

    name: str
    value: Expr | None


@dataclass
class ConstStmt(Node):
    """A ``const`` declaration. The value is required."""

    name: str
    value: Expr


@dataclass
class AssignStmt(Node):
    """Assignment or compound assignment to a name or index."""

    target: Identifier | IndexExpr
    operator: TokenKind
    value: Expr


@dataclass
class PrintStmt(Node):
    """A ``print`` statement."""

    values: list[Expr]


@dataclass
class IfBranch:
    """One ``if`` or ``elseif`` condition and its body."""

    condition: Expr
    body: list[Stmt]


@dataclass
class IfStmt(Node):
    """An ``if`` / ``elseif`` / ``else`` statement."""

    branches: list[IfBranch]
    else_body: list[Stmt] | None


@dataclass
class WhileStmt(Node):
    """A ``while`` loop."""

    condition: Expr
    body: list[Stmt]


@dataclass
class ForStmt(Node):
    """A numeric ``for`` loop. ``step`` is None when the source omits it."""

    name: str
    start: Expr
    end: Expr
    step: Expr | None
    body: list[Stmt]


@dataclass
class ForInStmt(Node):
    """A ``for ... in`` loop."""

    name: str
    collection: Expr
    body: list[Stmt]


@dataclass
class FunctionStmt(Node):
    """A top-level function declaration."""

    name: str
    params: list[str]
    body: list[Stmt]


@dataclass
class ReturnStmt(Node):
    """A ``return`` statement. ``value`` is None for a bare return."""

    value: Expr | None


@dataclass
class BreakStmt(Node):
    """A ``break`` statement."""


@dataclass
class ContinueStmt(Node):
    """A ``continue`` statement."""


@dataclass
class ImportStmt(Node):
    """An ``import`` of another ``.lupe`` file."""

    path: str


@dataclass
class ExprStmt(Node):
    """An expression used as a statement."""

    expression: Expr


Stmt = LetStmt | ConstStmt | AssignStmt | PrintStmt | IfStmt | WhileStmt | ForStmt | ForInStmt | FunctionStmt | ReturnStmt | BreakStmt | ContinueStmt | ImportStmt | ExprStmt


@dataclass
class Program:
    """A complete source file or REPL submission."""

    statements: list[Stmt]


def dump_program(program: Program) -> str:
    """Render a program as an indented tree for ``lupe ast``."""
    lines = ["Program"]
    for statement in program.statements:
        lines.extend(_dump(statement, 1))
    return "\n".join(lines)


def _dump(node: object, indent: int) -> list[str]:
    pad = "  " * indent
    if isinstance(node, LetStmt):
        lines = [f"{pad}Let {node.name}"]
        if node.value is not None:
            lines.extend(_dump(node.value, indent + 1))
        else:
            lines.append(f"{pad}  null")
        return lines
    if isinstance(node, ConstStmt):
        return [f"{pad}Const {node.name}", *_dump(node.value, indent + 1)]
    if isinstance(node, AssignStmt):
        lines = [f"{pad}Assign {node.operator.name}"]
        lines.extend(_dump(node.target, indent + 1))
        lines.extend(_dump(node.value, indent + 1))
        return lines
    if isinstance(node, PrintStmt):
        lines = [f"{pad}Print"]
        for value in node.values:
            lines.extend(_dump(value, indent + 1))
        return lines
    if isinstance(node, IfStmt):
        lines = [f"{pad}If"]
        for branch in node.branches:
            lines.append(f"{pad}  Branch")
            lines.extend(_dump(branch.condition, indent + 2))
            lines.extend(_dump_body(branch.body, indent + 2))
        if node.else_body is not None:
            lines.append(f"{pad}  Else")
            lines.extend(_dump_body(node.else_body, indent + 2))
        return lines
    if isinstance(node, WhileStmt):
        lines = [f"{pad}While"]
        lines.extend(_dump(node.condition, indent + 1))
        lines.extend(_dump_body(node.body, indent + 1))
        return lines
    if isinstance(node, ForStmt):
        lines = [f"{pad}For {node.name}"]
        lines.extend(_dump(node.start, indent + 1))
        lines.extend(_dump(node.end, indent + 1))
        if node.step is not None:
            lines.extend(_dump(node.step, indent + 1))
        lines.extend(_dump_body(node.body, indent + 1))
        return lines
    if isinstance(node, ForInStmt):
        lines = [f"{pad}ForIn {node.name}"]
        lines.extend(_dump(node.collection, indent + 1))
        lines.extend(_dump_body(node.body, indent + 1))
        return lines
    if isinstance(node, FunctionStmt):
        params = ", ".join(node.params)
        lines = [f"{pad}Function {node.name}({params})"]
        lines.extend(_dump_body(node.body, indent + 1))
        return lines
    if isinstance(node, ReturnStmt):
        lines = [f"{pad}Return"]
        if node.value is not None:
            lines.extend(_dump(node.value, indent + 1))
        return lines
    if isinstance(node, BreakStmt):
        return [f"{pad}Break"]
    if isinstance(node, ContinueStmt):
        return [f"{pad}Continue"]
    if isinstance(node, ImportStmt):
        return [f"{pad}Import {node.path!r}"]
    if isinstance(node, ExprStmt):
        return [f"{pad}Expression", *_dump(node.expression, indent + 1)]
    if isinstance(node, Identifier):
        return [f"{pad}Identifier {node.name}"]
    if isinstance(node, Literal):
        return [f"{pad}Literal {node.value!r}"]
    if isinstance(node, ListExpr):
        lines = [f"{pad}List"]
        for element in node.elements:
            lines.extend(_dump(element, indent + 1))
        return lines
    if isinstance(node, DictExpr):
        lines = [f"{pad}Dictionary"]
        for key, value in node.pairs:
            lines.append(f"{pad}  Pair")
            lines.extend(_dump(key, indent + 2))
            lines.extend(_dump(value, indent + 2))
        return lines
    if isinstance(node, Unary):
        return [f"{pad}Unary {node.operator.name}", *_dump(node.operand, indent + 1)]
    if isinstance(node, Binary):
        return [f"{pad}Binary {node.operator.name}", *_dump(node.left, indent + 1), *_dump(node.right, indent + 1)]
    if isinstance(node, Logical):
        return [f"{pad}Logical {node.operator.name}", *_dump(node.left, indent + 1), *_dump(node.right, indent + 1)]
    if isinstance(node, IndexExpr):
        return [f"{pad}Index", *_dump(node.object, indent + 1), *_dump(node.index, indent + 1)]
    if isinstance(node, MemberExpr):
        return [f"{pad}Member {node.name}", *_dump(node.object, indent + 1)]
    if isinstance(node, CallExpr):
        lines = [f"{pad}Call"]
        lines.extend(_dump(node.callee, indent + 1))
        for argument in node.arguments:
            lines.extend(_dump(argument, indent + 1))
        return lines
    return [f"{pad}{type(node).__name__}"]


def _dump_body(statements: list[Stmt], indent: int) -> list[str]:
    pad = "  " * indent
    if not statements:
        return [f"{pad}(empty)"]
    lines: list[str] = []
    for statement in statements:
        lines.extend(_dump(statement, indent))
    return lines
