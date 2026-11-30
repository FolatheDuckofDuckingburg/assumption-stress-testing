import unittest

from ast_ri_falsification import (
    FalsificationSyntaxError,
    FalsificationTarget,
    SampleDomain,
    SearchStatus,
    search_counterexamples,
)


def target(left="x**2", relation=">=", right="0", values=("-2", "-1", "0", "1", "2"), **kwargs):
    return FalsificationTarget(
        conjecture_id="conj_test",
        statement="A test conjecture.",
        mathematical_domain="The declared rational sample subset of the real line.",
        sample_domain_rationale="All sample values are admissible for this test fixture.",
        left_expression=left,
        relation=relation,
        right_expression=right,
        domains=(SampleDomain("x", values),) if "x" in (left + right) else (),
        evidence_refs=("ev_test",),
        **kwargs,
    )


class FalsificationTests(unittest.TestCase):
    def test_finds_exact_counterexample_for_inequality(self):
        result = search_counterexamples(target("x**2", ">=", "x", values=("0", "1/2", "1")))
        self.assertIs(result.status, SearchStatus.COUNTEREXAMPLE_FOUND)
        self.assertEqual(result.counterexample, (("x", "1/2"),))
        self.assertEqual(result.evaluated_left, "1/4")
        self.assertEqual(result.evaluated_right, "1/2")

    def test_no_counterexample_is_not_a_proof(self):
        result = search_counterexamples(target("x**2", ">=", "0"))
        self.assertIs(result.status, SearchStatus.NO_COUNTEREXAMPLE_FOUND)
        self.assertTrue(result.search_exhaustive)
        self.assertEqual(result.valid_assignments, 5)
        self.assertTrue(any("does not establish" in item for item in result.limitations))

    def test_search_budget_exhaustion_is_explicit(self):
        multi = FalsificationTarget(
            conjecture_id="conj_multi", statement="x^2+y^2 >= 0", mathematical_domain="R^2",
            sample_domain_rationale="All grid points are in R^2.",
            left_expression="x**2 + y**2", relation=">=", right_expression="0",
            domains=(SampleDomain("x", ("-1", "0", "1")), SampleDomain("y", ("-1", "0", "1"))),
            evidence_refs=("ev_1",),
        )
        result = search_counterexamples(multi, max_assignments=2)
        self.assertIs(result.status, SearchStatus.SEARCH_INCOMPLETE)
        self.assertFalse(result.search_exhaustive)
        self.assertEqual(result.attempted_assignments, 2)

    def test_all_undefined_samples_are_reported(self):
        result = search_counterexamples(target("1/x", ">", "0", values=("0",)))
        self.assertIs(result.status, SearchStatus.NO_VALID_SAMPLES)
        self.assertEqual(result.skipped_undefined, 1)

    def test_undefined_points_are_skipped_before_counterexample(self):
        result = search_counterexamples(target("1/x", ">", "0", values=("0", "-1", "1")))
        self.assertIs(result.status, SearchStatus.COUNTEREXAMPLE_FOUND)
        self.assertEqual(result.counterexample, (("x", "-1"),))
        self.assertEqual(result.skipped_undefined, 1)

    def test_exact_rational_samples(self):
        result = search_counterexamples(target("x", "=", "1/2", values=("1/2", "2/3")))
        self.assertIs(result.status, SearchStatus.COUNTEREXAMPLE_FOUND)
        self.assertEqual(result.counterexample, (("x", "2/3"),))

    def test_constant_target_needs_no_sample_domains(self):
        constant = FalsificationTarget(
            conjecture_id="conj_const", statement="2+2=5", mathematical_domain="Constants",
            sample_domain_rationale="No variables are present.", left_expression="2+2", relation="=",
            right_expression="5", domains=(), evidence_refs=("ev_1",),
        )
        result = search_counterexamples(constant)
        self.assertIs(result.status, SearchStatus.COUNTEREXAMPLE_FOUND)
        self.assertEqual(result.total_assignments, 1)

    def test_all_supported_relations(self):
        cases = [("x", "<", "0", SearchStatus.COUNTEREXAMPLE_FOUND),
                 ("x", "<=", "1", SearchStatus.NO_COUNTEREXAMPLE_FOUND),
                 ("x", ">", "0", SearchStatus.COUNTEREXAMPLE_FOUND),
                 ("x", ">=", "0", SearchStatus.NO_COUNTEREXAMPLE_FOUND),
                 ("x", "=", "0", SearchStatus.COUNTEREXAMPLE_FOUND)]
        for left, relation, right, expected in cases:
            with self.subTest(relation=relation):
                result = search_counterexamples(target(left, relation, right, values=("0", "1")))
                self.assertIs(result.status, expected)

    def test_rejects_function_calls(self):
        with self.assertRaises(FalsificationSyntaxError):
            search_counterexamples(target("sin(x)", "=", "0"))

    def test_rejects_attribute_access(self):
        with self.assertRaises(FalsificationSyntaxError):
            search_counterexamples(target("x.real", "=", "0"))

    def test_rejects_decimal_literals(self):
        with self.assertRaises(FalsificationSyntaxError):
            search_counterexamples(target("x", "=", "0.5"))

    def test_rejects_noninteger_exponents(self):
        with self.assertRaises(FalsificationSyntaxError):
            search_counterexamples(target("x**y", "=", "1", values=("1",)))

    def test_rejects_large_exponents(self):
        with self.assertRaises(FalsificationSyntaxError):
            search_counterexamples(target("x**13", "=", "1"))

    def test_sample_domains_must_match_symbols(self):
        with self.assertRaisesRegex(ValueError, "exactly match"):
            search_counterexamples(target("x+y", "=", "0"))

    def test_duplicate_sample_domains_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "unique"):
            FalsificationTarget(
                conjecture_id="c", statement="s", mathematical_domain="d", sample_domain_rationale="r",
                left_expression="x+y", relation="=", right_expression="0",
                domains=(SampleDomain("x", ("0",)), SampleDomain("x", ("1",))),
                evidence_refs=("ev",),
            )

    def test_invalid_sample_fraction_is_rejected(self):
        with self.assertRaises(ValueError):
            SampleDomain("x", ("1/0",))

    def test_sample_domain_values_must_be_unique_after_normalization(self):
        with self.assertRaisesRegex(ValueError, "unique after"):
            SampleDomain("x", ("1/2", "2/4"))

    def test_assignment_budget_is_bounded(self):
        with self.assertRaises(ValueError):
            search_counterexamples(target(), max_assignments=100001)
        with self.assertRaises(ValueError):
            search_counterexamples(target(), max_assignments=True)

    def test_target_digest_and_serialization(self):
        result = search_counterexamples(target())
        self.assertEqual(len(result.target_sha256), 64)
        self.assertIn(result.status.value, result.canonical_json())

    def test_sample_values_are_exact_strings(self):
        with self.assertRaises(ValueError):
            SampleDomain("x", ("0.5",))


if __name__ == "__main__":
    unittest.main()
