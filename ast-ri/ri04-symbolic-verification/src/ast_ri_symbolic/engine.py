"""Conservative symbolic identity checks for AST-RI.

Only a small arithmetic grammar is accepted. Input is parsed with Python's
AST module and converted node-by-node; no eval/sympify of untrusted text is
performed. Results concern rational-function identities, not physical truth.
"""
from __future__ import annotations

import ast
from dataclasses import asdict, dataclass
from enum import Enum
import hashlib
import itertools
import json
import re
from typing import Iterable

import sympy as sp


class EquationSyntaxError(ValueError):
    """Raised when an equation is outside the deliberately small grammar."""


class IdentityStatus(str, Enum):
    IDENTICAL = "symbolically_identical"
    COUNTEREXAMPLE = "counterexample_found"
    UNDETERMINED = "undetermined"


@dataclass(frozen=True, slots=True)
class EquationCheck:
    equation_id: str
    source_id: str
    locator: str
    original_equation: str
    input_sha256: str
    status: IdentityStatus
    method: str
    normalized_difference: str
    domain_restrictions: tuple[str, ...]
    symbols: tuple[str, ...]
    counterexample: tuple[tuple[str, str], ...]
    sympy_version: str
    limitations: tuple[str, ...]

    def to_dict(self) -> dict:
        """Return deterministic JSON-compatible result data."""
        data = asdict(self)
        data["status"] = self.status.value
        return data

    def canonical_json(self) -> str:
        return json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))


@dataclass(frozen=True, slots=True)
class DerivativeCheck:
    equation_id: str
    source_id: str
    locator: str
    original_expression: str
    differentiation_variable: str
    claimed_derivative: str
    expected_derivative: str
    input_sha256: str
    status: IdentityStatus
    method: str
    normalized_difference: str
    domain_restrictions: tuple[str, ...]
    symbols: tuple[str, ...]
    counterexample: tuple[tuple[str, str], ...]
    sympy_version: str
    limitations: tuple[str, ...]

    def to_dict(self) -> dict:
        data = asdict(self)
        data["status"] = self.status.value
        return data

    def canonical_json(self) -> str:
        return json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))


class _ExpressionParser:
    MAX_NODES = 256
    MAX_DEPTH = 32
    MAX_INTEGER_BITS = 128
    MAX_ABS_EXPONENT = 12
    MAX_SYMBOLS = 16

    def __init__(self) -> None:
        self.symbols: dict[str, sp.Symbol] = {}
        self.restrictions: list[str] = []
        self.restriction_expressions: list[sp.Expr] = []
        self.node_count = 0

    def parse(self, text: str) -> sp.Expr:
        if not isinstance(text, str) or not text.strip():
            raise EquationSyntaxError("Expression must be a non-empty string.")
        if len(text) > 2048:
            raise EquationSyntaxError("Expression exceeds the 2048-character limit.")
        try:
            root = ast.parse(text, mode="eval").body
        except SyntaxError as exc:
            raise EquationSyntaxError(f"Invalid arithmetic expression: {exc.msg}") from exc
        return self._convert(root, depth=1)

    def _convert(self, node: ast.AST, *, depth: int) -> sp.Expr:
        self.node_count += 1
        if self.node_count > self.MAX_NODES:
            raise EquationSyntaxError("Expression exceeds the 256-node limit.")
        if depth > self.MAX_DEPTH:
            raise EquationSyntaxError("Expression exceeds the 32-level nesting limit.")

        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool) or not isinstance(node.value, int):
                raise EquationSyntaxError("Only integer constants are supported; decimals are not accepted.")
            if node.value.bit_length() > self.MAX_INTEGER_BITS:
                raise EquationSyntaxError("Integer constant exceeds the 128-bit limit.")
            return sp.Integer(node.value)

        if isinstance(node, ast.Name):
            if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,31}", node.id):
                raise EquationSyntaxError(f"Unsupported symbol name: {node.id!r}")
            if node.id.startswith("__"):
                raise EquationSyntaxError("Double-underscore names are not supported.")
            if node.id not in self.symbols and len(self.symbols) >= self.MAX_SYMBOLS:
                raise EquationSyntaxError("Expression exceeds the 16-symbol limit.")
            return self.symbols.setdefault(node.id, sp.Symbol(node.id))

        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = self._convert(node.operand, depth=depth + 1)
            return value if isinstance(node.op, ast.UAdd) else -value

        if isinstance(node, ast.BinOp):
            left = self._convert(node.left, depth=depth + 1)
            right = self._convert(node.right, depth=depth + 1)
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, ast.Div):
                if right == 0 or right.is_zero is True:
                    raise EquationSyntaxError("Division by an identically zero expression is undefined.")
                self.restrictions.append(f"({sp.sstr(right)}) != 0")
                self.restriction_expressions.append(right)
                return left / right
            if isinstance(node.op, ast.Pow):
                exponent = _literal_integer(node.right)
                if exponent is None or abs(exponent) > self.MAX_ABS_EXPONENT:
                    raise EquationSyntaxError("Exponents must be integer literals with absolute value at most 12.")
                if exponent < 0:
                    if left == 0 or left.is_zero is True:
                        raise EquationSyntaxError("A negative power of zero is undefined.")
                    self.restrictions.append(f"({sp.sstr(left)}) != 0")
                    self.restriction_expressions.append(left)
                return left ** exponent
            raise EquationSyntaxError("Only +, -, *, /, and integer powers are supported.")

        raise EquationSyntaxError(
            f"Unsupported syntax node: {type(node).__name__}; functions, attributes, indexing, and comparisons are forbidden."
        )


def _literal_integer(node: ast.AST) -> int | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, int) and not isinstance(node.value, bool):
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        value = _literal_integer(node.operand)
        if value is not None:
            return value if isinstance(node.op, ast.UAdd) else -value
    return None


def _is_finite_value(value: sp.Expr) -> bool:
    return value.is_finite is True and not value.has(sp.zoo, sp.nan, sp.oo, -sp.oo)


def check_equation_identity(
    equation_text: str,
    *,
    equation_id: str,
    source_id: str,
    locator: str,
    sample_values: Iterable[int] = (-3, -2, -1, 1, 2, 3),
) -> EquationCheck:
    """Check a supplied equality as a rational-function identity.

    A symbolic zero establishes equality in the rational-function field over
    the accepted grammar, subject to recorded nonzero-denominator conditions.
    A sampled disagreement is an exact rational counterexample. Failure to
    find one is inconclusive, never proof of equality.
    """
    for value, label in ((equation_id, "equation_id"), (source_id, "source_id"), (locator, "locator")):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{label} must be a non-empty string.")
    if not isinstance(equation_text, str) or equation_text.count("=") != 1:
        raise EquationSyntaxError("Provide exactly one equality sign separating the left and right expressions.")
    left_text, right_text = (part.strip() for part in equation_text.split("=", 1))
    parser = _ExpressionParser()
    left = parser.parse(left_text)
    right = parser.parse(right_text)
    symbols = tuple(sorted(parser.symbols))
    difference = sp.cancel(left - right)
    restrictions = tuple(dict.fromkeys(parser.restrictions))
    digest = hashlib.sha256(equation_text.encode("utf-8")).hexdigest()
    limitations = (
        "This checks algebraic identities only within the accepted arithmetic grammar.",
        "Symbolic identity is an identity of rational functions on the domain where all recorded denominators are nonzero.",
        "A sampled counterexample refutes universal identity; failure to find one does not establish identity.",
        "No dimensional analysis, physical interpretation, theorem-prover certification, or empirical validation is performed.",
        "A finite search cannot prove identity; at most 4096 assignments are examined.",
    )

    if difference == 0:
        status = IdentityStatus.IDENTICAL
        method = "exact_sympy_rational_function_cancellation"
        counterexample: tuple[tuple[str, str], ...] = ()
    else:
        status = IdentityStatus.UNDETERMINED
        method = "exact_rational_sample_search_after_symbolic_cancellation"
        counterexample = ()
        raw_values = tuple(itertools.islice(sample_values, 16))
        if len(raw_values) > 15:
            raise ValueError("sample_values may contain at most 15 values.")
        if any(isinstance(value, bool) or not isinstance(value, (int, sp.Integer, sp.Rational)) for value in raw_values):
            raise ValueError("sample_values must contain integers or exact rational values.")
        values = tuple(sp.Rational(value) for value in raw_values)
        if symbols:
            candidates = itertools.islice(
                itertools.product(values, repeat=len(symbols)), 4096
            )
            for candidate in candidates:
                assignment = dict(zip((parser.symbols[name] for name in symbols), candidate))
                try:
                    left_value = left.subs(assignment)
                    right_value = right.subs(assignment)
                except (ZeroDivisionError, ValueError):
                    continue
                if not (_is_finite_value(left_value) and _is_finite_value(right_value)):
                    continue
                restriction_values = [expr.subs(assignment) for expr in parser.restriction_expressions]
                if any(not _is_finite_value(value) or value == 0 for value in restriction_values):
                    continue
                if left_value != right_value:
                    status = IdentityStatus.COUNTEREXAMPLE
                    method = "exact_rational_counterexample_search"
                    counterexample = tuple(
                        (name, str(value)) for name, value in zip(symbols, candidate)
                    )
                    break
        elif difference != 0:
            status = IdentityStatus.COUNTEREXAMPLE
            method = "exact_constant_inequality"

    return EquationCheck(
        equation_id=equation_id,
        source_id=source_id,
        locator=locator,
        original_equation=equation_text,
        input_sha256=digest,
        status=status,
        method=method,
        normalized_difference=sp.sstr(difference),
        domain_restrictions=restrictions,
        symbols=symbols,
        counterexample=counterexample,
        sympy_version=sp.__version__,
        limitations=limitations,
    )


def check_derivative_identity(
    expression_text: str,
    claimed_derivative: str,
    *,
    variable: str,
    equation_id: str,
    source_id: str,
    locator: str,
    sample_values: Iterable[int] = (-3, -2, -1, 1, 2, 3),
) -> DerivativeCheck:
    """Compare a claimed derivative with SymPy's exact derivative.

    Both expressions use RI-04's restricted arithmetic grammar. A symbolic
    zero establishes equality on the recorded rational-function domain. An
    exact rational disagreement is a counterexample; no sampled disagreement
    means only that the result remains undetermined.
    """
    for value, label in ((equation_id, "equation_id"), (source_id, "source_id"), (locator, "locator")):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{label} must be a non-empty string.")
    if not isinstance(variable, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,31}", variable) or variable.startswith("__"):
        raise ValueError("variable must be a simple symbol name.")

    expression_parser = _ExpressionParser()
    claimed_parser = _ExpressionParser()
    expression = expression_parser.parse(expression_text)
    claimed = claimed_parser.parse(claimed_derivative)
    variable_symbol = sp.Symbol(variable)
    expected = sp.diff(expression, variable_symbol)
    difference = sp.cancel(expected - claimed)

    symbol_map = dict(expression_parser.symbols)
    symbol_map.update(claimed_parser.symbols)
    symbols = tuple(sorted(set(symbol_map) | {variable}))
    restrictions = tuple(dict.fromkeys(
        expression_parser.restrictions + claimed_parser.restrictions
    ))
    restriction_expressions = (
        expression_parser.restriction_expressions
        + claimed_parser.restriction_expressions
    )
    input_text = json.dumps(
        {"expression": expression_text, "variable": variable, "claimed_derivative": claimed_derivative},
        sort_keys=True, separators=(",", ":"),
    )
    digest = hashlib.sha256(input_text.encode("utf-8")).hexdigest()
    limitations = (
        "Differentiation is formal and exact only for the accepted arithmetic grammar.",
        "The result is interpreted on the domain where all recorded denominator restrictions hold.",
        "A sampled counterexample refutes the claimed identity; failure to find one does not establish it.",
        "No units, boundary conditions, physical interpretation, or empirical validation are modeled.",
        "A finite search examines at most 4096 assignments.",
    )

    if difference == 0:
        status = IdentityStatus.IDENTICAL
        method = "exact_symbolic_differentiation_and_rational_cancellation"
        counterexample: tuple[tuple[str, str], ...] = ()
    else:
        status = IdentityStatus.UNDETERMINED
        method = "exact_rational_sample_search_after_symbolic_differentiation"
        counterexample = ()
        raw_values = tuple(itertools.islice(sample_values, 16))
        if len(raw_values) > 15:
            raise ValueError("sample_values may contain at most 15 values.")
        if any(isinstance(value, bool) or not isinstance(value, (int, sp.Integer, sp.Rational)) for value in raw_values):
            raise ValueError("sample_values must contain integers or exact rational values.")
        values = tuple(sp.Rational(value) for value in raw_values)
        if symbols:
            candidates = itertools.islice(
                itertools.product(values, repeat=len(symbols)), 4096
            )
            for candidate in candidates:
                assignment = {sp.Symbol(name): value for name, value in zip(symbols, candidate)}
                try:
                    expected_value = expected.subs(assignment)
                    claimed_value = claimed.subs(assignment)
                except (ZeroDivisionError, ValueError):
                    continue
                if not (_is_finite_value(expected_value) and _is_finite_value(claimed_value)):
                    continue
                restriction_values = [expr.subs(assignment) for expr in restriction_expressions]
                if any(not _is_finite_value(value) or value == 0 for value in restriction_values):
                    continue
                if expected_value != claimed_value:
                    status = IdentityStatus.COUNTEREXAMPLE
                    method = "exact_rational_derivative_counterexample_search"
                    counterexample = tuple(
                        (name, str(value)) for name, value in zip(symbols, candidate)
                    )
                    break
        elif difference != 0:
            status = IdentityStatus.COUNTEREXAMPLE
            method = "exact_constant_derivative_inequality"

    return DerivativeCheck(
        equation_id=equation_id,
        source_id=source_id,
        locator=locator,
        original_expression=expression_text,
        differentiation_variable=variable,
        claimed_derivative=claimed_derivative,
        expected_derivative=sp.sstr(expected),
        input_sha256=digest,
        status=status,
        method=method,
        normalized_difference=sp.sstr(difference),
        domain_restrictions=restrictions,
        symbols=symbols,
        counterexample=counterexample,
        sympy_version=sp.__version__,
        limitations=limitations,
    )
