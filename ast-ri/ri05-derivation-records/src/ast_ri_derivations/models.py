"""Provenance-preserving derivation records for AST-RI.

These records model the structure and review state of a derivation. They do
not verify mathematical transformations or establish physical truth.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
import hashlib
import json
from typing import Iterable


class EpistemicKind(str, Enum):
    ESTABLISHED_RESULT = "established_result"
    ASSUMPTION = "assumption"
    DEFINITION = "definition"
    CONJECTURE = "conjecture"
    DERIVED_RESULT = "derived_result"


class ReviewStatus(str, Enum):
    UNREVIEWED = "unreviewed"
    REVIEWED = "reviewed"


class StepStatus(str, Enum):
    NOT_CHECKED = "not_checked"
    PASSED = "passed"
    FAILED = "failed"
    INCONCLUSIVE = "inconclusive"


class DerivationStatus(str, Enum):
    DRAFT = "draft"
    IN_PROGRESS = "in_progress"
    COMPLETE = "complete"
    REJECTED = "rejected"


@dataclass(frozen=True, slots=True)
class PremiseRecord:
    premise_id: str
    statement: str
    kind: EpistemicKind
    source_id: str = ""
    locator: str = ""
    linked_claim_id: str = ""
    linked_equation_id: str = ""
    review_status: ReviewStatus = ReviewStatus.UNREVIEWED

    def __post_init__(self) -> None:
        _required(self.premise_id, "premise_id")
        _required(self.statement, "statement")
        if self.source_id and not self.locator:
            raise ValueError("A sourced premise requires a locator.")
        if self.linked_claim_id and self.linked_equation_id:
            raise ValueError("A premise may link to a claim or equation, not both.")
        object.__setattr__(self, "kind", EpistemicKind(self.kind))
        object.__setattr__(self, "review_status", ReviewStatus(self.review_status))


@dataclass(frozen=True, slots=True)
class DerivationStep:
    step_id: str
    statement: str
    operation: str
    input_refs: tuple[str, ...]
    output: str
    justification: str
    assumptions: tuple[str, ...] = ()
    status: StepStatus = StepStatus.NOT_CHECKED
    verification_method: str = ""
    verifier: str = ""
    verifier_version: str = ""
    verification_artifact: str = ""

    def __post_init__(self) -> None:
        for field_name in ("step_id", "statement", "operation", "output", "justification"):
            _required(getattr(self, field_name), field_name)
        if not self.input_refs:
            raise ValueError("Every derivation step must reference at least one input.")
        if len(self.input_refs) != len(set(self.input_refs)):
            raise ValueError("A derivation step cannot repeat an input reference.")
        object.__setattr__(self, "status", StepStatus(self.status))
        if self.status in {StepStatus.PASSED, StepStatus.FAILED} and not self.verification_method.strip():
            raise ValueError("Passed or failed steps require a verification method.")


@dataclass(frozen=True, slots=True)
class DerivationRecord:
    derivation_id: str
    target_statement: str
    premises: tuple[PremiseRecord, ...]
    steps: tuple[DerivationStep, ...]
    conclusion_step_id: str
    status: DerivationStatus
    limitations: tuple[str, ...]
    input_manifest_sha256: str
    schema_version: str = "0.1.0"

    def __post_init__(self) -> None:
        for field_name in ("derivation_id", "target_statement", "conclusion_step_id", "input_manifest_sha256", "schema_version"):
            _required(getattr(self, field_name), field_name)
        object.__setattr__(self, "status", DerivationStatus(self.status))
        if len(self.input_manifest_sha256) != 64 or any(
            char not in "0123456789abcdef" for char in self.input_manifest_sha256
        ):
            raise ValueError("input_manifest_sha256 must be a lowercase SHA-256 digest.")

    def to_dict(self) -> dict:
        return _jsonable(asdict(self))

    def canonical_json(self) -> str:
        return json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))


class DerivationValidationError(ValueError):
    def __init__(self, errors: Iterable[str]):
        self.errors = tuple(errors)
        super().__init__("; ".join(self.errors))


def manifest_digest(*, source_digests: Iterable[str], record_ids: Iterable[str]) -> str:
    payload = {
        "source_digests": sorted(source_digests),
        "record_ids": sorted(record_ids),
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def validate_derivation(
    derivation: DerivationRecord,
    *,
    known_source_ids: set[str],
    known_claim_ids: set[str],
    known_equation_ids: set[str],
) -> None:
    """Validate references, ordering, and conservative completion semantics."""
    errors: list[str] = []
    premise_ids = [item.premise_id for item in derivation.premises]
    step_ids = [item.step_id for item in derivation.steps]
    all_ids = premise_ids + step_ids
    if len(all_ids) != len(set(all_ids)):
        errors.append("premise and step identifiers must be globally unique")

    for premise in derivation.premises:
        if premise.source_id and premise.source_id not in known_source_ids:
            errors.append(f"unknown premise source: {premise.source_id}")
        if premise.linked_claim_id and premise.linked_claim_id not in known_claim_ids:
            errors.append(f"unknown premise claim: {premise.linked_claim_id}")
        if premise.linked_equation_id and premise.linked_equation_id not in known_equation_ids:
            errors.append(f"unknown premise equation: {premise.linked_equation_id}")

    available = set(premise_ids)
    assumption_ids = {
        item.premise_id for item in derivation.premises
        if item.kind is EpistemicKind.ASSUMPTION
    }
    for step in derivation.steps:
        for reference in step.input_refs:
            if reference not in available:
                if reference in step_ids:
                    errors.append(
                        f"step {step.step_id} references a future or unordered step: {reference}"
                    )
                else:
                    errors.append(f"step {step.step_id} references unknown input: {reference}")
        for assumption in step.assumptions:
            if assumption not in assumption_ids:
                errors.append(f"step {step.step_id} references a missing or non-assumption premise: {assumption}")
        available.add(step.step_id)

    if derivation.conclusion_step_id not in step_ids:
        errors.append("conclusion_step_id must identify a derivation step")

    if derivation.status is DerivationStatus.COMPLETE:
        if not derivation.steps:
            errors.append("a complete derivation requires at least one step")
        if any(item.review_status is not ReviewStatus.REVIEWED for item in derivation.premises):
            errors.append("a complete derivation requires every premise to be reviewed")
        if any(item.status is not StepStatus.PASSED for item in derivation.steps):
            errors.append("a complete derivation requires every step to have passed verification")
        if not derivation.limitations:
            errors.append("a complete derivation must record its limitations")

    if derivation.status is DerivationStatus.REJECTED:
        if not any(item.status is StepStatus.FAILED for item in derivation.steps):
            errors.append("a rejected derivation requires at least one failed step")

    if errors:
        raise DerivationValidationError(errors)


def _required(value: str, field_name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string.")


def _jsonable(value):
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, dict):
        return {key: _jsonable(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_jsonable(item) for item in value]
    return value
