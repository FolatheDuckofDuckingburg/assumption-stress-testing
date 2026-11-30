"""Exact finite-n Fisher information for polynomial conformal perturbations.

Enumerates all relative rank permutations for n <= 6, maps them to unlabeled
2D causal-order posets, and computes the Fisher-information matrix exactly
using fractions. This is a local calculation around the flat 1+1D metric.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from fractions import Fraction
from itertools import permutations
from math import factorial, prod

BASIS = ((1, 1), (2, 1), (1, 2), (2, 2), (3, 1), (1, 3))


def rising(value: int, power: int) -> int:
    return prod(value + offset for offset in range(power))


def order_statistic_moment(rank: int, power: int, n: int) -> Fraction:
    """E[U_(rank)**power] for n iid Uniform(0,1) observations."""
    return Fraction(rising(rank, power), rising(n + 1, power))


def score_vector(relative_order: tuple[int, ...], n: int) -> tuple[Fraction, ...]:
    """Conditional score given the full relative permutation of coordinate ranks."""
    scores = []
    for a, b in BASIS:
        expected_sum = sum(
            (
                order_statistic_moment(k, a, n)
                * order_statistic_moment(relative_order[k - 1], b, n)
                for k in range(1, n + 1)
            ),
            Fraction(0),
        )
        mean_sum = Fraction(n, (a + 1) * (b + 1))
        scores.append(2 * (expected_sum - mean_sum))
    return tuple(scores)


def poset_key(relative_order: tuple[int, ...], relabelings: tuple[tuple[int, ...], ...]) -> int:
    """Canonical isomorphism key for the intersection of two total orders."""
    n = len(relative_order)
    edges = tuple(
        (i, j)
        for i in range(n)
        for j in range(i + 1, n)
        if relative_order[i] < relative_order[j]
    )
    best = None
    for relabel in relabelings:
        bits = 0
        for i, j in edges:
            bits |= 1 << (relabel[i] * n + relabel[j])
        if best is None or bits < best:
            best = bits
    return 0 if best is None else best




def poset_rank_product_invariant(relative_order: tuple[int, ...]) -> int:
    """Recover sum(k*pi(k)) from the unlabelled 2D poset invariants."""
    n = len(relative_order)
    edges = {
        (i, j)
        for i in range(n)
        for j in range(i + 1, n)
        if relative_order[i] < relative_order[j]
    }
    past = [0] * n
    future = [0] * n
    for i, j in edges:
        future[i] += 1
        past[j] += 1
    incomparable = [
        n - 1 - past[i] - future[i]
        for i in range(n)
    ]
    antichains_of_three = 0
    for i in range(n):
        for j in range(i + 1, n):
            for k in range(j + 1, n):
                if (
                    (i, j) not in edges
                    and (i, k) not in edges
                    and (j, k) not in edges
                ):
                    antichains_of_three += 1
    return (
        sum((past[i] + 1) ** 2 + (past[i] + 1) * incomparable[i] for i in range(n))
        + antichains_of_three
    )


def matrix_rank(matrix: list[list[Fraction]]) -> int:
    """Exact Gaussian-elimination rank over the rationals."""
    rows = [row[:] for row in matrix]
    row_count = len(rows)
    column_count = len(rows[0]) if rows else 0
    pivot_row = 0

    for column in range(column_count):
        pivot = next(
            (r for r in range(pivot_row, row_count) if rows[r][column]),
            None,
        )
        if pivot is None:
            continue
        rows[pivot_row], rows[pivot] = rows[pivot], rows[pivot_row]
        divisor = rows[pivot_row][column]
        rows[pivot_row] = [value / divisor for value in rows[pivot_row]]

        for r in range(row_count):
            if r == pivot_row or not rows[r][column]:
                continue
            factor = rows[r][column]
            rows[r] = [
                rows[r][c] - factor * rows[pivot_row][c]
                for c in range(column_count)
            ]
        pivot_row += 1
        if pivot_row == row_count:
            break

    return pivot_row


def fisher_matrix(n: int) -> tuple[list[list[Fraction]], int]:
    """Fisher information in the observed unlabeled causal-order poset."""
    if n < 2 or n > 6:
        raise ValueError("Exact exhaustive mode currently supports 2 <= n <= 6.")

    rank_permutations = tuple(permutations(range(1, n + 1)))
    relabelings = tuple(permutations(range(n)))
    grouped: dict[int, list[tuple[Fraction, ...]]] = defaultdict(list)

    for relative_order in rank_permutations:
        key = poset_key(relative_order, relabelings)
        grouped[key].append(score_vector(relative_order, n))

    dimension = len(BASIS)
    information = [
        [Fraction(0) for _ in range(dimension)]
        for _ in range(dimension)
    ]
    total_permutations = factorial(n)

    for scores in grouped.values():
        count = len(scores)
        probability = Fraction(count, total_permutations)
        mean_score = [
            sum((score[i] for score in scores), Fraction(0)) / count
            for i in range(dimension)
        ]
        for i in range(dimension):
            for j in range(dimension):
                information[i][j] += probability * mean_score[i] * mean_score[j]

    return information, len(grouped)


def uv_fisher_information(n: int) -> Fraction:
    """Closed-form local Fisher information for sigma = epsilon*u*v."""
    return Fraction(n * n * (n - 1), 36 * (n + 1) ** 2)


def analyze(n: int) -> dict:
    information, poset_count = fisher_matrix(n)
    return {
        "n": n,
        "poset_classes": poset_count,
        "fisher_rank": matrix_rank(information),
        "uv_fisher": information[0][0],
        "uv_closed_form": uv_fisher_information(n),
        "uv_matches_closed_form": information[0][0] == uv_fisher_information(n),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-n", type=int, default=6)
    args = parser.parse_args()
    if not 2 <= args.max_n <= 6:
        parser.error("--max-n must be between 2 and 6")

    print("basis=" + ",".join(f"u^{a}v^{b}" for a, b in BASIS))
    for n in range(2, args.max_n + 1):
        result = analyze(n)
        print(
            "n={n} poset_classes={poset_classes} fisher_rank={fisher_rank} "
            "I_uv={uv_fisher} closed_form_match={uv_matches_closed_form}".format(
                **result
            )
        )


if __name__ == "__main__":
    main()
