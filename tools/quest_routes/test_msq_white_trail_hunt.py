"""Small static checks for the two TC 65954 field encounters."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_white_trail_hunt as provider
from msq_sites import make_offer, make_report
from msq_steps import make_steps


class CrossroadsHunt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx = batch.context(batch.ROOT, 65954)
        cls.route = [make_offer(cls.ctx), *make_steps(cls.ctx), make_report(cls.ctx)]

    def test_conference_belongs_between_invitation_and_debrief(self):
        before = deepcopy(self.route)
        result = provider.bind(self.ctx, self.route)
        self.assertEqual(self.route, before)
        self.assertEqual(batch.unbound_content(self.ctx, before), "unbound-clip")
        self.assertFalse(batch.unbound_content(self.ctx, result))
        self.assertEqual(result[1]["sites"], [dict(before[1]["sites"][0], scenes=[2, 3], clips=[3])])
        for i in (0, 2, 3, 6):
            self.assertEqual(result[i], before[i])
            self.assertFalse(provider.matches(self.ctx, result[i]))
        self.assertTrue(provider.matches(self.ctx, result[1]))
        self.assertFalse(provider.matches(self.ctx, before[1]))

    def test_twelve_distinct_level_rows_over_two_ranges(self):
        result = provider.bind(self.ctx, self.route)
        self.assertFalse(any(s["block"] for s in result))
        groups = [
            (4, 5607357, 10, [5607264, 5607265, 5607266, 5607269, 5607271, 5607272],
             [(387, 637, 362)] * 3 + [(3659, 3339, 224)] * 3),
            (5, 5607356, 28, list(range(5607212, 5607218)),
             [(398, 1849, 377)] * 5 + [(3658, 3337, 371)]),
        ]
        for seq, trigger, log, rows, actors in groups:
            with self.subTest(seq=seq):
                stage = result[seq]
                self.assertEqual(stage["op"], "kill")
                self.assertNotIn("triggers", stage)
                self.assertTrue(provider.matches(self.ctx, stage))
                self.assertEqual([s["instance"] for s in stage["sites"]], rows)
                self.assertEqual([(s["actor"], s["enemy"]["nameId"], s["enemy"]["model"])
                                  for s in stage["sites"]], actors)
                self.assertEqual(len({tuple(s["position"]) for s in stage["sites"]}), 6)
                for site in stage["sites"]:
                    e = site["enemy"]
                    self.assertEqual((site["territory"], e["range"], e["scene"], e["radius"],
                                      e["counter"], e["wave"]), (155, trigger, log, 6, "", 1))
                    self.assertEqual(e["center"], self.ctx["definition"]["steps"][seq]["eventRange"]["centre"])
        self.assertEqual(result[4]["sites"][0]["enemy"]["yaw"], 0.21198)
        self.assertAlmostEqual(result[5]["sites"][-1]["enemy"]["scale"], 0.8)

    def test_cannot_replay_another_enemy_or_credit_another_range(self):
        stage = provider.bind(self.ctx, self.route)[4]
        duplicate = deepcopy(stage)
        duplicate["sites"][1] = deepcopy(duplicate["sites"][0])
        self.assertFalse(provider.matches(self.ctx, duplicate))
        for change in (dict(range=5607356), dict(scene=28), dict(counter="UI8AL"), dict(nameId=685)):
            tampered = deepcopy(stage)
            tampered["sites"][0]["enemy"].update(change)
            self.assertFalse(provider.matches(self.ctx, tampered))

    def test_no_partial_patch_if_source_or_neighbour_changed(self):
        raw = deepcopy(self.ctx["raw"])
        raw["scenes"][3]["steps"][1]["cutsceneIds"] = [708]
        self.assertIsNone(provider.bind(dict(self.ctx, raw=raw), self.route))
        definition = deepcopy(self.ctx["definition"])
        definition["steps"][5]["eventRange"]["levelRow"] = 5607357
        self.assertIsNone(provider.bind(dict(self.ctx, definition=definition), self.route))
        changed = deepcopy(self.route)
        changed[-1]["sites"][0]["scenes"] = [51]
        self.assertIsNone(provider.bind(self.ctx, changed))
        self.assertIsNone(provider.bind(dict(self.ctx, id=66728), self.route))


if __name__ == "__main__":
    unittest.main()
