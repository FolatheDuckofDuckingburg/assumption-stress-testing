# AST-RI RI-05 — Provenance-Preserving Derivation Records

**Status:** Initial derivation-record schema  
**Version:** 0.1.0  
**Domain:** Theoretical physics only

RI-05 introduces structured records for mathematical derivations: premises, ordered steps, dependencies, assumptions, verification state, conclusion step, limitations, and an input-manifest digest. It is a provenance and workflow layer, not a derivation engine.

## Install and test

```bash
python -m pip install -e .
python -m unittest discover -s tests -v
```

Python 3.10+; standard library only.

## Record semantics

- Premises distinguish established results, assumptions, definitions, conjectures, and derived results. A sourced premise includes its source ID and locator.
- Each step records its operation, inputs, output, justification, assumptions, and verification metadata.
- Step states are `not_checked`, `passed`, `failed`, and `inconclusive`.
- Derivation states are `draft`, `in_progress`, `complete`, and `rejected`.
- A complete record requires reviewed premises, every step marked passed, a valid conclusion step, and explicit limitations.
- A rejected record requires at least one failed step.

The validator enforces unique identifiers, known source/claim/equation references, ordered dependencies, and conservative completion requirements. It does not verify that a mathematical transformation is valid. The status fields are assertions supplied by the caller and require independent review.

## Minimal example

```python
from ast_ri_derivations import (
    DerivationRecord, DerivationStatus, DerivationStep, EpistemicKind,
    PremiseRecord, ReviewStatus, StepStatus, manifest_digest,
    validate_derivation,
)

premise = PremiseRecord(
    premise_id="premise_1",
    statement="A sourced mathematical premise.",
    kind=EpistemicKind.ESTABLISHED_RESULT,
    source_id="src_from_ri01",
    locator="Section 2, equation 4",
    review_status=ReviewStatus.REVIEWED,
)
step = DerivationStep(
    step_id="step_1",
    statement="Apply a stated algebraic transformation.",
    operation="algebraic_rewrite",
    input_refs=("premise_1",),
    output="A derived expression.",
    justification="Record the rule and any required conditions.",
    status=StepStatus.NOT_CHECKED,
)
record = DerivationRecord(
    derivation_id="drv_001",
    target_statement="A bounded target statement.",
    premises=(premise,),
    steps=(step,),
    conclusion_step_id="step_1",
    status=DerivationStatus.IN_PROGRESS,
    limitations=("The transformation has not yet been verified.",),
    input_manifest_sha256=manifest_digest(
        source_digests=["source-sha256"],
        record_ids=["premise_1", "step_1"],
    ),
)
validate_derivation(
    record,
    known_source_ids={"src_from_ri01"},
    known_claim_ids=set(),
    known_equation_ids=set(),
)
```

## Limitations

- RI-05 does not derive equations, execute transformations, prove theorems, or check physical consistency.
- A `passed` step is only a recorded verification assertion; this package does not authenticate the verifier or its artifact.
- A structurally complete derivation may still be mathematically invalid or physically irrelevant.
- The schema does not define a universal logic or transformation calculus. Those must be supplied by later, theory-appropriate verification adapters.
- No novelty or discovery claim follows from creating a derivation record.
