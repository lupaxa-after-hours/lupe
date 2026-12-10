"""Tree-walking interpreter for Lupe.

Each module has its own global environment. Function calls get a fresh local
environment whose parent is that module's globals. Blocks do not create scopes.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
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
    IfStmt,
    ImportStmt,
    IndexExpr,
    LetStmt,
    ListExpr,
    Literal,
    Logical,
    MemberExpr,
    Node,
    PrintStmt,
    Program,
    ReturnStmt,
    Stmt,
    Unary,
    WhileStmt,
)
from lupaxa.lupe.builtins import BUILTIN_NAMES, BuiltinContext, CallSite, invoke
from lupaxa.lupe.errors import LupeError, TraceFrame
from lupaxa.lupe.runtime import RECURSION_LIMIT, Runtime
from lupaxa.lupe.source import SourceFile
from lupaxa.lupe.tokens import TokenKind
from lupaxa.lupe.values import format_value, is_int, is_number, type_name, values_equal


class BreakSignal(Exception):
    """Control transfer for ``break``. Not a Lupe error."""


class ContinueSignal(Exception):
    """Control transfer for ``continue``. Not a Lupe error."""


class ReturnSignal(Exception):
    """Control transfer for ``return``. Not a Lupe error."""

    def __init__(self, value: object) -> None:
        """Record the value the function returns."""
        super().__init__("return")
        self.value = value


@dataclass
class Binding:
    """A variable or constant in one environment.

    Attributes
    ----------
    declared_by:
        Identity of the ``let`` or ``const`` statement that created the binding.
        The same statement may run again inside a loop and then updates the value.
        A different statement for the same name is a redeclaration.
    """

    value: object
    constant: bool
    declared_by: int | None = None


@dataclass
class Function:
    """A Lupe function declared in a module."""

    name: str
    params: list[str]
    body: list[Stmt]
    line: int


class Environment:
    """One scope. A function-local environment points at the module globals."""

    def __init__(self, parent: Environment | None = None) -> None:
        """Create an empty scope."""
        self.parent = parent
        self.values: dict[str, Binding] = {}


class Module:
    """An imported Lupe file and the interpreter that executed it."""

    def __init__(self, namespace: str, path: str, interpreter: Interpreter) -> None:
        """Record a loaded module."""
        self.namespace = namespace
        self.path = path
        self.interpreter = interpreter


class Interpreter:
    """Execute a parsed program inside one module environment."""

    def __init__(self, runtime: Runtime, source: SourceFile) -> None:
        """Bind this module to the shared runtime."""
        self.runtime = runtime
        self.source = source
        self.globals = Environment()
        self.env = self.globals
        self.functions: dict[str, Function] = {}
        self.modules: dict[str, Module] = {}

    def execute(self, program: Program, *, repl: bool = False) -> None:
        """Run every statement. In the REPL, print a trailing expression."""
        for index, statement in enumerate(program.statements):
            last = index == len(program.statements) - 1
            if repl and last and isinstance(statement, ExprStmt):
                value = self.evaluate(statement.expression)
                self.runtime.stdout.write(format_value(value) + "\n")
            else:
                self._statement(statement)

    def evaluate(self, expr: Expr) -> object:
        """Evaluate an expression and return its value."""
        if isinstance(expr, Literal):
            return expr.value
        if isinstance(expr, Identifier):
            return self._read_name(expr.name, expr)
        if isinstance(expr, ListExpr):
            return [self.evaluate(element) for element in expr.elements]
        if isinstance(expr, DictExpr):
            result: dict[str, object] = {}
            for key_expr, value_expr in expr.pairs:
                key = self.evaluate(key_expr)
                if not isinstance(key, str):
                    self.fail("TypeError", f"Dictionary key must be a string, got {type_name(key)}", key_expr)
                result[key] = self.evaluate(value_expr)
            return result
        if isinstance(expr, Unary):
            return self._unary(expr)
        if isinstance(expr, Binary):
            return self._binary(expr)
        if isinstance(expr, Logical):
            return self._logical(expr)
        if isinstance(expr, IndexExpr):
            return self._read_index(self.evaluate(expr.object), self.evaluate(expr.index), expr)
        if isinstance(expr, MemberExpr):
            return self._member_value(expr)
        if isinstance(expr, CallExpr):
            return self._call(expr)
        self.fail("RuntimeError", "Unknown expression", expr)
        return None

    def _statement(self, statement: Stmt) -> None:
        if isinstance(statement, LetStmt):
            value = None if statement.value is None else self.evaluate(statement.value)
            self._declare(statement.name, value, constant=False, node=statement)
            return
        if isinstance(statement, ConstStmt):
            self._declare(statement.name, self.evaluate(statement.value), constant=True, node=statement)
            return
        if isinstance(statement, AssignStmt):
            self._assign(statement)
            return
        if isinstance(statement, PrintStmt):
            rendered = [format_value(self.evaluate(value)) for value in statement.values]
            self.runtime.stdout.write(" ".join(rendered) + "\n")
            return
        if isinstance(statement, IfStmt):
            self._if(statement)
            return
        if isinstance(statement, WhileStmt):
            self._while(statement)
            return
        if isinstance(statement, ForStmt):
            self._for_numeric(statement)
            return
        if isinstance(statement, ForInStmt):
            self._for_in(statement)
            return
        if isinstance(statement, FunctionStmt):
            self._declare_function(statement)
            return
        if isinstance(statement, ReturnStmt):
            value = None if statement.value is None else self.evaluate(statement.value)
            raise ReturnSignal(value)
        if isinstance(statement, BreakStmt):
            raise BreakSignal
        if isinstance(statement, ContinueStmt):
            raise ContinueSignal
        if isinstance(statement, ImportStmt):
            self._import(statement)
            return
        if isinstance(statement, ExprStmt):
            self.evaluate(statement.expression)
            return
        self.fail("RuntimeError", "Unknown statement", statement)

    def _if(self, statement: IfStmt) -> None:
        for branch in statement.branches:
            condition = self.evaluate(branch.condition)
            if not isinstance(condition, bool):
                self.fail("TypeError", f"Condition must be a boolean, got {type_name(condition)}", branch.condition)
            if condition:
                self._block(branch.body)
                return
        if statement.else_body is not None:
            self._block(statement.else_body)

    def _while(self, statement: WhileStmt) -> None:
        while True:
            condition = self.evaluate(statement.condition)
            if not isinstance(condition, bool):
                self.fail("TypeError", f"Condition must be a boolean, got {type_name(condition)}", statement.condition)
            if not condition:
                return
            try:
                self._block(statement.body)
            except ContinueSignal:
                continue
            except BreakSignal:
                return

    def _for_numeric(self, statement: ForStmt) -> None:
        start = self._require_int(self.evaluate(statement.start), "for start", statement.start)
        end = self._require_int(self.evaluate(statement.end), "for end", statement.end)
        step = 1 if statement.step is None else self._require_int(self.evaluate(statement.step), "for step", statement.step)
        if step == 0:
            node = statement.step if statement.step is not None else statement
            self.fail("ValueError", "for step cannot be zero", node)
        current = start
        while True:
            if step > 0 and current > end:
                return
            if step < 0 and current < end:
                return
            self._bind_loop_variable(statement.name, current, statement)
            try:
                self._block(statement.body)
            except ContinueSignal:
                pass  # The counter below still advances. continue would skip it.
            except BreakSignal:
                return
            current += step

    def _for_in(self, statement: ForInStmt) -> None:
        collection = self.evaluate(statement.collection)
        if isinstance(collection, list):
            items: list[object] = list(collection)
        elif isinstance(collection, str):
            items = list(collection)
        elif isinstance(collection, dict):
            items = list(collection.keys())
        else:
            self.fail("TypeError", f"Cannot iterate over {type_name(collection)}", statement.collection)
            return
        for item in items:
            self._bind_loop_variable(statement.name, item, statement)
            try:
                self._block(statement.body)
            except ContinueSignal:
                continue
            except BreakSignal:
                return

    def _block(self, statements: list[Stmt]) -> None:
        for statement in statements:
            self._statement(statement)

    def _declare_function(self, statement: FunctionStmt) -> None:
        self._reject_reserved(statement.name, statement)
        if statement.name in self.functions or statement.name in self.globals.values or statement.name in self.modules:
            self.fail("RuntimeError", f"Name '{statement.name}' is already declared", statement)
        for param in statement.params:
            if param in BUILTIN_NAMES:
                self.fail("RuntimeError", f"Cannot use built-in name '{param}' as a parameter", statement)
        self.functions[statement.name] = Function(statement.name, statement.params, statement.body, statement.line)

    def _import(self, statement: ImportStmt) -> None:
        loader = self.runtime.loader
        if loader is None or not hasattr(loader, "load"):
            self.fail("ImportError", "Module loader is not available", statement)
        module = loader.load(statement.path, self.source, statement)  # type: ignore[attr-defined]
        if not isinstance(module, Module):
            self.fail("ImportError", "Module loader returned an unexpected value", statement)
        name = module.namespace
        self._reject_reserved(name, statement)
        if name in self.globals.values or name in self.functions:
            self.fail("RuntimeError", f"Name '{name}' is already declared", statement)
        existing = self.modules.get(name)
        if existing is not None and existing.path != module.path:
            self.fail("ImportError", f"Module name '{name}' is already used by another file", statement)
        self.modules[name] = module

    def _assign(self, statement: AssignStmt) -> None:
        if isinstance(statement.target, Identifier):
            current = self._read_existing(statement.target.name, statement.target) if statement.operator is not TokenKind.EQUAL else None
            rhs = self.evaluate(statement.value)
            if statement.operator is not TokenKind.EQUAL:
                rhs = self._apply_compound(statement.operator, current, rhs, statement)
            self._write_name(statement.target.name, rhs, statement)
            return
        container = self.evaluate(statement.target.object)
        index = self.evaluate(statement.target.index)
        current = None
        if statement.operator is not TokenKind.EQUAL:
            current = self._read_index(container, index, statement.target)
        rhs = self.evaluate(statement.value)
        if statement.operator is not TokenKind.EQUAL:
            rhs = self._apply_compound(statement.operator, current, rhs, statement)
        self._write_index(container, index, rhs, statement.target)

    def _declare(self, name: str, value: object, *, constant: bool, node: Node) -> None:
        self._reject_reserved(name, node)
        if name in self.functions or name in self.modules:
            self.fail("RuntimeError", f"Name '{name}' is already declared in this scope", node)
        existing = self.env.values.get(name)
        if existing is not None:
            if existing.declared_by == id(node) and not existing.constant:
                existing.value = value
                return
            self.fail("RuntimeError", f"Name '{name}' is already declared in this scope", node)
        self.env.values[name] = Binding(value, constant, id(node))

    def _reject_reserved(self, name: str, node: Node) -> None:
        if name in BUILTIN_NAMES:
            self.fail("RuntimeError", f"Cannot redeclare built-in function '{name}'", node)

    def _bind_loop_variable(self, name: str, value: object, node: Node) -> None:
        self._reject_reserved(name, node)
        if name in self.functions or name in self.modules:
            self.fail("RuntimeError", f"Name '{name}' is already declared", node)
        binding = self.env.values.get(name)
        if binding is None:
            self.env.values[name] = Binding(value, False)
            return
        if binding.constant:
            self.fail("RuntimeError", f"Cannot assign to constant '{name}'", node)
        binding.value = value

    def _read_name(self, name: str, node: Node) -> object:
        binding = self.env.values.get(name)
        if binding is not None:
            return binding.value
        if self.env.parent is not None:
            parent = self.env.parent.values.get(name)
            if parent is not None:
                return parent.value
        if name in self.functions:
            self.fail("TypeError", f"Function '{name}' is not a value", node)
        if name in self.modules:
            self.fail("TypeError", f"Module '{name}' is not a value", node)
        if name in BUILTIN_NAMES:
            self.fail("TypeError", f"Built-in function '{name}' is not a value", node)
        self.fail("NameError", f"Unknown name '{name}'", node)
        return None

    def _read_existing(self, name: str, node: Node) -> object:
        binding = self.env.values.get(name)
        if binding is not None:
            return binding.value
        if self.env.parent is not None:
            parent = self.env.parent.values.get(name)
            if parent is not None:
                return parent.value
        self.fail("RuntimeError", f"Variable '{name}' is not declared", node)
        return None

    def _write_name(self, name: str, value: object, node: Node) -> None:
        self._reject_reserved(name, node)
        if name in self.functions or name in self.modules:
            self.fail("RuntimeError", f"Cannot assign to '{name}'", node)
        binding = self.env.values.get(name)
        if binding is not None:
            if binding.constant:
                self.fail("RuntimeError", f"Cannot assign to constant '{name}'", node)
            binding.value = value
            return
        if self.env.parent is not None:
            if name in self.env.parent.values:
                self.fail("RuntimeError", f"Cannot assign to global variable '{name}' from inside a function", node)
            self.fail("RuntimeError", f"Variable '{name}' is not declared", node)
        self.fail("RuntimeError", f"Variable '{name}' is not declared", node)

    def _read_index(self, container: object, index: object, node: Node) -> object:
        if isinstance(container, list):
            position = self._list_index(index, len(container), node)
            return container[position]
        if isinstance(container, dict):
            if not isinstance(index, str):
                self.fail("TypeError", f"Dictionary key must be a string, got {type_name(index)}", node)
            if index not in container:
                self.fail("KeyError", f"Unknown key {index!r}", node)
            return container[index]
        self.fail("TypeError", f"Cannot index {type_name(container)}", node)
        return None

    def _write_index(self, container: object, index: object, value: object, node: Node) -> None:
        if isinstance(container, list):
            position = self._list_index(index, len(container), node)
            container[position] = value
            return
        if isinstance(container, dict):
            if not isinstance(index, str):
                self.fail("TypeError", f"Dictionary key must be a string, got {type_name(index)}", node)
            container[index] = value
            return
        self.fail("TypeError", f"Cannot index {type_name(container)}", node)

    def _list_index(self, index: object, length: int, node: Node) -> int:
        if not is_int(index):
            self.fail("TypeError", f"List index must be an integer, got {type_name(index)}", node)
        if isinstance(index, int) and (index < 0 or index >= length):
            self.fail("IndexError", f"List index {index} is out of range", node)
        if isinstance(index, int):
            return index
        return 0

    def _unary(self, expr: Unary) -> object:
        value = self.evaluate(expr.operand)
        if expr.operator is TokenKind.NOT:
            if not isinstance(value, bool):
                self.fail("TypeError", f"'not' expects a boolean, got {type_name(value)}", expr)
            return not value
        if not is_number(value):
            symbol = "+" if expr.operator is TokenKind.PLUS else "-"
            self.fail("TypeError", f"Unary '{symbol}' expects a number, got {type_name(value)}", expr)
        if expr.operator is TokenKind.PLUS:
            return value
        if isinstance(value, float):
            return -value
        if isinstance(value, int):
            return -value
        return None

    def _logical(self, expr: Logical) -> object:
        left = self.evaluate(expr.left)
        if not isinstance(left, bool):
            self.fail("TypeError", f"'{expr.operator.name.lower()}' expects a boolean, got {type_name(left)}", expr.left)
        if expr.operator is TokenKind.AND and not left:
            return False
        if expr.operator is TokenKind.OR and left:
            return True
        right = self.evaluate(expr.right)
        if not isinstance(right, bool):
            self.fail("TypeError", f"'{expr.operator.name.lower()}' expects a boolean, got {type_name(right)}", expr.right)
        return right

    def _binary(self, expr: Binary) -> object:
        left = self.evaluate(expr.left)
        right = self.evaluate(expr.right)
        op = expr.operator
        if op in {TokenKind.EQUAL_EQUAL, TokenKind.BANG_EQUAL}:
            if type_name(left) == "file" or type_name(right) == "file":
                self.fail("TypeError", f"Cannot compare {type_name(left)} and {type_name(right)}", expr)
            same = values_equal(left, right)
            return same if op is TokenKind.EQUAL_EQUAL else not same
        if op in {TokenKind.GREATER, TokenKind.LESS, TokenKind.GREATER_EQUAL, TokenKind.LESS_EQUAL}:
            return self._compare(op, left, right, expr)
        return self._arith(op, left, right, expr)

    def _compare(self, op: TokenKind, left: object, right: object, node: Node) -> bool:
        if is_number(left) and is_number(right):
            return self._compare_numbers(op, left, right)
        if isinstance(left, str) and isinstance(right, str):
            return self._compare_text(op, left, right)
        return self.fail("TypeError", f"Cannot compare {type_name(left)} and {type_name(right)}", node)

    def _compare_numbers(self, op: TokenKind, left: int | float, right: int | float) -> bool:
        if op is TokenKind.GREATER:
            return left > right
        if op is TokenKind.LESS:
            return left < right
        if op is TokenKind.GREATER_EQUAL:
            return left >= right
        return left <= right

    def _compare_text(self, op: TokenKind, left: str, right: str) -> bool:
        if op is TokenKind.GREATER:
            return left > right
        if op is TokenKind.LESS:
            return left < right
        if op is TokenKind.GREATER_EQUAL:
            return left >= right
        return left <= right

    def _apply_compound(self, op: TokenKind, left: object, right: object, node: Node) -> object:
        mapping = {
            TokenKind.PLUS_EQUAL: TokenKind.PLUS,
            TokenKind.MINUS_EQUAL: TokenKind.MINUS,
            TokenKind.STAR_EQUAL: TokenKind.STAR,
            TokenKind.SLASH_EQUAL: TokenKind.SLASH,
            TokenKind.SLASH_SLASH_EQUAL: TokenKind.SLASH_SLASH,
            TokenKind.PERCENT_EQUAL: TokenKind.PERCENT,
            TokenKind.STAR_STAR_EQUAL: TokenKind.STAR_STAR,
        }
        return self._arith(mapping[op], left, right, node)

    def _arith(self, op: TokenKind, left: object, right: object, node: Node) -> object:
        if op is TokenKind.PLUS and isinstance(left, str) and isinstance(right, str):
            return left + right
        if op is TokenKind.PLUS and (isinstance(left, str) or isinstance(right, str)):
            self.fail("TypeError", f"Cannot add {type_name(left)} and {type_name(right)}", node)
        if not is_number(left) or not is_number(right):
            self.fail("TypeError", f"Cannot {self._op_name(op)} {type_name(left)} and {type_name(right)}", node)
        if not isinstance(left, (int, float)) or not isinstance(right, (int, float)):
            return None
        if op is TokenKind.PLUS:
            return left + right
        if op is TokenKind.MINUS:
            return left - right
        if op is TokenKind.STAR:
            return left * right
        if op is TokenKind.SLASH:
            if right == 0:
                self.fail("ArithmeticError", "Division by zero", node)
            return left / right
        if op is TokenKind.SLASH_SLASH:
            if right == 0:
                self.fail("ArithmeticError", "Division by zero", node)
            return left // right
        if op is TokenKind.PERCENT:
            if right == 0:
                self.fail("ArithmeticError", "Division by zero", node)
            return left % right
        if op is TokenKind.STAR_STAR:
            return self._power(left, right, node)
        self.fail("RuntimeError", "Unknown operator", node)
        return None

    def _power(self, left: int | float, right: int | float, node: Node) -> object:
        try:
            result = left**right
        except ZeroDivisionError:
            self.fail("ArithmeticError", "Division by zero", node)
        except OverflowError:
            self.fail("ArithmeticError", "Numeric result is too large", node)
        if isinstance(result, complex) or (isinstance(result, float) and (math.isnan(result) or math.isinf(result))):
            self.fail("ArithmeticError", "Exponentiation result is not a real number", node)
        return result

    def _op_name(self, op: TokenKind) -> str:
        names = {
            TokenKind.PLUS: "add",
            TokenKind.MINUS: "subtract",
            TokenKind.STAR: "multiply",
            TokenKind.SLASH: "divide",
            TokenKind.SLASH_SLASH: "floor-divide",
            TokenKind.PERCENT: "modulo",
            TokenKind.STAR_STAR: "exponentiate",
        }
        return names.get(op, "apply")

    def _call(self, expr: CallExpr) -> object:
        arguments = [self.evaluate(argument) for argument in expr.arguments]
        if isinstance(expr.callee, Identifier):
            return self._call_name(expr.callee.name, arguments, expr)
        if isinstance(expr.callee, MemberExpr):
            return self._call_member(expr.callee, arguments, expr)
        self.fail("TypeError", "Only functions can be called", expr)
        return None

    def _call_name(self, name: str, arguments: list[object], node: Node) -> object:
        if name in BUILTIN_NAMES:
            return self._call_builtin(name, arguments, node)
        function = self.functions.get(name)
        if function is None:
            self.fail("NameError", f"Unknown function '{name}'", node)
        return self._call_function(function, arguments, node, self.source.filename)

    def _call_member(self, member: MemberExpr, arguments: list[object], node: Node) -> object:
        if not isinstance(member.object, Identifier):
            self.fail("TypeError", "Module access must use a module name", member)
        module = self.modules.get(member.object.name)
        if module is None:
            self.fail("NameError", f"Unknown module '{member.object.name}'", member.object)
            return None
        function = module.interpreter.functions.get(member.name)
        if function is None:
            self.fail("NameError", f"Module '{member.object.name}' has no function '{member.name}'", member)
        return module.interpreter._call_function(function, arguments, node, self.source.filename)

    def _call_builtin(self, name: str, arguments: list[object], node: Node) -> object:
        context = BuiltinContext(
            site=CallSite(
                filename=self.source.filename,
                line=node.line,
                column=node.column,
                source_line=self.source.line_text(node.line),
                trace=list(self.runtime.trace),
            ),
            stdin=self.runtime.stdin,
            stdout=self.runtime.stdout,
            args=self.runtime.args,
            files=self.runtime.files,
        )
        return invoke(name, arguments, context)

    def _call_function(self, function: Function, arguments: list[object], node: Node, caller_filename: str) -> object:
        if len(arguments) != len(function.params):
            self.fail(
                "ArgumentError",
                f"{function.name}() expects {len(function.params)} argument(s), got {len(arguments)}",
                node,
            )
        if self.runtime.depth >= RECURSION_LIMIT:
            self.fail("RuntimeError", f"Recursion limit of {RECURSION_LIMIT} exceeded", node)
        self.runtime.depth += 1
        self.runtime.trace.append(TraceFrame(function.name, caller_filename, node.line))
        local = Environment(self.globals)
        previous = self.env
        self.env = local
        try:
            for param, argument in zip(function.params, arguments, strict=True):
                local.values[param] = Binding(argument, False)
            for statement in function.body:
                self._statement(statement)
            return None
        except ReturnSignal as signal:
            return signal.value
        finally:
            self.env = previous
            self.runtime.depth -= 1
            self.runtime.trace.pop()

    def _member_value(self, expr: MemberExpr) -> object:
        if not isinstance(expr.object, Identifier):
            self.fail("TypeError", "Module access must use a module name", expr)
        module = self.modules.get(expr.object.name)
        if module is None:
            self.fail("NameError", f"Unknown module '{expr.object.name}'", expr.object)
            return None
        if expr.name in module.interpreter.functions:
            self.fail("TypeError", f"Function '{expr.object.name}.{expr.name}' is not a value", expr)
        binding = module.interpreter.globals.values.get(expr.name)
        if binding is None:
            self.fail("NameError", f"Module '{expr.object.name}' has no name '{expr.name}'", expr)
            return None
        return binding.value

    def _require_int(self, value: object, label: str, node: Node) -> int:
        if not is_int(value):
            self.fail("TypeError", f"{label} must be an integer, got {type_name(value)}", node)
        if isinstance(value, int):
            return value
        return 0

    def fail(self, category: str, message: str, node: Node) -> NoReturn:
        """Raise a located Lupe error, including the current call trace."""
        raise LupeError(
            category,
            message,
            filename=self.source.filename,
            line=node.line,
            column=node.column,
            source_line=self.source.line_text(node.line),
            trace=list(self.runtime.trace),
        )
