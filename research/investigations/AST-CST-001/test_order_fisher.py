import unittest
from fractions import Fraction

from analyze_order_fisher import analyze


class ExactOrderFisherTests(unittest.TestCase):
    def test_exhaustive_poset_counts_and_ranks(self):
        expected = {
            2: (2, 1),
            3: (5, 3),
            4: (16, 4),
            5: (63, 4),
            6: (315, 4),
        }
        for n, (poset_count, fisher_rank) in expected.items():
            with self.subTest(n=n):
                result = analyze(n)
                self.assertEqual(result["poset_classes"], poset_count)
                self.assertEqual(result["fisher_rank"], fisher_rank)

    def test_uv_information_matches_closed_form(self):
        for n in range(2, 7):
            with self.subTest(n=n):
                result = analyze(n)
                self.assertTrue(result["uv_matches_closed_form"])
                self.assertEqual(
                    result["uv_fisher"],
                    Fraction(n * n * (n - 1), 36 * (n + 1) ** 2),
                )


if __name__ == "__main__":
    unittest.main()
