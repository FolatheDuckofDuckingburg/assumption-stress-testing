"""Monte Carlo sanity check for the AST-CST-001 two-event pilot model.

Samples from p_epsilon(u,v) proportional to exp(2 epsilon u v) on [0,1]^2,
then estimates the probability that two sampled events are causally related.
This is a numerical check of one bounded calculation, not a physics discovery.
"""
from __future__ import annotations

import argparse
import math
import random


def sample_point(epsilon: float, rng: random.Random) -> tuple[float, float]:
    """Draw one point by rejection sampling from the normalized volume density."""
    envelope = math.exp(2.0 * max(epsilon, 0.0))
    while True:
        u = rng.random()
        v = rng.random()
        weight = math.exp(2.0 * epsilon * u * v)
        if rng.random() * envelope <= weight:
            return u, v


def estimate(epsilon: float, pairs: int, seed: int) -> tuple[float, float]:
    if pairs < 1:
        raise ValueError("pairs must be a positive integer")
    rng = random.Random(seed)
    comparable = 0
    for _ in range(pairs):
        u1, v1 = sample_point(epsilon, rng)
        u2, v2 = sample_point(epsilon, rng)
        if (u1 - u2) * (v1 - v2) > 0.0:
            comparable += 1
    probability = comparable / pairs
    standard_error = math.sqrt(probability * (1.0 - probability) / pairs)
    return probability, standard_error


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--epsilon", type=float, default=0.05)
    parser.add_argument("--pairs", type=int, default=200_000)
    parser.add_argument("--seed", type=int, default=20261130)
    args = parser.parse_args()

    observed, standard_error = estimate(args.epsilon, args.pairs, args.seed)
    linear_prediction = 0.5 + args.epsilon / 18.0
    print(f"epsilon={args.epsilon}")
    print(f"pairs={args.pairs}")
    print(f"seed={args.seed}")
    print(f"observed_comparable_fraction={observed:.8f}")
    print(f"binomial_standard_error={standard_error:.8f}")
    print(f"first_order_prediction={linear_prediction:.8f}")


if __name__ == "__main__":
    main()
