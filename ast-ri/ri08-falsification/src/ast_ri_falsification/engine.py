"""Bounded exact-rational counterexample search for arithmetic conjectures."""
from __future__ import annotations

import ast
from dataclasses import asdict, dataclass
from enum import Enum
from fractions import Fraction
import hashlib
import itertools
import json
import math
import re


ENGINE_VERSION = "0.1.0"
RELATIONS = frozenset({"=", "<", "<=", ">", ">="})


class FalsificationSyntaxError(ValueError):
    """Raised when a target expression is outside the safe arithmetic grammar."""


class SearchStatus(str, Enum):
    COUNTEREXAMPLE_FOUND = "counterexample_found"
    NO_COUNTEREXAMPLE_FOUND = "no_counterexample_found"
    SEARCH_INCOMPLETE = "search_incomplete"
    NO_VALID_SAMPLES = "no_valid_samples"


@dataclass(frozen=True, slots=True)
class SampleDomain:
    variable: str
    values: tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.variable, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,31}", self.variable):
            raise ValueError("Sample-domain variable must be a simple symbol name.")
        if not isinstance(self.values, tuple) or not 1 <= len(self.values) <= 15:
            raise ValueError("Each sample domain must contain between 1 and 15 exact rational strings.")
        parsed = tuple(_parse_fraction(value) for value in self.values)
        if len(parsed) != len(set(parsed)):
            raise ValueError("Sample-domain values must be unique after rational normalization.")


@dataclass(frozen=True, slots=True)
class FalsificationTarget:
    conjecture_id: str
    statement: str
    mathematical_domain: str
    sample_domain_rationale: str
    left_expression: str
    relation: str
    right_expression: str
    domains: tuple[SampleDomain, ...]
    evidence_refs: tuple[str, ...]
    assumption_refs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for name in (
            "conjecture_id", "statement", "mathematical_domain", "sample_domain_rationale",
            "left_expression", "right_expression",
        ):
            _required(getattr(self, name), name)
        if self.relation not in RELATIONS:
            raise ValueError(f"relation must be one of {sorted(RELATIONS)}.")
        if not isinstance(self.domains, tuple):
            raise ValueError("domains must be a tuple.")
        if not isinstance(self.evidence_refs, tuple) or not self.evidence_refs or any(
            not isinstance(item, str) or not item.strip() for item in self.evidence_refs
        ):
            raise ValueError("At least one evidence reference is required.")
        if not isinstance(self.assumption_refs, tuple) or any(
            not isinstance(item, str) or not item.strip() for item in self.assumption_refs
        ):
            raise ValueError("assumption_refs must be a tuple of non-empty strings.")
        if len(self.evidence_refs) != len(set(self.evidence_refs)) or len(self.assumption_refs) != len(set(self.assumption_refs)):
            raise ValueError("Evidence and assumption references must be unique.")
        variables = [item.variable for item in self.domains]
        if len(variables) != len(set(variables)):
            raise ValueError("Sample-domain variables must be unique.")


@dataclass(frozen=True, slots=True)
class FalsificationResult:
    conjecture_id: str
    target_sha256: str
    status: SearchStatus
    relation: str
    total_assignments: int
    attempted_assignments: int
    valid_assignments: int
    skipped_undefined: int
    search_exhaustive: bool
    counterexample: tuple[tuple[str, str], ...]
    evaluated_left: str
    evaluated_right: str
    engine_version: str
    limitations: tuple[str, ...]

    def to_dict(self) -> dict:
        data = asdict(self)
        data["status"] = self.status.value
        return data

    def canonical_json(self) -> str:
        return json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))


class _SafeExpression:
    MAX_LENGTH = 2048
    MAX_NODES = 256
    MAX_DEPTH = 32
    MAX_INTEGER_BITS = 128
    MAX_ABS_EXPONENT = 12

    def __init__(self, text: str):
        if not isinstance(text, str) or not text.strip():
            raise FalsificationSyntaxError("Expression must be a non-empty string.")
        if len(text) > self.MAX_LENGTH:
            raise FalsificationSyntaxError("Expression exceeds the 2048-character limit.")
        try:
            self.root = ast.parse(text, mode="eval").body
        except SyntaxError as exc:
            raise FalsificationSyntaxError(f"Invalid arithmetic expression: {exc.msg}") from exc
        self.symbols: set[str] = set()
        self.nodes = 0
        self._inspect(self.root, 1)

    def _inspect(self, node: ast.AST, depth: int) -> None:
        self.nodes += 1
        if self.nodes > self.MAX_NODES:
            raise FalsificationSyntaxError("Expression exceeds the 256-node limit.")
        if depth > self.MAX_DEPTH:
            raise FalsificationSyntaxError("Expression exceeds the 32-level nesting limit.")
        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool) or not isinstance(node.value, int):
                raise FalsificationSyntaxError("Only integer constants are supported.")
            if node.value.bit_length() > self.MAX_INTEGER_BITS:
                raise FalsificationSyntaxError("Integer constant exceeds the 128-bit limit.")
            return
        if isinstance(node, ast.Name):
            if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,31}", node.id):
                raise FalsificationSyntaxError(f"Unsupported symbol name: {node.id!r}")
            self.symbols.add(node.id)
            return
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            self._inspect(node.operand, depth + 1)
            return
        if isinstance(node, ast.BinOp):
            if not isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow)):
                raise FalsificationSyntaxError("Only +, -, *, /, and integer powers are supported.")
            if isinstance(node.op, ast.Pow):
                exponent = _literal_integer(node.right)
                if exponent is None or abs(exponent) > self.MAX_ABS_EXPONENT:
                    raise FalsificationSyntaxError("Exponents must be integer literals with absolute value at most 12.")
            self._inspect(node.left, depth + 1)
            self._inspect(node.right, depth + 1)
            return
        raise FalsificationSyntaxError(
            f"Unsupported syntax node: {type(node).__name__}; calls, attributes, indexing, and comparisons are forbidden."
        )

    def evaluate(self, assignment: dict[str, Fraction]) -> Fraction:
        return self._evaluate_node(self.root, assignment)

    def _evaluate_node(self, node: ast.AST, assignment: dict[str, Fraction]) -> Fraction:
        if isinstance(node, ast.Constant):
            return Fraction(node.value)
        if isinstance(node, ast.Name):
            return assignment[node.id]
        if isinstance(node, ast.UnaryOp):
            value = self._evaluate_node(node.operand, assignment)
            return value if isinstance(node.op, ast.UAdd) else -value
        if isinstance(node, ast.BinOp):
            left = self._evaluate_node(node.left, assignment)
            right = self._evaluate_node(node.right, assignment)
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, ast.Div):
                if right == 0:
                    raise ZeroDivisionError
                return left / right
            if isinstance(node.op, ast.Pow):
                exponent = _literal_integer(node.right)
                if exponent < 0 and left == 0:
                    raise ZeroDivisionError
                return left ** exponent
        raise FalsificationSyntaxError("Unsupported expression encountered during evaluation.")


def search_counterexamples(
    target: FalsificationTarget,
    *,
    max_assignments: int = 4096,
) -> FalsificationResult:
    """Search a finite rational grid for an exact counterexample.

    A found counterexample refutes the universal statement only if the caller
    has supplied sample values that lie inside the declared mathematical domain.
    Exhausting a finite grid without a counterexample never proves the claim.
    """
    if isinstance(max_assignments, bool) or not isinstance(max_assignments, int) or not 1 <= max_assignments <= 100_000:
        raise ValueError("max_assignments must be an integer between 1 and 100000.")
    left = _SafeExpression(target.left_expression)
    right = _SafeExpression(target.right_expression)
    symbols = left.symbols | right.symbols
    domain_map = {domain.variable: tuple(_parse_fraction(value) for value in domain.values) for domain in target.domains}
    if symbols != set(domain_map):
        missing = sorted(symbols - set(domain_map))
        extra = sorted(set(domain_map) - symbols)
        raise ValueError(f"Sample domains must exactly match expression symbols; missing={missing}, extra={extra}.")
    variables = tuple(sorted(symbols))
    ordered_domains = [domain_map[name] for name in variables]
    total = math.prod(len(values) for values in ordered_domains) if variables else 1
    attempted = valid = skipped = 0
    counterexample: tuple[tuple[str, str], ...] = ()
    evaluated_left = evaluated_right = ""
    status = SearchStatus.NO_COUNTEREXAMPLE_FOUND
    candidates = itertools.islice(itertools.product(*ordered_domains), max_assignments) if variables else iter([()])

    for values in candidates:
        attempted += 1
        assignment = dict(zip(variables, values))
        try:
            lhs = left.evaluate(assignment)
            rhs = right.evaluate(assignment)
        except ZeroDivisionError:
            skipped += 1
            continue
        valid += 1
        if not _relation_holds(lhs, target.relation, rhs):
            status = SearchStatus.COUNTEREXAMPLE_FOUND
            counterexample = tuple((name, _format_fraction(value)) for name, value in assignment.items())
            evaluated_left = _format_fraction(lhs)
            evaluated_right = _format_fraction(rhs)
            break

    exhaustive = attempted == total
    if status is not SearchStatus.COUNTEREXAMPLE_FOUND:
        if not exhaustive:
            status = SearchStatus.SEARCH_INCOMPLETE
        elif valid == 0:
            status = SearchStatus.NO_VALID_SAMPLES
        else:
            status = SearchStatus.NO_COUNTEREXAMPLE_FOUND

    target_payload = {
        "conjecture_id": target.conjecture_id,
        "statement": target.statement,
        "mathematical_domain": target.mathematical_domain,
        "sample_domain_rationale": target.sample_domain_rationale,
        "left_expression": target.left_expression,
        "relation": target.relation,
        "right_expression": target.right_expression,
        "domains": [(name, [_format_fraction(v) for v in values]) for name, values in zip(variables, ordered_domains)],
        "evidence_refs": list(target.evidence_refs),
        "assumption_refs": list(target.assumption_refs),
    }
    digest = hashlib.sha256(json.dumps(target_payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    limitations = (
        "This is a finite exact-rational counterexample search, not a proof engine.",
        "No counterexample on the sampled grid does not establish the conjecture.",
        "The caller must ensure every sample value satisfies the declared mathematical domain.",
        "Only integer constants, symbols, unary signs, +, -, *, /, and bounded integer powers are supported.",
        "No tensor, differential, integral, dimensional, or physical-consistency analysis is performed.",
    )
    return FalsificationResult(
        conjecture_id=target.conjecture_id,
        target_sha256=digest,
        status=status,
        relation=target.relation,
        total_assignments=total,
        attempted_assignments=attempted,
        valid_assignments=valid,
        skipped_undefined=skipped,
        search_exhaustive=exhaustive,
        counterexample=counterexample,
        evaluated_left=evaluated_left,
        evaluated_right=evaluated_right,
        engine_version=ENGINE_VERSION,
        limitations=limitations,
    )


def _relation_holds(left: Fraction, relation: str, right: Fraction) -> bool:
    if relation == "=":
        return left == right
    if relation == "<":
        return left < right
    if relation == "<=":
        return left <= right
    if relation == ">":
        return left > right
    if relation == ">=":
        return left >= right
    raise ValueError(f"Unsupported relation: {relation}")


def _literal_integer(node: ast.AST) -> int | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, int) and not isinstance(node.value, bool):
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        value = _literal_integer(node.operand)
        if value is not None:
            return value if isinstance(node.op, ast.UAdd) else -value
    return None


def _parse_fraction(value: str) -> Fraction:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Sample values must be exact rational strings.")
    normalized = value.strip()
    if not re.fullmatch(r"[+-]?\d+(?:/[+-]?\d+)?", normalized):
        raise ValueError(f"Invalid exact rational sample value: {value!r}")
    try:
        return Fraction(normalized)
    except (ValueError, ZeroDivisionError) as exc:
        raise ValueError(f"Invalid exact rational sample value: {value!r}") from exc


def _format_fraction(value: Fraction) -> str:
    return str(value.numerator) if value.denominator == 1 else f"{value.numerator}/{value.denominator}"


def _required(value: str, field_name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string.")
