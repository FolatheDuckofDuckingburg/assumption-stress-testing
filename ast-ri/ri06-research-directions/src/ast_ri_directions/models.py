"""Typed, provenance-constrained theoretical-physics research proposals."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
import hashlib
import json


THEORETICAL_PHYSICS_AREAS = frozenset({
    "general_relativity",
    "black_hole_physics",
    "quantum_gravity",
    "causal_set_theory",
    "quantum_field_theory",
    "foundations_of_quantum_mechanics",
    "cosmology",
    "theoretical_particle_physics",
    "string_theory",
    "mathematical_physics",
})


class ReviewStatus(str, Enum):
    UNREVIEWED = "unreviewed"
    REVIEWED = "reviewed"


@dataclass(frozen=True, slots=True)
class EvidenceExcerpt:
    evidence_id: str
    source_id: str
    locator: str
    quotation: str
    review_status: ReviewStatus = ReviewStatus.REVIEWED

    def __post_init__(self) -> None:
        for name in ("evidence_id", "source_id", "locator", "quotation"):
            _required(getattr(self, name), name)
        object.__setattr__(self, "review_status", ReviewStatus(self.review_status))
        if self.review_status is not ReviewStatus.REVIEWED:
            raise ValueError("Research briefs may include only reviewed evidence excerpts.")


@dataclass(frozen=True, slots=True)
class AssumptionInput:
    assumption_id: str
    statement: str
    kind: str
    rationale: str = ""

    def __post_init__(self) -> None:
        _required(self.assumption_id, "assumption_id")
        _required(self.statement, "statement")
        if self.kind not in {"explicit", "inferred"}:
            raise ValueError("Assumption kind must be 'explicit' or 'inferred'.")
        if self.kind == "inferred" and not self.rationale.strip():
            raise ValueError("Inferred assumptions require a rationale.")


@dataclass(frozen=True, slots=True)
class ResearchBrief:
    problem_id: str
    theory_area: str
    problem_statement: str
    open_questions: tuple[str, ...]
    evidence: tuple[EvidenceExcerpt, ...]
    assumptions: tuple[AssumptionInput, ...] = ()

    def __post_init__(self) -> None:
        _required(self.problem_id, "problem_id")
        _required(self.problem_statement, "problem_statement")
        if self.theory_area not in THEORETICAL_PHYSICS_AREAS:
            raise ValueError("theory_area must be an approved theoretical-physics area.")
        if not isinstance(self.open_questions, tuple) or not self.open_questions or any(
            not isinstance(item, str) or not item.strip() for item in self.open_questions
        ):
            raise ValueError("open_questions must be a non-empty tuple of non-empty strings.")
        if not isinstance(self.evidence, tuple) or not self.evidence:
            raise ValueError("At least one reviewed evidence excerpt is required in a tuple.")
        if not isinstance(self.assumptions, tuple):
            raise ValueError("assumptions must be a tuple.")
        evidence_ids = [item.evidence_id for item in self.evidence]
        assumption_ids = [item.assumption_id for item in self.assumptions]
        if len(evidence_ids) != len(set(evidence_ids)):
            raise ValueError("Evidence identifiers must be unique in a research brief.")
        if len(assumption_ids) != len(set(assumption_ids)):
            raise ValueError("Assumption identifiers must be unique in a research brief.")


@dataclass(frozen=True, slots=True)
class ResearchProposal:
    proposal_id: str
    problem_id: str
    theory_area: str
    problem_gap_hypothesis: str
    research_question: str
    mathematical_direction: str
    expected_consequences: tuple[str, ...]
    consistency_obligations: tuple[str, ...]
    falsification_plan: tuple[str, ...]
    correspondence_plan: tuple[str, ...]
    possible_empirical_implications: str
    evidence_refs: tuple[str, ...]
    assumption_refs: tuple[str, ...]
    limitations: tuple[str, ...]
    epistemic_status: str = "unverified_proposal"
    novelty_status: str = "not_assessed"
    literature_review_required: bool = True

    def __post_init__(self) -> None:
        for name in (
            "proposal_id", "problem_id", "theory_area", "problem_gap_hypothesis",
            "research_question", "mathematical_direction", "possible_empirical_implications",
        ):
            _required(getattr(self, name), name)
        if self.theory_area not in THEORETICAL_PHYSICS_AREAS:
            raise ValueError("Proposal theory_area must be an approved theoretical-physics area.")
        for name in (
            "expected_consequences", "consistency_obligations", "falsification_plan",
            "correspondence_plan", "limitations", "evidence_refs",
        ):
            values = getattr(self, name)
            if not isinstance(values, tuple) or not values or any(
                not isinstance(item, str) or not item.strip() for item in values
            ):
                raise ValueError(f"{name} must be a tuple containing at least one non-empty string.")
        if not isinstance(self.assumption_refs, tuple) or any(
            not isinstance(item, str) or not item.strip() for item in self.assumption_refs
        ):
            raise ValueError("assumption_refs must be a tuple of non-empty strings.")
        if len(self.evidence_refs) != len(set(self.evidence_refs)):
            raise ValueError("evidence_refs must be unique.")
        if len(self.assumption_refs) != len(set(self.assumption_refs)):
            raise ValueError("assumption_refs must be unique.")
        if self.epistemic_status != "unverified_proposal":
            raise ValueError("Generated proposals must remain unverified_proposal.")
        if self.novelty_status != "not_assessed" or self.literature_review_required is not True:
            raise ValueError("Novelty must remain unassessed until a separate literature review.")

    def to_dict(self) -> dict:
        return asdict(self)

    def canonical_json(self) -> str:
        return json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))


def proposal_id(problem_id: str, research_question: str) -> str:
    payload = f"{problem_id}\0{research_question.strip()}".encode("utf-8")
    return "prop_" + hashlib.sha256(payload).hexdigest()[:16]


def proposal_from_payload(payload: dict, brief: ResearchBrief) -> ResearchProposal:
    expected = {
        "problem_gap_hypothesis", "research_question", "mathematical_direction",
        "expected_consequences", "consistency_obligations", "falsification_plan",
        "correspondence_plan", "possible_empirical_implications", "evidence_refs",
        "assumption_refs", "limitations",
    }
    if not isinstance(payload, dict) or set(payload) != expected:
        raise ValueError("Proposal JSON must contain exactly the documented fields.")
    evidence_refs = _string_tuple(payload["evidence_refs"], "evidence_refs")
    assumption_refs = _string_tuple(payload["assumption_refs"], "assumption_refs", allow_empty=True)
    known_evidence = {item.evidence_id for item in brief.evidence}
    known_assumptions = {item.assumption_id for item in brief.assumptions}
    unknown_evidence = set(evidence_refs) - known_evidence
    unknown_assumptions = set(assumption_refs) - known_assumptions
    if unknown_evidence:
        raise ValueError(f"Proposal references evidence not supplied in the reviewed brief: {sorted(unknown_evidence)}")
    if unknown_assumptions:
        raise ValueError(f"Proposal references assumptions not supplied in the brief: {sorted(unknown_assumptions)}")
    question = _required(payload["research_question"], "research_question")
    return ResearchProposal(
        proposal_id=proposal_id(brief.problem_id, question),
        problem_id=brief.problem_id,
        theory_area=brief.theory_area,
        problem_gap_hypothesis=_required(payload["problem_gap_hypothesis"], "problem_gap_hypothesis"),
        research_question=question,
        mathematical_direction=_required(payload["mathematical_direction"], "mathematical_direction"),
        expected_consequences=_string_tuple(payload["expected_consequences"], "expected_consequences"),
        consistency_obligations=_string_tuple(payload["consistency_obligations"], "consistency_obligations"),
        falsification_plan=_string_tuple(payload["falsification_plan"], "falsification_plan"),
        correspondence_plan=_string_tuple(payload["correspondence_plan"], "correspondence_plan"),
        possible_empirical_implications=_required(payload["possible_empirical_implications"], "possible_empirical_implications"),
        evidence_refs=evidence_refs,
        assumption_refs=assumption_refs,
        limitations=_string_tuple(payload["limitations"], "limitations"),
    )


def _string_tuple(value, field_name: str, allow_empty: bool = False) -> tuple[str, ...]:
    if not isinstance(value, list) or (not allow_empty and not value):
        raise ValueError(f"{field_name} must be a JSON array" + ("." if allow_empty else " with at least one item."))
    if any(not isinstance(item, str) or not item.strip() for item in value):
        raise ValueError(f"{field_name} items must be non-empty strings.")
    return tuple(item.strip() for item in value)


def _required(value: str, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string.")
    return value.strip()
