"""AST-RI RI-08: bounded exact-rational counterexample search."""

from .engine import (
    FalsificationResult,
    FalsificationSyntaxError,
    FalsificationTarget,
    SampleDomain,
    SearchStatus,
    search_counterexamples,
)

__all__ = [
    "FalsificationResult",
    "FalsificationSyntaxError",
    "FalsificationTarget",
    "SampleDomain",
    "SearchStatus",
    "search_counterexamples",
]
