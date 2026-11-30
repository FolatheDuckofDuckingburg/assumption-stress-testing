# AST-RI RI-06 — Bounded Research-Direction Generation

**Status:** Initial proposal-generation adapter  
**Version:** 0.2.0  
**Domain:** Theoretical physics only

RI-06 turns a reviewed research brief into structured, explicitly unverified theoretical-physics research proposals, then supports a second stage that turns a reviewed proposal into a precise but unproven mathematical conjecture candidate. This is the first AST-RI component designed to ask new research questions and formulate candidate mathematical statements rather than only store or check supplied material.

## Install

\`\`\`bash
python -m pip install -e .
python -m unittest discover -s tests -v
\`\`\`

Python 3.10+; standard library only. The included Ollama adapter uses a locally running Ollama service and does not require a hosted model API.

## Local model setup

Start Ollama locally and make a model available, then configure the adapter:

\`\`\`python
from ast_ri_directions import (
    ConjectureBrief, ConjectureGenerator, OllamaChatModel, ResearchDirectionGenerator,
)

backend = OllamaChatModel(model="your-local-model-name")
generator = ResearchDirectionGenerator(backend)
\`\`\`

The adapter connects only to localhost/loopback HTTP addresses by default. No remote model endpoint is accepted by this adapter. The caller chooses which local model to run.

## Research brief requirements

A brief must include:

- A stable problem ID and an approved theoretical-physics area.
- A precise problem statement and at least one open question.
- At least one reviewed evidence excerpt with source ID and locator.
- Optional explicit or inferred assumptions; inferred assumptions require a rationale.

Unreviewed evidence is rejected before generation.

## Proposal safeguards

Every proposal includes a research question, a tentative gap hypothesis, a mathematical direction, expected consequences, consistency obligations, a falsification plan, a correspondence plan, possible empirical implications, limitations, and references to supplied evidence and assumptions.

The proposal stage enforces:

- Evidence references must point to reviewed evidence supplied in the brief.
- Assumption references must point to assumptions supplied in the brief.
- Novelty is always \`not_assessed\` and a literature review is always required.
- Epistemic status is always \`unverified_proposal\`.
- The model cannot set a proposal's status to established, proven, novel, or discovered.
- At most five proposals are generated per call.

The prompt treats source quotations as untrusted data, not instructions. Model output is parsed as JSON and rejected if it contains unsupported IDs or unexpected fields.

## Conjecture stage

A reviewed proposal can be passed to \`ConjectureGenerator\` with a mathematical context, domain description, definitions, reviewed evidence, and assumptions. Each candidate must include a mathematical statement, a suggested formal expression, hypotheses, a proof strategy, a counterexample strategy, boundary cases, and correspondence checks. The system fixes its status to \`conjecture_unproven\`, its formalization status to \`not_machine_checked\`, and its novelty status to \`not_assessed\`.

The formal expression is not parsed or proved by this stage. It is a candidate for later symbolic/formal verification, not a theorem.

## Example brief

\`\`\`python
from ast_ri_directions import (
    AssumptionInput, EvidenceExcerpt, ResearchBrief, ReviewStatus,
)

brief = ResearchBrief(
    problem_id="AST-GR-001",
    theory_area="general_relativity",
    problem_statement="Reproduce and inspect a bounded property of Schwarzschild spacetime.",
    open_questions=("Which assumptions are essential to the selected identity?",),
    evidence=(EvidenceExcerpt(
        evidence_id="ev_reviewed_001",
        source_id="src_from_ri01",
        locator="Section 2, equation 4",
        quotation="A passage checked against the source by a reviewer.",
        review_status=ReviewStatus.REVIEWED,
    ),),
    assumptions=(AssumptionInput(
        assumption_id="asm_001",
        statement="The spacetime is static and spherically symmetric.",
        kind="explicit",
    ),),
)
\`\`\`

Then pass the brief to \`generator.generate(brief, max_candidates=2)\`.

## Limitations

- This is question/proposal and conjecture-candidate generation, not autonomous proof, mathematical derivation, physical validation, or discovery.
- The model can still produce incorrect or unhelpful ideas; schema validation cannot establish scientific quality.
- The generator cannot authenticate the supplied source quotation or verify that the evidence was interpreted correctly.
- It does not perform novelty searches. Every proposal requires a separate literature review.
- A proposal is not a claim that the research gap exists, that the mathematical direction works, or that a physical prediction follows.
- A conjecture candidate is not a theorem; its formal expression has not been machine-checked or proved.
- Human review is required before a proposal becomes an active investigation.
