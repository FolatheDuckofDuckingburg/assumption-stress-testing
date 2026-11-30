# AST-RI RI-04 — Conservative Symbolic Identity Checking

**Status:** Initial mathematical-verification primitive  
**Version:** 0.1.0  
**Domain:** Theoretical physics only

RI-04 adds a narrowly scoped symbolic checker for equalities between arithmetic expressions. It is the first executable mathematics component in AST-RI; it is not a general theorem prover or an autonomous physics engine.

## Scope

The checker accepts integer constants, named symbols, unary signs, addition, subtraction, multiplication, division, parentheses, and integer powers from -12 through 12. It rejects function calls, attributes, indexing, comparisons, decimal literals, and unsupported syntax. Input is parsed through Python's AST and converted node-by-node; it is never passed to `eval` or `sympify` as source text.

## Install and test

```bash
python -m pip install -e .
python -m unittest discover -s tests -v
```

Python 3.10+; SymPy 1.12 or later, below 2.0.

## Result semantics

- `symbolically_identical`: exact symbolic cancellation establishes an identity in the rational-function field represented by the accepted grammar, on the domain where recorded denominator restrictions hold.
- `counterexample_found`: an exact rational assignment makes the two sides unequal. This refutes a universal identity.
- `undetermined`: symbolic cancellation did not establish identity and the bounded sample search found no counterexample. This is not evidence of equality.

The deterministic sample search uses caller-supplied rational values (default `-3, -2, -1, 1, 2, 3`) and examines at most 4096 assignments. It supports at most 15 sample values and 16 symbols. Assignments that encounter undefined expressions are skipped. A finite search cannot prove identity.

## Provenance

Every result records the caller-supplied equation ID, source ID, source locator, exact input SHA-256, original equation text, symbolic method, normalized difference, domain restrictions, symbols, any exact counterexample, and SymPy version. The caller must ensure that IDs and locators refer to reviewed RI-01/RI-02 records.

## Example

```python
from ast_ri_symbolic import check_equation_identity

result = check_equation_identity(
    "(x + 1) * (x - 1) = x**2 - 1",
    equation_id="eq_from_ri02",
    source_id="src_from_ri01",
    locator="Section 2, equation 4",
)
print(result.status.value)  # symbolically_identical
```

## Limitations

- This is algebraic identity checking, not proof of a derivation's correctness or a physical claim.
- The rational-function interpretation excludes points where any recorded denominator is zero.
- No units, tensor indices, coordinate conventions, boundary conditions, differential operators, integrals, matrices, or physical assumptions are modeled.
- The checker does not prove that the source equation was transcribed correctly.
- Symbolic simplification is delegated to SymPy; results record the installed version and should be independently reviewed for consequential work.
- No claim of novelty, physical validity, or discovery follows from a successful identity check.


## Exact differentiation checks

RI-04 also exposes `check_derivative_identity` for formal derivatives of expressions in the same restricted arithmetic grammar.

```python
from ast_ri_symbolic import check_derivative_identity

result = check_derivative_identity(
    "x**3",
    "3*x**2",
    variable="x",
    equation_id="eq_from_ri02",
    source_id="src_from_ri01",
    locator="Section 3, equation 8",
)
print(result.status.value)  # symbolically_identical
```

The checker differentiates the supplied expression symbolically, compares the result with the claimed derivative by exact rational-function cancellation, and can search for exact rational counterexamples. It records the source identifiers, locator, input digest, expected derivative, domain restrictions, and SymPy version. A bounded search that finds no disagreement returns `undetermined`, not proof.

The derivative adapter is still limited to the accepted arithmetic grammar. It does not support trigonometric, exponential, logarithmic, implicit, partial, or tensor calculus, nor does it verify boundary conditions or physical interpretation.
