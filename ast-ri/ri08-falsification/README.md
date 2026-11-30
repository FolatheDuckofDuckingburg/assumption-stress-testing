# AST-RI RI-08 — Bounded Exact-Rational Falsification

**Status:** Initial finite-grid counterexample search  
**Version:** 0.1.0  
**Domain:** Theoretical physics; restricted arithmetic subproblems only

RI-08 tests a machine-readable arithmetic form of a conjecture against a finite grid of exact rational sample points. It can find counterexamples to universal equalities or inequalities within the caller-declared sample domain. It cannot prove a conjecture.

## Install and test

```bash
python -m pip install -e .
python -m unittest discover -s tests -v
```

Python 3.10+; standard library only.

## Supported target syntax

- Relations: `=`, `<`, `<=`, `>`, `>=`.
- Expressions: integer constants, named variables, unary signs, `+`, `-`, `*`, `/`, and integer powers from -12 through 12.
- Sample values: exact rational strings such as `"-2"`, `"1/2"`, or `"3"`.
- Up to 15 values per variable and a configurable maximum of 100,000 assignments (default 4,096).

Function calls, attributes, indexing, decimals, arbitrary exponents, and unsupported syntax are rejected. Expressions are parsed with Python's AST and evaluated node-by-node using `fractions.Fraction`; no source text is evaluated as Python code.

## Example

```python
from ast_ri_falsification import (
    FalsificationTarget, SampleDomain, search_counterexamples,
)

target = FalsificationTarget(
    conjecture_id="conj_001",
    statement="For every real x, x**2 >= x.",
    mathematical_domain="The real line.",
    sample_domain_rationale="The finite rational sample points are selected from the declared real domain.",
    left_expression="x**2",
    relation=">=",
    right_expression="x",
    domains=(SampleDomain("x", ("0", "1/2", "1")),),
    evidence_refs=("ev_reviewed_001",),
)
result = search_counterexamples(target)
print(result.status.value)  # counterexample_found
```

## Result semantics

- `counterexample_found`: an exact rational assignment violates the relation. This refutes a universal claim if the supplied sample assignment is inside the declared domain.
- `no_counterexample_found`: every point in the finite grid was valid and satisfied the relation. This is not a proof.
- `search_incomplete`: the assignment budget was exhausted before the finite grid was fully examined, with no counterexample found.
- `no_valid_samples`: every attempted point made at least one expression undefined.

The result records the target SHA-256, number of attempted/valid/skipped assignments, whether the grid was exhausted, any exact counterexample, and engine version.

## Limitations

- The caller must ensure sample values satisfy the mathematical domain; the engine does not infer physical admissibility from prose.
- A finite grid can miss counterexamples, including counterexamples outside the sampled region.
- A successful finite search never establishes a theorem.
- The supported arithmetic grammar cannot represent tensors, derivatives, integrals, matrices, trigonometric functions, or most theoretical-physics expressions.
- It does not validate the conjecture's transcription, assumptions, physical interpretation, or novelty.
- Use formal proof systems and theory-specific analysis for proof obligations; use this engine only as a bounded falsification aid.
