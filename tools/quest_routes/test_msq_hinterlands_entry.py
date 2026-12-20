"""TC territory arrivals for 67191. No server or player data required."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_hinterlands_entry as entry
from msq_sites import make_offer, make_report
from msq_steps import make_steps


class HinterlandsEntry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx = batch.context(batch.ROOT, 67191)
        cls.route = [make_offer(cls.ctx), *make_steps(cls.ctx), make_report(cls.ctx)]

    def test_two_arrivals_and_slowfix(self):
        before = deepcopy(self.route)
        result = entry.bind(self.ctx, self.route)
        self.assertIsNotNone(result)
        self.assertEqual(before, self.route)
        self.assertEqual((result[0], result[-1]), (before[0], before[-1]))
        self.assertEqual([s["op"] for s in result], ["accept", "arrival", "arrival", "complete"])
        self.assertEqual([entry.matches(self.ctx, s) for s in result], [False, True, True, False])
        self.assertFalse(batch.unbound_content(self.ctx, result))
        self.assertEqual(batch.movie_scenes(self.ctx), {3, 5})
        for step, zone, pop, at, order in (
            (result[1], 399, 5923497, [853.947, 152.964, 182.633], [3, 4]),
            (result[2], 478, 5863783, [110.329, 207.078, 94.994], [5]),
        ):
            self.assertNotIn("departure", step)
            self.assertEqual(step["sites"], [dict(kind="arrival", actor=5020000, instance=pop,
                territory=zone, position=at, scenes=order, clips=order[:1], fade=len(order) == 2)])
        report, = result[-1]["sites"]
        self.assertEqual((report["actor"], report["instance"], report["territory"], report["scenes"]),
                         (1012097, 5864082, 478, [8]))

    def test_source_hints_and_ordinary_landings_are_not_the_quest_arrival(self):
        result = entry.bind(self.ctx, self.route)
        for seq, hint, ordinary in ((1, 5917835, 5865590), (2, 5862605, 5865666)):
            step = result[seq]
            site, = step["sites"]
            for change in (dict(instance=hint), dict(instance=ordinary), dict(territory=398), dict(clips=[])):
                self.assertFalse(entry.matches(self.ctx, dict(step, sites=[dict(site, **change)])))
        first, = result[1]["sites"]
        self.assertFalse(entry.matches(self.ctx, dict(result[1], sites=[dict(first, scenes=[3])])))

    def test_reject_changed_evidence(self):
        pops = deepcopy(entry.review_pops(self.ctx))
        pops[5923497], pops[5863783] = pops[5863783], pops[5923497]
        with patch.object(entry, "review_pops", return_value=pops):
            self.assertIsNone(entry.bind(self.ctx, self.route))
        raw = deepcopy(self.ctx["raw"])
        raw["defines"]["LOC_POS_ACTOR0"]["value"] = 5923500
        self.assertIsNone(entry.bind(dict(self.ctx, raw=raw), self.route))
        route = deepcopy(self.route)
        route[-1]["sites"][0]["instance"] += 1
        self.assertIsNone(entry.bind(self.ctx, route))


if __name__ == "__main__":
    unittest.main()
