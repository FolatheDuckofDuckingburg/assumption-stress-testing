import unittest
from fractions import Fraction

from itertools import permutations

from analyze_order_fisher import analyze, poset_rank_product_invariant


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

    def test_rank_product_is_recoverable_from_poset(self):
        for n in range(2, 7):
            for relative_order in permutations(range(1, n + 1)):
                with self.subTest(n=n, relative_order=relative_order):
                    expected = sum(
                        k * relative_order[k - 1] for k in range(1, n + 1)
                    )
                    self.assertEqual(
                        poset_rank_product_invariant(relative_order),
                        expected,
                    )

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
