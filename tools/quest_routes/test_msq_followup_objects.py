"""Offline checks for the four reviewed TC follow-up routes."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from msq_batch import ROOT, context, unbound_content
from msq_followup_objects import bind, matches_mixed, matches_snipe, matches_wait
from msq_sites import make_offer, make_report
from msq_steps import make_steps


def source(q):
    ctx = context(ROOT, q)
    return ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)]


class FollowupObjects(unittest.TestCase):
    def test_first_time_conversations_and_action_pairs(self):
        cases = {
            68016: (4, [(2007852, 54, [14, 15], "BL"), (2007854, 54, [16, 17], "BH"),
                        (1021508, None, [22], "AL")]),
            69905: (1, [(1037622, None, [4], "BH"), (2011948, 2, [6, 7], "BL"),
                        (2011949, 41, [8, 9], "CH"), (1037623, None, [10], "AL")]),
            69925: (1, [(1037715, None, [4], "CH"), (1037716, None, [6], "AL"),
                        (1037717, None, [8], "BH"), (1037718, None, [10], "BL"),
                        (2012062, 31, [12, 13], "CL")]),
        }
        for q, (seq, expected) in cases.items():
            with self.subTest(q=q):
                ctx, stages = source(q)
                original = deepcopy(stages)
                route = bind(ctx, stages)
                self.assertEqual(stages, original)
                self.assertFalse(unbound_content(ctx, route))
                mixed = route[seq]
                self.assertTrue(matches_mixed(ctx, mixed))
                self.assertEqual((mixed["op"], mixed["counter"]), ("mixed", "UI8AH"))
                self.assertEqual([(s["actor"], s.get("eventAction"), s["scenes"], s["flag"][3:])
                                  for s in mixed["sites"]], expected)
                self.assertTrue(all(s["kind"] == ("eobj" if "eventAction" in s else "npc")
                                    and not s["fade"] and not s["clips"] for s in mixed["sites"]))
                if q == 68016:
                    report, = route[-1]["sites"]
                    self.assertEqual((report["scenes"], report["rewardScene"]), ([23, 24], 24))
                if q == 69925:
                    care, = route[3]["sites"]
                    self.assertTrue(matches_wait(ctx, route[3]))
                    self.assertEqual((care["actor"], care["kind"], care["eventAction"], care["scenes"]),
                                     (1037719, "npc", 72, [24, 25]))
                    self.assertFalse(matches_wait(ctx, dict(route[3], sites=[dict(care, eventAction=31)])))

    def test_aiming_result_and_fade(self):
        ctx, stages = source(68859)
        route = bind(ctx, stages)
        self.assertTrue(matches_wait(ctx, route[1]))
        self.assertTrue(matches_snipe(ctx, route[2]))
        self.assertFalse(matches_snipe(ctx, route[1]))
        self.assertFalse(matches_wait(ctx, route[2]))
        look, = route[1]["sites"]
        aim, = route[2]["sites"]
        self.assertEqual((look["instance"], look["scenes"], look["eventAction"]), (7926539, [4, 5], 50))
        self.assertEqual((aim["instance"], aim["scenes"], aim["snipeScene"]), (7980652, [9, 10, 11], 10))
        self.assertTrue(aim["fade"] and not aim["clips"] and "move" not in aim)
        for edit in (dict(snipeScene=9), dict(scenes=[9, 11]), dict(fade=False), dict(instance=7926539)):
            self.assertFalse(matches_snipe(ctx, dict(route[2], sites=[dict(aim, **edit)])))

    def test_never_authorize_a_repeat_or_replacement(self):
        ctx, stages = source(69905)
        mixed = bind(ctx, stages)[1]
        for index, change in ((0, dict(scenes=[5])), (1, dict(flag="UI8BH")), (2, dict(eventAction=2)),
                              (3, dict(scenes=[11])), (1, dict(kind="npc")), (2, dict(instance=8929611))):
            altered = deepcopy(mixed)
            altered["sites"][index].update(change)
            self.assertFalse(matches_mixed(ctx, altered))
        self.assertFalse(matches_mixed(ctx, dict(mixed, sites=mixed["sites"][:-1])))
        self.assertFalse(matches_mixed(ctx, dict(mixed, counter="UI8AL")))
        self.assertFalse(matches_mixed(context(ROOT, 69925), mixed))

    def test_atomic_refusal(self):
        for q, edit in ((68859, "cancel"), (68859, "option"), (69905, "flag"), (69905, "action"),
                        (69925, "npc"), (69925, "repeat"), (68016, "report"), (68016, "area"),
                        (68821, "unreviewed"), (68851, "unreviewed")):
            with self.subTest(q=q, edit=edit):
                ctx, stages = source(q)
                raw = ctx["raw"]
                calls = {v["scene"]: v["steps"] for v in raw["scenes"]}
                if edit == "cancel":
                    calls[10][2]["condition"] = "ret#1 == SNIPE_RESULT_SUCCESS"
                elif edit == "option":
                    raw["defines"]["SNP0"]["value"] = 29
                elif edit == "flag":
                    raw["hooks"]["IsAnnounce"]["steps"].clear()
                elif edit == "action":
                    raw["defines"]["EVENTACTION1"]["value"] = 2
                elif edit == "npc":
                    stages[3]["sites"][0]["instance"] += 1
                elif edit == "repeat":
                    calls[5].clear()
                elif edit == "report":
                    calls[23].clear()
                elif edit == "area":
                    ctx["definition"]["steps"][4]["areaRows"][0]["radius"] = 1
                original = deepcopy(stages)
                self.assertIsNone(bind(ctx, stages))
                self.assertEqual(stages, original)


if __name__ == "__main__":
    unittest.main()
