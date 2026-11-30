import unittest

from ast_ri_symbolic import (
    EquationSyntaxError,
    IdentityStatus,
    check_derivative_identity,
    check_equation_identity,
)


class SymbolicIdentityTests(unittest.TestCase):
    def check(self, equation, **kwargs):
        return check_equation_identity(
            equation,
            equation_id="eq_test",
            source_id="src_test",
            locator="test fixture",
            **kwargs,
        )

    def test_polynomial_identity(self):
        result = self.check("(x + 1) * (x - 1) = x**2 - 1")
        self.assertIs(result.status, IdentityStatus.IDENTICAL)
        self.assertEqual(result.normalized_difference, "0")

    def test_rational_identity_records_domain_restriction(self):
        result = self.check("x / x = 1")
        self.assertIs(result.status, IdentityStatus.IDENTICAL)
        self.assertEqual(result.domain_restrictions, ("(x) != 0",))

    def test_negative_power_records_domain_restriction(self):
        result = self.check("x**-1 = 1/x")
        self.assertIs(result.status, IdentityStatus.IDENTICAL)
        self.assertTrue(result.domain_restrictions)

    def test_exact_rational_counterexample(self):
        result = self.check("x**2 = x + 1")
        self.assertIs(result.status, IdentityStatus.COUNTEREXAMPLE)
        self.assertTrue(result.counterexample)

    def test_undetermined_is_not_promoted_to_identity(self):
        result = self.check("x**2 = 1", sample_values=(1, -1))
        self.assertIs(result.status, IdentityStatus.UNDETERMINED)

    def test_sample_search_skips_points_outside_original_domain(self):
        result = self.check("x / x = 2", sample_values=(0, 2))
        self.assertIs(result.status, IdentityStatus.COUNTEREXAMPLE)
        self.assertEqual(result.counterexample, (("x", "2"),))

    def test_constant_inequality(self):
        result = self.check("2 + 2 = 5")
        self.assertIs(result.status, IdentityStatus.COUNTEREXAMPLE)

    def test_rejects_function_calls(self):
        with self.assertRaises(EquationSyntaxError):
            self.check("sin(x) = 0")

    def test_rejects_attribute_access(self):
        with self.assertRaises(EquationSyntaxError):
            self.check("x.real = x")

    def test_rejects_decimal_constants(self):
        with self.assertRaises(EquationSyntaxError):
            self.check("x = 0.5")

    def test_rejects_noninteger_exponent(self):
        with self.assertRaises(EquationSyntaxError):
            self.check("x**y = x")

    def test_rejects_large_exponent(self):
        with self.assertRaises(EquationSyntaxError):
            self.check("x**13 = x")

    def test_rejects_multiple_equalities(self):
        with self.assertRaises(EquationSyntaxError):
            self.check("x = y = z")

    def test_rejects_division_by_zero(self):
        with self.assertRaises(EquationSyntaxError):
            self.check("x / 0 = 1")

    def test_rejects_boolean_literal(self):
        with self.assertRaises(EquationSyntaxError):
            self.check("True = 1")

    def test_records_exact_input_digest_and_serializes(self):
        equation = "x + 1 = 1 + x"
        result = self.check(equation)
        self.assertEqual(len(result.input_sha256), 64)
        self.assertIn('"symbolically_identical"', result.canonical_json())

    def test_sample_search_rejects_floats(self):
        with self.assertRaises(ValueError):
            self.check("x = 1", sample_values=(0.5,))

    def test_metadata_is_required(self):
        with self.assertRaises(ValueError):
            check_equation_identity("x = x", equation_id="", source_id="src", locator="line 1")


if __name__ == "__main__":
    unittest.main()


class SymbolicDerivativeTests(unittest.TestCase):
    def check(self, expression, derivative, **kwargs):
        return check_derivative_identity(
            expression, derivative, variable="x", equation_id="eq_derivative",
            source_id="src_test", locator="test fixture", **kwargs,
        )

    def test_polynomial_derivative(self):
        result = self.check("x**3", "3*x**2")
        self.assertIs(result.status, IdentityStatus.IDENTICAL)
        self.assertEqual(result.normalized_difference, "0")

    def test_rational_derivative_preserves_domain(self):
        result = self.check("1/x", "-1/x**2")
        self.assertIs(result.status, IdentityStatus.IDENTICAL)
        self.assertTrue(result.domain_restrictions)

    def test_wrong_derivative_has_exact_counterexample(self):
        result = self.check("x**3", "x**2")
        self.assertIs(result.status, IdentityStatus.COUNTEREXAMPLE)
        self.assertTrue(result.counterexample)

    def test_no_sampled_disagreement_remains_undetermined(self):
        result = self.check("x**3", "0", sample_values=(0,))
        self.assertIs(result.status, IdentityStatus.UNDETERMINED)

    def test_derivative_sample_search_skips_singular_domain_points(self):
        result = self.check("1/x", "0", sample_values=(0, 1))
        self.assertIs(result.status, IdentityStatus.COUNTEREXAMPLE)
        self.assertNotEqual(result.counterexample, (("x", "0"),))

    def test_derivative_rejects_unsafe_expression_syntax(self):
        with self.assertRaises(EquationSyntaxError):
            self.check("sin(x)", "cos(x)")

    def test_derivative_variable_must_be_simple_symbol(self):
        with self.assertRaises(ValueError):
            check_derivative_identity(
                "x**2", "2*x", variable="x.real", equation_id="eq",
                source_id="src", locator="line 1",
            )

    def test_derivative_result_records_provenance(self):
        result = self.check("x**2", "2*x")
        self.assertEqual(len(result.input_sha256), 64)
        self.assertIn('"symbolically_identical"', result.canonical_json())
