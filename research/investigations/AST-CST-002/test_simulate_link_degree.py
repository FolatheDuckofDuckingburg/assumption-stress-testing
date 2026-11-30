import unittest

import numpy as np

from simulate_link_degree import hasse_degrees, sprinkle_diamond


def brute_force_hasse(points):
    n = len(points)
    delta = points[None, :, :] - points[:, None, :]
    dt = delta[:, :, 0]
    spatial_sq = np.sum(delta[:, :, 1:] ** 2, axis=2)
    causal = (dt > 0) & (dt * dt > spatial_sq)
    links = np.zeros((n, n), dtype=bool)
    for i in range(n):
        for j in range(n):
            if causal[i, j] and not np.any(causal[i, :] & causal[:, j]):
                links[i, j] = True
    return links


class HasseLinkDegreeTests(unittest.TestCase):
    def test_sprinkling_is_reproducible(self):
        first = sprinkle_diamond(80, seed=123)
        second = sprinkle_diamond(80, seed=123)
        np.testing.assert_array_equal(first, second)

    def test_sprinkling_stays_inside_diamond(self):
        points = sprinkle_diamond(100, duration=1.0, seed=456)
        radius = np.linalg.norm(points[:, 1:], axis=1)
        self.assertTrue(np.all(np.abs(points[:, 0]) + radius < 0.5))

    def test_bitset_hasse_matches_brute_force(self):
        points = sprinkle_diamond(60, seed=789)
        links = brute_force_hasse(points)
        edge_count, indegree, outdegree = hasse_degrees(points)
        self.assertEqual(edge_count, int(links.sum()))
        np.testing.assert_array_equal(indegree, links.sum(axis=0))
        np.testing.assert_array_equal(outdegree, links.sum(axis=1))

    def test_total_degree_sum_is_twice_edge_count(self):
        points = sprinkle_diamond(100, seed=987)
        edge_count, indegree, outdegree = hasse_degrees(points)
        self.assertEqual(int(np.sum(indegree + outdegree)), 2 * edge_count)


if __name__ == "__main__":
    unittest.main()
