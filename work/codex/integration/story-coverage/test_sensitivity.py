"""Compare the batched analysis to an independent per-case fixed point."""
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sensitivity import evaluate, waves
from scan import possible


class Sensitivity(unittest.TestCase):
    def test_differential(self):
        rng = random.Random(913)
        for size in range(1, 21):
            nodes = list(range(size))
            for _ in range(16):
                chain = {i: dict(prev=rng.sample(nodes, rng.randrange(min(4, size + 1))),
                                 prevJoin=rng.choice(['any', 'all'])) for i in nodes}
                aliases = {i: {rng.choice(nodes)} for i in nodes if rng.randrange(4) == 0}
                sources = set(rng.sample(nodes, rng.randrange(size + 1)))
                base, gains = evaluate(chain, aliases, sources)
                self.assertEqual(base, possible(sources, chain, aliases))
                self.assertEqual(set(gains), set(nodes) - sources)
                waves(chain, aliases, sources, base, possible)
                for i in gains:
                    self.assertEqual(gains[i], possible(sources | {i}, chain, aliases) - base)

    def test_no_cross_scenario_join(self):
        chain = {i: dict(prev=[], prevJoin='all') for i in (1, 2)}
        chain[3] = dict(prev=[1, 2], prevJoin='all')
        chain[4] = dict(prev=[1, 2], prevJoin='any')
        self.assertEqual(evaluate(chain, {}, {3, 4}), (set(), {1: {1, 4}, 2: {2, 4}}))

    def test_parallel_and_serial(self):
        chain = {i: dict(prev=[], prevJoin='all') for i in (1, 2)}
        for i, prev in [(3, [1, 2]), (4, [3]), (5, [4]), (6, [6])]:
            chain[i] = dict(prev=prev, prevJoin='all')
        self.assertEqual(waves(chain, {}, {3, 5, 6}, set(), possible),
                         dict(bands=[(2, 1), (1, 1)], blocked_existing=1, blocked_missing=0))

    def test_bad_inputs(self):
        for row in (dict(prev=[2], prevJoin='all'), dict(prev=[], prevJoin='typo')):
            with self.assertRaises(ValueError):
                evaluate({1: row}, {}, set())
        with self.assertRaises(ValueError):
            evaluate({}, {}, {2})


if __name__ == '__main__':
    unittest.main()
