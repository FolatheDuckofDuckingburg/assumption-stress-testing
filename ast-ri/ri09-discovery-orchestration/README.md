# AST-RI RI-09 — Human-Gated Discovery Orchestration

**Status:** Initial end-to-end workflow coordinator  
**Version:** 0.1.0  
**Domain:** Theoretical physics only

RI-09 coordinates research-direction proposals, mathematical conjecture candidates, and bounded counterexample searches.

## Install

From the repository root:

```bash
python -m pip install -e ast-ri/ri06-research-directions
python -m pip install -e ast-ri/ri08-falsification
python -m pip install -e ast-ri/ri09-discovery-orchestration
python -m unittest discover -s ast-ri/ri09-discovery-orchestration/tests -v
```

## Human input gates

The pipeline deliberately does not let the language model invent missing mathematics or admissible sample domains. The caller supplies:

- `conjecture_context_factory(proposal)`: returns a reviewed `ConjectureBrief` or `None`.
- `falsification_target_factory(conjecture)`: returns a `FalsificationTarget` or `None`.

Returning `None` records an explicit pending state. A target must preserve the conjecture ID, statement, domain, and only use evidence/assumption IDs attached to that conjecture.

## Outcome semantics

- `awaiting_human_input`: mathematical context or a supported falsification target is still needed.
- `counterexample_found`: an exact rational sample point violates the relation; check domain admissibility.
- `finite_search_no_counterexample`: the finite grid was exhausted without a counterexample. This is not proof.
- `search_incomplete`: the assignment budget ended before the grid was exhausted.
- `no_valid_samples`: all tested assignments made an expression undefined.

There is intentionally no `discovery_confirmed` or `theorem_proved` state.

## Limitations

- This coordinates candidate generation and bounded falsification; it is not an autonomous physicist or proof system.
- Model-generated proposals and conjectures may be false, already known, or ill-posed.
- Source authenticity, literature novelty, physical consistency, dimensions, tensor equations, and empirical implications require separate review.
- A finite exact-rational search can refute a universal statement when it finds an admissible counterexample; it cannot prove the statement when none is found.
- Human review remains required at every scientific decision point.
