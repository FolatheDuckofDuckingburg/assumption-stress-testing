"""Typed report records and conservative consistency validation.

Validation checks record integrity and epistemic-status rules. It does not
verify equations, proofs, source authenticity, or physical truth.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
import hashlib
import json
from typing import Iterable


class ReviewStatus(str, Enum):
    UNREVIEWED = "unreviewed"
    REVIEWED = "reviewed"


class CheckStatus(str, Enum):
    PASSED = "passed"
    FAILED = "failed"
    INCONCLUSIVE = "inconclusive"
    NOT_RUN = "not_run"


class Conclusion(str, Enum):
    SUPPORTED_WITHIN_SCOPE = "supported_within_scope"
    CONTRADICTED = "contradicted"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    NOT_ASSESSED = "not_assessed"


@dataclass(frozen=True, slots=True)
class EvidenceRecord:
    evidence_id: str
    source_id: str
    locator: str
    quotation: str
    linked_claim_id: str = ""
    linked_equation_id: str = ""
    review_status: ReviewStatus = ReviewStatus.UNREVIEWED

    def __post_init__(self) -> None:
        _required(self.evidence_id, "evidence_id")
        _required(self.source_id, "source_id")
        _required(self.locator, "locator")
        _required(self.quotation, "quotation")
        if self.linked_claim_id and self.linked_equation_id:
            raise ValueError("Evidence may link to a claim or equation, not both.")


@dataclass(frozen=True, slots=True)
class AssumptionReference:
    assumption_id: str
    kind: str
    rationale: str = ""

    def __post_init__(self) -> None:
        _required(self.assumption_id, "assumption_id")
        if self.kind not in {"explicit", "inferred"}:
            raise ValueError("Assumption kind must be 'explicit' or 'inferred'.")
        if self.kind == "inferred" and not self.rationale.strip():
            raise ValueError("Inferred assumptions require a rationale.")


@dataclass(frozen=True, slots=True)
class CheckRecord:
    check_id: str
    method: str
    status: CheckStatus
    result_summary: str
    evidence_ids: tuple[str, ...]
    limitations: str
    tool_name: str = ""
    tool_version: str = ""
    reproducibility_ref: str = ""
    review_status: ReviewStatus = ReviewStatus.UNREVIEWED

    def __post_init__(self) -> None:
        for field_name in ("check_id", "method", "result_summary", "limitations"):
            _required(getattr(self, field_name), field_name)
        if not self.evidence_ids:
            raise ValueError("Every check must identify at least one evidence record.")
        if self.status is not CheckStatus.NOT_RUN and not self.result_summary.strip():
            raise ValueError("Executed checks require a result summary.")


@dataclass(frozen=True, slots=True)
class CounterexampleRecord:
    counterexample_id: str
    source_id: str
    locator: str
    evidence_quote: str
    relevance_argument: str
    review_status: ReviewStatus = ReviewStatus.UNREVIEWED

    def __post_init__(self) -> None:
        for field_name in (
            "counterexample_id", "source_id", "locator",
            "evidence_quote", "relevance_argument",
        ):
            _required(getattr(self, field_name), field_name)


@dataclass(frozen=True, slots=True)
class StressTestReport:
    report_id: str
    target_claim_id: str
    target_source_id: str
    target_statement: str
    assumptions: tuple[AssumptionReference, ...]
    evidence: tuple[EvidenceRecord, ...]
    checks: tuple[CheckRecord, ...]
    counterexamples: tuple[CounterexampleRecord, ...]
    conclusion: Conclusion
    conclusion_rationale: str
    input_manifest_sha256: str
    generator_version: str = "0.1.0"
    created_by: str = "human-authored"
    limitations: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for field_name in (
            "report_id", "target_claim_id", "target_source_id",
            "target_statement", "conclusion_rationale",
            "input_manifest_sha256", "generator_version", "created_by",
        ):
            _required(getattr(self, field_name), field_name)
        if len(self.input_manifest_sha256) != 64 or any(
            char not in "0123456789abcdef" for char in self.input_manifest_sha256
        ):
            raise ValueError("input_manifest_sha256 must be a lowercase SHA-256 hex digest.")

    def to_dict(self) -> dict:
        """Return a JSON-compatible representation with enum values."""
        return _jsonable(asdict(self))

    def canonical_json(self) -> str:
        """Serialize deterministically for hashing, storage, or review."""
        return json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))


class ReportValidationError(ValueError):
    """Raised when report links or conclusion semantics are inconsistent."""

    def __init__(self, errors: Iterable[str]):
        self.errors = tuple(errors)
        super().__init__("; ".join(self.errors))


def manifest_digest(*, source_digests: Iterable[str], record_ids: Iterable[str]) -> str:
    """Hash sorted input identifiers/digests; does not hash or authenticate source files."""
    payload = {
        "source_digests": sorted(source_digests),
        "record_ids": sorted(record_ids),
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def validate_report(
    report: StressTestReport,
    *,
    known_source_ids: set[str],
    known_claim_ids: set[str],
    known_equation_ids: set[str],
    known_assumption_ids: set[str],
) -> None:
    """Validate referential integrity and conservative conclusion requirements.

    The known-ID sets must come from the caller's reviewed registry. This
    function validates identifiers and report semantics only; it cannot
    authenticate quoted text or determine whether a check is scientifically
    sound.
    """
    errors: list[str] = []
    if report.target_claim_id not in known_claim_ids:
        errors.append("target claim is not present in the supplied claim registry")
    if report.target_source_id not in known_source_ids:
        errors.append("target source is not present in the supplied source registry")

    evidence_by_id: dict[str, EvidenceRecord] = {}
    for item in report.evidence:
        if item.evidence_id in evidence_by_id:
            errors.append(f"duplicate evidence_id: {item.evidence_id}")
        evidence_by_id[item.evidence_id] = item
        if item.source_id not in known_source_ids:
            errors.append(f"unknown evidence source: {item.source_id}")
        if item.linked_claim_id and item.linked_claim_id not in known_claim_ids:
            errors.append(f"unknown linked claim: {item.linked_claim_id}")
        if item.linked_equation_id and item.linked_equation_id not in known_equation_ids:
            errors.append(f"unknown linked equation: {item.linked_equation_id}")

    assumption_ids = [item.assumption_id for item in report.assumptions]
    if len(assumption_ids) != len(set(assumption_ids)):
        errors.append("duplicate assumption references")
    for item in report.assumptions:
        if item.assumption_id not in known_assumption_ids:
            errors.append(f"unknown assumption: {item.assumption_id}")

    check_ids = [item.check_id for item in report.checks]
    if len(check_ids) != len(set(check_ids)):
        errors.append("duplicate check identifiers")
    for check in report.checks:
        for evidence_id in check.evidence_ids:
            if evidence_id not in evidence_by_id:
                errors.append(
                    f"check {check.check_id} references missing evidence: {evidence_id}"
                )

    counterexample_ids = [item.counterexample_id for item in report.counterexamples]
    if len(counterexample_ids) != len(set(counterexample_ids)):
        errors.append("duplicate counterexample identifiers")
    for item in report.counterexamples:
        if item.source_id not in known_source_ids:
            errors.append(f"unknown counterexample source: {item.source_id}")

    reviewed_evidence = [
        item for item in report.evidence
        if item.review_status is ReviewStatus.REVIEWED
    ]
    reviewed_checks = [
        item for item in report.checks
        if item.review_status is ReviewStatus.REVIEWED
    ]
    reviewed_counterexamples = [
        item for item in report.counterexamples
        if item.review_status is ReviewStatus.REVIEWED
    ]

    if report.conclusion is Conclusion.SUPPORTED_WITHIN_SCOPE:
        if not reviewed_evidence:
            errors.append("supported conclusion requires reviewed evidence")
        if not report.checks or len(reviewed_checks) != len(report.checks):
            errors.append("supported conclusion requires every check to be reviewed")
        if any(item.status is not CheckStatus.PASSED for item in report.checks):
            errors.append("supported conclusion cannot contain failed, inconclusive, or unrun checks")
        if not any(item.status is CheckStatus.PASSED for item in report.checks):
            errors.append("supported conclusion requires at least one passed check")

    if report.conclusion is Conclusion.CONTRADICTED:
        reviewed_failed_checks = [
            item for item in reviewed_checks if item.status is CheckStatus.FAILED
        ]
        if not reviewed_counterexamples and not reviewed_failed_checks:
            errors.append(
                "contradicted conclusion requires a reviewed counterexample "
                "or a reviewed failed check"
            )

    if errors:
        raise ReportValidationError(errors)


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
