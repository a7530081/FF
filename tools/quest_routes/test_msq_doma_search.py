"""Data-only tests. No login, game client, socket or files created."""
import copy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))

import msq_batch as batch
import msq_doma_search as doma
import msq_sites as sites
import msq_steps as steps


class DomaSearch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[2]
        cls.sources = {}
        for q in (68561, 68607):
            c = batch.context(root, q)
            route = [sites.make_offer(c), *steps.make_steps(c), sites.make_report(c)]
            cls.sources[q] = c, route

    def test_two_unique_residents_not_their_repeat_or_map_marker(self):
        for q, seq, expected in ((68561, 2, [(6844069, [9]), (6844070, [11])]),
                                 (68607, 1, [(6844068, [4]), (6844086, [6])])):
            with self.subTest(q=q):
                c, route = self.sources[q]
                original = copy.deepcopy(route)
                bound = doma.bind(c, route)
                self.assertEqual(original, route)
                self.assertTrue(all(not s["block"] for s in bound))
                self.assertFalse(batch.unbound_content(c, bound))
                visit = bound[seq]
                self.assertEqual(visit["counter"], "UI8AL")
                self.assertEqual([(s["instance"], s["scenes"]) for s in visit["sites"]], expected)
                self.assertTrue(doma.matches(c, visit))
                duplicate = dict(visit, sites=[visit["sites"][0]] * 2)
                self.assertFalse(doma.matches(c, duplicate))

    def test_soldiers_sequence_and_sentry(self):
        bound = doma.bind(*self.sources[68561])
        first = bound[1]["sites"][0]
        self.assertEqual((first["scenes"], first["clips"], first["move"]["pop"]),
                         ([6, 7, 8], [7], 7186110))
        self.assertEqual(bound[3]["sites"][0]["instance"], 7186122)
        self.assertEqual(bound[3]["sites"][0]["scenes"], [18])
        self.assertEqual(bound[4]["sites"][0]["clips"], [24])

    def test_hat_only_after_three_searches(self):
        c, route = self.sources[68607]
        bound = doma.bind(c, route)
        self.assertEqual(bound[0]["sites"][0]["move"]["pop"], 7356097)
        actions = [(s["op"], v["instance"], v["eventAction"], v["scenes"])
                   for s in bound[2:] for v in s["sites"]]
        self.assertEqual(actions, [("wait", 7350630, 68, [8, 9]), ("wait", 7445689, 68, [12, 13]),
                                   ("wait", 7445690, 41, [14, 15]), ("complete", 7350631, 1, [16, 17, 18, 19])])
        last = bound[-1]["sites"][0]
        self.assertEqual((last["clips"], last["rewardScene"], last["move"]["pop"]), ([19], 19, 7356098))
        self.assertFalse(doma.matches(c, dict(bound[-1], sites=[dict(last, rewardScene=17)])))

    def test_drift_rejects_whole_route(self):
        for q, (c, route) in self.sources.items():
            with self.subTest(q=q):
                self.assertIsNone(doma.bind(c, route[:-1]))
                self.assertIsNone(doma.bind(dict(c, lane="other"), route))
                changed = copy.deepcopy(c)
                changed["raw"]["scenes"][1]["steps"].pop()
                self.assertIsNone(doma.bind(changed, route))
                moved = doma.review_pops(c)
                moved.pop(next(iter(moved)))
                with patch.object(doma, "review_pops", return_value=moved):
                    self.assertIsNone(doma.bind(c, route))


if __name__ == "__main__":
    unittest.main()
