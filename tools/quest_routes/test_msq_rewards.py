"""Reward-only checks against a handful of source rows and mutated copies.

Run with the project Python and -I -S -B -X utf8. Does not access a save,
start a service, or regenerate the batch.
"""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from msq_batch import ROOT, context
from msq_rewards import make_rewards


def fixture(qid):
    # The common compiler shares the item index. Isolate just the item rows
    # owned by the fixture, including missing alternatives in negative cases.
    c = context(ROOT, qid)
    sheet = c["story"]["rewards"]
    ids = {p["itemId"] for p in sheet["items"] + sheet["optionalItems"]}
    c["items"] = {k: dict(c["items"][k]) for k in ids if k in c["items"]}
    return c


class RewardChecks(unittest.TestCase):
    def blocked(self, c, code=None):
        result = make_rewards(c)
        self.assertTrue(result["block"])
        if code is not None:
            self.assertEqual(code, result["block"])
        self.assertEqual({"gil": 0, "expFactor": 0, "items": [], "optional": [],
                          "block": result["block"]}, result)

    def test_fixed_items_and_utility_columns(self):
        self.assertEqual(make_rewards(fixture(65624)), {
            "gil": 2000, "expFactor": 20, "items": [{"id": 31701, "count": 1, "hq": False}],
            "optional": [], "block": ""})
        # An EObj issuer and zero gil do not suppress valid item rewards.
        r = make_rewards(fixture(69312))
        self.assertEqual((r["gil"], len(r["optional"])), (0, 5))
        self.assertEqual([p["count"] for p in r["optional"]], [2] * 5)

    def test_fixed_and_selectable_are_separate(self):
        r = make_rewards(fixture(67699))  # hw-3 stores 'reward', singular
        self.assertEqual([p["id"] for p in r["items"]], [13118, 13774])
        self.assertEqual([p["id"] for p in r["optional"]], [20610, 20611, 20612, 5825])
        self.assertEqual(r["optional"][-1]["count"], 7)
        self.assertEqual([x["id"] for x in make_rewards(fixture(66992))["optional"]],
                         [5677, 5682, 5717])

    def test_legacy_projection_has_no_hq_column(self):
        c = fixture(67155)
        self.assertNotIn("hq", c["definition"]["rewards"]["optionalItems"][0])
        r = make_rewards(c)
        self.assertEqual([p["id"] for p in r["optional"]], [10588, 10600, 10624, 20392, 5632])
        self.assertEqual([p["hq"] for p in r["optional"]], [True] * 4 + [False])
        c["items"][10588]["canHq"] = False
        self.blocked(c, "reward-hq-unavailable")

    def test_level_curve_and_zero_factor(self):
        base = ROOT / "data/original-client"
        old = json.loads((base / "quests/quest-exp.json").read_bytes())
        extended = json.loads((base / "e27-level-cap/quest-exp-1-100.json").read_bytes())
        for key in ("expToNext", "scaledQuestXp", "questExpModifier"):
            self.assertEqual(len(extended[key]), 100)
            self.assertEqual(extended[key][:len(old[key])], old[key])
        level50 = make_rewards(fixture(67116))
        self.assertEqual(level50["expFactor"], 400)
        cap = make_rewards(fixture(70909))
        self.assertEqual((cap["gil"], cap["expFactor"], cap["items"][0]["id"]), (3000, 0, 46148))
        bad = fixture(70909)
        bad["definition"]["level"] = bad["story"]["requirements"]["classJobLevel"] = 101
        self.blocked(bad, "reward-level")

    def test_no_partial_credit(self):
        c = fixture(67699)
        del c["items"][20611]
        self.blocked(c, "reward-item-unavailable")
        for key in ("emote", "currency", "action", "expAmount", "instanceContentUnlock",
                    "otherReward", "gcTypeReward", "systemReward", "unlocks", "generalActions"):
            with self.subTest(field=key):
                c = fixture(67699)
                c["story"]["rewards"][key] = 1
                self.blocked(c, "reward-" + key)

    def test_unknown_or_mismatched_projection(self):
        for key in ("gil", "expFactor", "newAward"):
            with self.subTest(field=key):
                c = fixture(67155)
                c["definition"]["rewards"][key] = 7
                self.blocked(c)
        c = fixture(67155)
        c["definition"]["rewards"]["optionalItems"].reverse()
        self.blocked(c, "reward-item-conflict")
        c = fixture(67155)
        c["definition"]["rewards"]["optionalItems"][0]["hq"] = False
        self.blocked(c, "reward-hq-conflict")
        c = fixture(70909)
        c["story"]["rewards"]["items"][0]["stain"] = 1
        self.blocked(c, "reward-item-columns")

    def test_zero_or_malformed_counts(self):
        c = fixture(70493)
        # Both inputs list the fixed item with a zero quantity in this build.
        self.assertEqual(c["story"]["rewards"]["items"][0]["itemId"], 41759)
        self.blocked(c, "reward-item-count")
        for qty in (True, -1, None, 1.0, 2 ** 31):
            with self.subTest(qty=qty):
                c = fixture(65624)
                c["story"]["rewards"]["items"][0]["count"] = qty
                self.blocked(c, "reward-item-count")

    def test_metadata_is_not_a_paid_reward(self):
        self.blocked(fixture(67133), "reward-otherReward")
        self.blocked(fixture(67775), "reward-emote")
        self.blocked(fixture(65611), "reward-unlocks")
        c = fixture(67155)
        c["definition"]["rewards"]["sheetSpecialColumns"] = {"OtherReward": 2}
        self.blocked(c, "reward-extra-columns")


if __name__ == "__main__":
    unittest.main()
