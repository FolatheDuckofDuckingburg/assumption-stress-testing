"""AST-RI RI-06: bounded theoretical-physics research proposals and conjectures."""

from .conjectures import ConjectureBrief, ConjectureCandidate, ConjectureGenerator
from .generator import ModelBackend, ModelBackendError, OllamaChatModel, ResearchDirectionGenerator
from .models import (
    AssumptionInput,
    EvidenceExcerpt,
    ResearchBrief,
    ResearchProposal,
    ReviewStatus,
    proposal_from_payload,
    proposal_id,
)

__all__ = [
    "AssumptionInput",
    "ConjectureBrief",
    "ConjectureCandidate",
    "ConjectureGenerator",
    "EvidenceExcerpt",
    "ModelBackend",
    "ModelBackendError",
    "OllamaChatModel",
    "ResearchBrief",
    "ResearchDirectionGenerator",
    "ResearchProposal",
    "ReviewStatus",
    "proposal_from_payload",
    "proposal_id",
]
