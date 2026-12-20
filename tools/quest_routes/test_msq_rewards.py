"""Reward-only checks against a handful of source rows and mutated copies.

Run with the project Python and -I -S -B -X utf8. Does not access a save,
start a service, or regenerate the batch.
"""
import json
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from msq_batch import ROOT, context
from msq_rewards import _EMOTE_ROUTES, make_rewards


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

    def test_current_needs_no_synthetic_item(self):
        # Only the completion+payment join is creditable, never an extra inventory item.
        for qid, gil in ((67144, 867), (67153, 5000), (67204, 705), (70424, 970)):
            with self.subTest(qid=qid):
                c = fixture(qid)
                self.assertEqual(make_rewards(c), {
                    "gil": gil, "expFactor": 400, "items": [], "optional": [], "block": ""})
                self.assertEqual(c["story"]["rewards"]["otherReward"]["id"], 2)
                self.assertEqual(len(c["story"]["rewards"]["unlocks"]), 1)

    def test_current_keeps_fixed_and_optional_inventory(self):
        c = fixture(68069)
        self.assertEqual(make_rewards(c), {
            "gil": 802, "expFactor": 400, "items": [{"id": 19817, "count": 1, "hq": False}],
            "optional": [{"id": 18562, "count": 1, "hq": True},
                         {"id": 18563, "count": 1, "hq": True},
                         {"id": 5678, "count": 3, "hq": False}], "block": ""})
        del c["items"][18563]
        self.blocked(c, "reward-item-unavailable")

    def test_current_requires_exact_quest_and_source_route(self):
        c = fixture(67144)
        c["story"]["expansion"]["id"] = True
        self.blocked(c, "reward-current-route")
        c = fixture(67144)
        c["id"] = c["story"]["id"] = c["definition"]["questId"] = 67133
        self.blocked(c, "reward-current-route")
        c = fixture(70424)
        c["lane"] = "hw-1"
        self.blocked(c, "reward-current-route")
        c = fixture(67144)
        read = Path.read_bytes
        for target in ("main.json", "flight.json"):
            with self.subTest(source=target):
                def corrupt(path):
                    return read(path) + (b" " if path.name == target else b"")
                with patch.object(Path, "read_bytes", corrupt):
                    self.blocked(c, "reward-current-source")
        with patch.object(Path, "read_bytes", side_effect=FileNotFoundError):
            self.blocked(c, "reward-current-source")

    def test_current_rejects_ambiguous_special_columns(self):
        for key, value in (("id", 2.0), ("name", ""), ("extra", 1)):
            with self.subTest(column=key):
                c = fixture(67144)
                c["story"]["rewards"]["otherReward"][key] = value
                self.blocked(c, "reward-otherReward")
        c = fixture(67153)
        c["definition"]["rewards"]["sheetSpecialColumns"]["Extra"] = 1
        self.blocked(c, "reward-extra-columns")
        c = fixture(67153)
        del c["definition"]["rewards"]["otherReward"]
        self.blocked(c, "reward-otherReward")
        c = fixture(67153)
        c["definition"]["rewards"]["unlocks"] = []
        self.blocked(c, "reward-unlocks")
        c = fixture(67153)
        c["definition"]["rewards"]["systemRewards"] = [1]
        self.blocked(c, "reward-systemRewards")
        c = fixture(67153)
        c["story"]["rewards"]["gcTypeReward"] = 1
        self.blocked(c, "reward-gcTypeReward")
        c = fixture(67153)
        c["story"]["questParams"].append({"instruction": "UNLOCK_NEW", "value": 1})
        self.blocked(c, "reward-unlocks")

    def test_separate_duty_compass_and_attunement_stay_closed(self):
        for qid in (66726, 66897, 65611, 65620, 65902, 65905, 67183, 67196, 68043, 68816):
            with self.subTest(qid=qid):
                self.blocked(fixture(qid), "reward-unlocks")
        self.blocked(fixture(67133), "reward-otherReward")

    def test_emote_host_bindings_match_all_eight_quests(self):
        host = (ROOT / "src/Reimagined.Runs/CollectionActivityView.cs").read_text(encoding="utf-8")
        table = host.split("CollectionQuestEmotes =", 1)[1].split("];", 1)[0]
        triples = [tuple(map(int, row)) for row in
                   re.findall(r"^\s*\((\d+), (\d+), (\d+)\),\s*$", table, re.M)]
        self.assertEqual(set(_EMOTE_ROUTES), {67775, 67777, 68016, 68498, 68558, 68612, 68684, 69602})
        for qid, (_, emote, link) in _EMOTE_ROUTES.items():
            with self.subTest(qid=qid):
                self.assertEqual([t for t in triples if t[0] == qid or t[1] == emote],
                                 [(qid, emote, link)])

    def test_emote_payments_keep_the_existing_host_schema(self):
        for qid, gil in ((68498, 752), (68558, 969), (68612, 2000), (68684, 2490), (69602, 0)):
            with self.subTest(qid=qid):
                self.assertEqual(make_rewards(fixture(qid)), {
                    "gil": gil, "expFactor": 20, "items": [], "optional": [], "block": ""})

    def test_emote_choices_keep_order_hq_and_missing_item_gate(self):
        for qid, gil, factor, ids, hq in (
                (67777, 1200, 20, [20601, 20602, 20603, 20605, 5826], False),
                (68016, 829, 400, [18207, 18213, 18219, 18231, 5673], True)):
            with self.subTest(qid=qid):
                c = fixture(qid)
                expected = [{"id": k, "count": 1, "hq": hq} for k in ids[:-1]]
                expected.append({"id": ids[-1], "count": 3, "hq": False})
                self.assertEqual(make_rewards(c), {
                    "gil": gil, "expFactor": factor, "items": [], "optional": expected, "block": ""})
                del c["items"][ids[0]]
                self.blocked(c, "reward-item-unavailable")
        c = fixture(67775)
        self.assertFalse(make_rewards(c)["block"])
        del c["items"][make_rewards(c)["optional"][0]["id"]]
        self.blocked(c, "reward-item-unavailable")

    def test_emote_requires_exact_route_and_both_views(self):
        c = fixture(68498)
        c["lane"] = "sb-1"
        self.blocked(c, "reward-emote-route")
        c = fixture(68498)
        c["story"]["expansion"]["id"] = 2.0
        self.blocked(c, "reward-emote-route")
        for qid in (68558, 68499):
            c = fixture(68498)
            c["id"] = c["story"]["id"] = c["definition"]["questId"] = qid
            self.blocked(c, "reward-emote")
        for side in ("sheet", "mirror", "both"):
            for key, value in (("id", 166.0), ("id", 172), ("name", "打招呼"), ("link", 68498)):
                with self.subTest(side=side, key=key, value=value):
                    c = fixture(68498)
                    if side != "mirror":
                        c["story"]["rewards"]["emote"][key] = value
                    if side != "sheet":
                        c["definition"]["items"]["rewards"]["emote"][key] = value
                    self.blocked(c, "reward-emote")
        c = fixture(68498)
        for view in (c["story"]["rewards"], c["definition"]["items"]["rewards"]):
            view.update(emote=None, unlocks=[])
        self.blocked(c, "reward-emote")
        c = fixture(68498)
        del c["definition"]["items"]["rewards"]["evidence"]
        self.blocked(c, "reward-emote-projection")

    def test_emote_source_is_required_and_link_is_not_inferred(self):
        c = fixture(68498)
        path = ROOT / "data/original-client/e27-sys-emotes/emotes.json"
        raw = path.read_bytes()
        with patch.object(Path, "read_bytes", return_value=raw + b" "):
            self.blocked(c, "reward-emote-source")
        with patch.object(Path, "read_bytes", side_effect=FileNotFoundError):
            self.blocked(c, "reward-emote-source")
        for key, value in (("unlockLink", 166), ("unlockLink", 68498.0), ("timeline0", 0)):
            with self.subTest(key=key, value=value):
                source = json.loads(raw)
                source["emotes"]["166"][key] = value
                with patch("msq_rewards._reviewed_json", return_value=source):
                    self.blocked(c, "reward-emote-source")

    def test_emote_rejects_other_unlocks_and_parameters(self):
        for side in ("story", "definition"):
            c = fixture(68498)
            c[side]["unlockParams"] = [{"instruction": "UNLOCK_NEW", "value": 1}]
            self.blocked(c, "reward-unlocks")
        for instruction in ("UNLOCK_NEW", "SCREENIMAGE0"):
            c = fixture(68498)
            c["story"]["questParams"].append({"instruction": instruction, "value": 1})
            self.blocked(c, "reward-unlocks")
        for mirror in (False, True):
            for value in ([], [{"kind": "emote", "name": "練拳"}]):
                c = fixture(68498)
                row = c["definition"]["items"] if mirror else c["story"]
                row["rewards"]["unlocks"] = value
                self.blocked(c, "reward-unlocks")

    def test_emote_rejects_extra_special_rewards_on_either_side(self):
        for mirror in (False, True):
            for field in ("currency", "action", "otherReward", "instanceContentUnlock",
                          "gcTypeReward", "expAmount", "generalActions", "systemReward"):
                with self.subTest(mirror=mirror, field=field):
                    c = fixture(68498)
                    row = c["definition"]["items"] if mirror else c["story"]
                    row["rewards"][field] = 1
                    self.blocked(c, "reward-" + field)
        for field, value in (("sheetSpecialColumns", {"Emote": 166}), ("systemRewards", [1])):
            c = fixture(68498)
            c["definition"]["items"]["rewards"][field] = value
            self.blocked(c)

    def test_missing_optional_rewards_are_never_skipped(self):
        for qid in (67773, 67774, 67775, 67776, 70282):
            c = fixture(qid)
            expected = c["story"]["rewards"]["optionalItems"]
            self.assertEqual(len(expected), 5)
            self.assertEqual(make_rewards(c)["optional"], [
                dict(id=t["itemId"], count=t["count"], hq=t["hq"]) for t in expected])
            for option in expected:
                item = option["itemId"]
                with self.subTest(qid=qid, item=item):
                    self.blocked(dict(c, items={k: v for k, v in c["items"].items() if k != item}),
                                 "reward-item-unavailable")

    def test_metadata_is_not_a_paid_reward(self):
        self.blocked(fixture(67133), "reward-otherReward")
        self.blocked(fixture(65611), "reward-unlocks")
        c = fixture(67155)
        c["definition"]["rewards"]["sheetSpecialColumns"] = {"OtherReward": 2}
        self.blocked(c, "reward-extra-columns")


if __name__ == "__main__":
    unittest.main()
