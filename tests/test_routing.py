import itertools
import math
import unittest

from benchmark import SCENARIOS, campus_trials, grid_trials
from routing import Campus, Landmark, Pathway, exclusion, load_campus, shortest_route


def all_pairs_oracle(campus, step_free, closed):
    """Independent Floyd–Warshall check of the filtered graph."""
    nodes = tuple(campus.landmarks)
    dist = {(a, b): 0 if a == b else math.inf for a, b in itertools.product(nodes, repeat=2)}
    for path in campus.paths.values():
        if path.id in closed:
            continue
        if step_free and (path.kind == 'stairs' or path.grade is None or path.grade > 8):
            continue
        dist[path.a, path.b] = dist[path.b, path.a] = min(dist[path.a, path.b], path.metres)
    for via in nodes:
        for a, b in itertools.product(nodes, repeat=2):
            dist[a, b] = min(dist[a, b], dist[a, via] + dist[via, b])
    return dist


class RoutingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.campus = load_campus()

    def test_all_pairs_against_independent_oracle(self):
        closable = sorted(edge.id for edge in self.campus.paths.values() if edge.closure_label)
        closures = [(), (closable[0],), (closable[1],)]
        for step_free, closed in itertools.product((False, True), closures):
            expected = all_pairs_oracle(self.campus, step_free, closed)
            for (start, goal), metres in expected.items():
                for algorithm in ('astar', 'dijkstra'):
                    result = shortest_route(self.campus, start, goal, closed=closed,
                                            step_free=step_free, algorithm=algorithm)
                    self.assertEqual(result.metres, None if math.isinf(metres) else metres,
                                     (start, goal, algorithm, step_free, closed))
                    if result.metres is not None:
                        self.assertEqual((result.landmarks[0], result.landmarks[-1]), (start, goal))
                        self.assertEqual(sum(edge.metres for edge in result.paths), metres)
                        self.assertEqual(len(result.landmarks), len(result.paths) + 1)
                        for a, b, edge in zip(result.landmarks, result.landmarks[1:], result.paths):
                            self.assertEqual({a, b}, {edge.a, edge.b})
                            self.assertFalse(exclusion(edge, step_free, closed))
                    else:
                        self.assertEqual((result.landmarks, result.paths), ((), ()))

    def test_distance_and_accessibility_examples(self):
        trials = campus_trials(self.campus)
        self.assertEqual([row['distance_m'] for row in trials], [296, 431, 456, None, 400, 0, 283])
        self.assertIn('front-steps', trials[0]['path_ids'])
        self.assertIn('library-ramp', trials[1]['path_ids'])
        self.assertNotIn('library-ramp', trials[2]['path_ids'])
        self.assertNotIn('east-sports', trials[-1]['path_ids'])
        self.assertEqual(len(trials), len(SCENARIOS))

    def test_exact_grade_limit_and_barrier_reasons(self):
        self.assertEqual(exclusion(self.campus.paths['library-ramp'], True, ()), '')
        self.assertEqual(exclusion(self.campus.paths['steep-orchard'], True, ()), 'Over grade limit')
        self.assertEqual(exclusion(self.campus.paths['front-steps'], True, ()), 'Stairs')
        missing = Pathway('missing', 'a', 'b', 10, 'ramp', None)
        self.assertEqual(exclusion(missing, True, ()), 'Grade unknown')
        self.assertEqual(exclusion(self.campus.paths['front-steps'], False, ()), '')

    def test_input_errors(self):
        for args, options in [(('elsewhere', 'library'), {}), (('gate', 'library'), {'algorithm': 'xyz'}),
                              (('gate', 'library'), {'closed': ('bad-id',)})]:
            with self.assertRaises(ValueError):
                shortest_route(self.campus, *args, **options)

    def test_data_fails_if_heuristic_assumption_breaks(self):
        nodes = [Landmark('a', 'A', 0, 0), Landmark('b', 'B', 8, 6)]
        with self.assertRaisesRegex(ValueError, 'straight-line'):
            Campus('Invalid', nodes, [Pathway('ab', 'a', 'b', 9, 'walk', 0)])

    def test_equal_endpoint(self):
        result = shortest_route(self.campus, 'gate', 'gate')
        self.assertEqual((result.metres, result.landmarks, result.paths, result.visited), (0, ('gate',), (), ('gate',)))

    def test_reproducible_grid_effort(self):
        rows = grid_trials()
        self.assertEqual(len(rows), 15)
        for side in (20, 40, 80):
            group = [row for row in rows if row['grid_side'] == side]
            self.assertTrue(all(row['nodes'] == side ** 2 for row in group))
            self.assertLess(sum(row['astar_expanded'] for row in group), sum(row['dijkstra_expanded'] for row in group))


if __name__ == '__main__':
    unittest.main()
