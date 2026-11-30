# AST-RI RI-03 — Evidence-Linked Stress-Test Reports

**Status:** Initial report-schema prototype  
**Version:** 0.1.0  
**Domain:** Theoretical physics only

RI-03 defines a typed, auditable record for a bounded theoretical-physics claim and the evidence, assumptions, checks, counterexamples, limitations, and conclusion associated with its review.

It is a report-integrity layer. It does not autonomously perform physics, authenticate source documents, verify derivations, or determine physical truth.

## Install

```bash
python -m pip install -e .
```

Python 3.10+; standard library only.

## Report contents

- Target claim and source identifiers.
- Evidence quotations with source locators and optional links to reviewed claim/equation records.
- Explicit/inferred assumption references; inferred assumptions require a rationale.
- Check records with method, status, evidence dependencies, limitations, tool/version, and reproducibility reference.
- Counterexample records with provenance and review status.
- Conclusion state and rationale.
- Input-manifest digest and generator version.

## Conclusion semantics

- `supported_within_scope`: requires reviewed evidence, at least one check, every check reviewed, and every check marked passed. This means only that the recorded checks support the bounded statement within their declared scope; it is not a proof of physical truth.
- `contradicted`: requires at least one reviewed counterexample or a reviewed failed check.
- `insufficient_evidence`: a valid abstention state; it does not require artificial positive findings.
- `not_assessed`: the default state for work not yet evaluated.

The validator rejects unknown source/claim/equation/assumption IDs and broken check-to-evidence links. Callers must supply known-ID sets from their registry.

## Minimal use

```python
from ast_ri_reports import (
    CheckRecord, CheckStatus, Conclusion, EvidenceRecord,
    ReviewStatus, StressTestReport, manifest_digest, validate_report,
)

evidence = EvidenceRecord(
    evidence_id="ev_001",
    source_id="src_from_ri01",
    locator="Section 2, equation 4",
    quotation="Exact quotation checked against the source.",
    linked_claim_id="clm_from_ri02",
    review_status=ReviewStatus.REVIEWED,
)

check = CheckRecord(
    check_id="chk_001",
    method="A specified independent calculation",
    status=CheckStatus.PASSED,
    result_summary="The stated identity holds under the listed assumptions.",
    evidence_ids=("ev_001",),
    limitations="Algebraic consistency only; no physical interpretation tested.",
    tool_name="SymPy",
    tool_version="record the exact installed version",
    reproducibility_ref="path or immutable artifact identifier",
    review_status=ReviewStatus.REVIEWED,
)

report = StressTestReport(
    report_id="rpt_001",
    target_claim_id="clm_from_ri02",
    target_source_id="src_from_ri01",
    target_statement="A precisely scoped claim.",
    assumptions=(),
    evidence=(evidence,),
    checks=(check,),
    counterexamples=(),
    conclusion=Conclusion.SUPPORTED_WITHIN_SCOPE,
    conclusion_rationale="Explain exactly what the check supports and what it does not.",
    input_manifest_sha256=manifest_digest(
        source_digests=["sha256-of-each-input"],
        record_ids=["clm_from_ri02"],
    ),
)

validate_report(
    report,
    known_source_ids={"src_from_ri01"},
    known_claim_ids={"clm_from_ri02"},
    known_equation_ids=set(),
    known_assumption_ids=set(),
)
print(report.canonical_json())
```

The manifest helper hashes sorted identifiers and caller-supplied source digests. It does not itself read, hash, or authenticate source files. The caller is responsible for recording correct digests and immutable artifact references.

## Important limitations

- The validator checks internal consistency and conclusion prerequisites, not the truth of evidence quotations or source authenticity.
- A `passed` check is only as reliable as its method, implementation, assumptions, and independent review.
- The package does not parse equations, run symbolic/numerical calculations, prove theorems, search for counterexamples, or conduct novelty review.
- A report can be structurally valid and scientifically wrong. Independent domain-expert scrutiny remains necessary.
- This milestone is software infrastructure, not a theoretical-physics result.

## Tests

```bash
python -m unittest discover -s tests -v
```
