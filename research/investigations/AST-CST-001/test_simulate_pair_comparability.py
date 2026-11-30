import unittest

from simulate_pair_comparability import estimate


class PairComparabilitySimulationTests(unittest.TestCase):
    def test_fixed_seed_is_reproducible(self):
        first = estimate(0.05, 500, 1234)
        second = estimate(0.05, 500, 1234)
        self.assertEqual(first, second)

    def test_probability_and_standard_error_are_valid(self):
        probability, standard_error = estimate(0.0, 1000, 4321)
        self.assertGreaterEqual(probability, 0.0)
        self.assertLessEqual(probability, 1.0)
        self.assertGreater(standard_error, 0.0)

    def test_sampler_handles_positive_and_negative_perturbations(self):
        for epsilon in (-0.1, 0.1):
            probability, standard_error = estimate(epsilon, 100, 9876)
            self.assertGreaterEqual(probability, 0.0)
            self.assertLessEqual(probability, 1.0)
            self.assertGreater(standard_error, 0.0)


if __name__ == "__main__":
    unittest.main()
