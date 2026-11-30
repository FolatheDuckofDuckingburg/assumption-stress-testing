"""Exploratory Hasse-link degree scaling in a fixed 3+1D causal diamond.

Requires NumPy. Uses an ancestor-bitset transitive reduction and reports
mean total degree for a reproducible set of Poisson-like fixed-N sprinklings.
The fixed-N uniform sample is the Poisson sprinkling conditioned on N.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np


DEFAULT_SEEDS = {
    500: (1501, 1502, 1503, 1504, 1505),
    1000: (2501, 2502, 2503, 2504, 2505),
    2000: (3501, 3502, 3503, 3504, 3505),
    4000: (4501, 4502, 4503, 4504, 4505),
    8000: (5501, 5502, 5503),
}


def sprinkle_diamond(n: int, *, duration: float = 1.0, seed: int = 0) -> np.ndarray:
    """Uniformly sample n points from |t| + r < duration/2."""
    if n < 1 or duration <= 0:
        raise ValueError("n and duration must be positive")
    rng = np.random.default_rng(seed)
    points: list[list[float]] = []
    batch_size = max(1000, n * 3)
    while len(points) < n:
        batch = rng.uniform(-duration / 2, duration / 2, (batch_size, 4))
        radius = np.linalg.norm(batch[:, 1:], axis=1)
        accepted = batch[np.abs(batch[:, 0]) + radius < duration / 2]
        points.extend(accepted.tolist())
    array = np.asarray(points[:n], dtype=np.float64)
    return array[np.argsort(array[:, 0])]


def hasse_degrees(points: np.ndarray) -> tuple[int, np.ndarray, np.ndarray]:
    """Return edge count, indegrees, and outdegrees for the causal Hasse DAG."""
    n = len(points)
    ancestors = [0] * n
    indegree = np.zeros(n, dtype=np.int64)
    outdegree = np.zeros(n, dtype=np.int64)

    for i in range(n):
        if i == 0:
            continue
        delta = points[i] - points[:i]
        dt = delta[:, 0]
        spatial_sq = np.einsum("ij,ij->i", delta[:, 1:], delta[:, 1:])
        predecessors = np.flatnonzero((dt > 0) & (dt * dt > spatial_sq))

        ancestor_bits = 0
        for j in predecessors:
            ancestor_bits |= ancestors[int(j)] | (1 << int(j))
        ancestors[i] = ancestor_bits

        covered = 0
        for j in predecessors[::-1]:
            bit = 1 << int(j)
            if not (covered & bit):
                indegree[i] += 1
                outdegree[int(j)] += 1
            covered |= ancestors[int(j)] | bit

    return int(indegree.sum()), indegree, outdegree


def trial(n: int, seed: int, *, duration: float = 1.0) -> dict:
    points = sprinkle_diamond(n, duration=duration, seed=seed)
    edge_count, indegree, outdegree = hasse_degrees(points)
    mean_total_degree = float(np.mean(indegree + outdegree))
    return {
        "n": n,
        "seed": seed,
        "edge_count": edge_count,
        "mean_total_degree": mean_total_degree,
        "mean_indegree": float(np.mean(indegree)),
        "mean_outdegree": float(np.mean(outdegree)),
        "degree_over_sqrt_n": mean_total_degree / math.sqrt(n),
    }


def run_default() -> list[dict]:
    results = []
    for n, seeds in DEFAULT_SEEDS.items():
        for seed in seeds:
            results.append(trial(n, seed))
    return results


def summarize(results: list[dict]) -> list[dict]:
    summary = []
    for n in sorted({row["n"] for row in results}):
        values = [row["mean_total_degree"] for row in results if row["n"] == n]
        summary.append({
            "n": n,
            "seeds": len(values),
            "mean_total_degree": float(np.mean(values)),
            "sample_sd": float(np.std(values, ddof=1)) if len(values) > 1 else None,
            "mean_degree_over_sqrt_n": float(np.mean(values) / math.sqrt(n)),
        })
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    results = run_default()
    summary = summarize(results)
    print("n  seeds  mean_total_degree  sample_sd  mean_degree/sqrt(n)")
    for row in summary:
        print(
            f"{row['n']:5d} {row['seeds']:5d} "
            f"{row['mean_total_degree']:18.4f} "
            f"{row['sample_sd']:10.4f} "
            f"{row['mean_degree_over_sqrt_n']:20.4f}"
        )

    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps({"trials": results, "summary": summary}, indent=2),
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()
