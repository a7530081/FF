"""Offline checks for the three reviewed interview chains. No server or client."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from msq_batch import ROOT, context, read, unbound_content
from msq_grouped_flags import bind, matches
from msq_sites import make_offer, make_report
from msq_steps import make_steps


def source(q):
    ctx = context(ROOT, q)
    return ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)]


class GroupedFlags(unittest.TestCase):
    def test_only_reviewed_gaps_are_replaced_together(self):
        for q, gaps in ((68026, ["special-objective"]), (67159, ["objective-count", "scene-target-count"]),
                        (69928, ["objective-count", "wait-at-location"])):
            with self.subTest(q=q):
                ctx, original = source(q)
                self.assertEqual([s["block"] for s in original if s["block"]], gaps)
                self.assertEqual(unbound_content(ctx, original), "unbound-clip")
                before = deepcopy(original)
                result = bind(ctx, original)
                self.assertIsNotNone(result)
                self.assertEqual(before, original)
                self.assertIsNot(result, original)
                self.assertFalse(any(s["block"] for s in result))
                self.assertFalse(unbound_content(ctx, result))
                self.assertEqual([s["seq"] for s in original], [s["seq"] for s in result])
                self.assertEqual(sum(a != b for a, b in zip(original, result)), 2)
                for old, stage in zip(original, result):
                    self.assertIs(matches(ctx, stage), old != stage)
                self.assertIsNone(bind(ctx, result))
                original[-1]["sites"][0]["fade"] = 0
                self.assertIsNone(bind(ctx, original))

    def test_rescues_share_a_count_and_only_the_pirate_is_untimed(self):
        ctx, original = source(68026)
        _, group, report = bind(ctx, original)
        self.assertEqual((group["op"], group["counter"]), ("mixed", ""))
        self.assertEqual([(s["actor"], s["instance"], s["scenes"], s.get("eventAction"), s["flag"])
                          for s in group["sites"]], [
            (1019990, 6836873, [6, 7], 26, "UI8BH"), (1019991, 6836876, [9, 10], 26, "UI8BH"),
            (1019992, 6836883, [12], None, "UI8AL")])
        self.assertTrue(all(s["kind"] == "npc" and s["territory"] == 613 and not s["fade"] and not s["clips"]
                            for s in group["sites"]))
        self.assertEqual(report["sites"], [dict(original[-1]["sites"][0],
                                                scenes=[17, 18, 19], clips=[18], rewardScene=19)])
        for i, key, value in ((0, "eventAction", 35), (1, "scenes", [9, 11]), (1, "flag", "UI8BL"),
                              (2, "eventAction", 26), (0, "instance", 6843215), (0, "fade", 0)):
            with self.subTest(i=i, key=key):
                wrong = deepcopy(group)
                wrong["sites"][i][key] = value
                self.assertFalse(matches(ctx, wrong))
        report["sites"][0]["rewardScene"] = 18
        self.assertFalse(matches(ctx, report))

    def test_five_hw_departures_and_only_then_the_moglin_movie(self):
        ctx, original = source(67159)
        _, group, film, _ = bind(ctx, original)
        self.assertEqual((group["op"], group["counter"]), ("talk", ""))
        self.assertEqual([(s["actor"], s["instance"], s["scenes"], s["flag"]) for s in group["sites"]], [
            (1013586, 5888306, [2], "UI8CL"), (1013587, 5888308, [3], "UI8AL"),
            (1013588, 5888309, [4], "UI8BH"), (1013589, 5888310, [5], "UI8BL"),
            (1013590, 5888311, [6], "UI8CH")])
        self.assertEqual(film["op"], "talk")
        self.assertEqual(film["sites"], [dict(original[0]["sites"][0], scenes=[10], clips=[10])])
        group["sites"][3]["actor"] = 1013591
        self.assertFalse(matches(ctx, group))
        film["sites"][0]["scenes"] = [9, 10]
        self.assertFalse(matches(ctx, film))

    def test_wait_preserves_the_prompt_clip_and_camp_landing(self):
        ctx, original = source(69928)
        _, group, previous, wait, _ = bind(ctx, original)
        self.assertEqual((group["op"], group["counter"]), ("talk", ""))
        self.assertEqual([(s["actor"], s["instance"], s["scenes"], s["flag"]) for s in group["sites"]],
                         [(1038790, 9038518, [3], "UI8BH"), (1038791, 9038519, [4], "UI8AL")])
        self.assertEqual(previous, original[2])
        self.assertEqual(wait, dict(seq=3, op="wait", block="", sites=[dict(
            kind="eobj", actor=2012107, instance=8951128, territory=958, position=[279.406, 10.828, -232.969],
            scenes=[6, 7], clips=[7], prompt="normal", fade=False, eventAction=12,
            move=dict(territory=958, pop=8954276, position=[-409.104, 22.0, 417.001], yaw=0.94943053))]))
        for key, value in (("prompt", "flag"), ("scenes", [7]), ("eventAction", 11), ("clips", [])):
            wrong = deepcopy(wait)
            wrong["sites"][0][key] = value
            self.assertFalse(matches(ctx, wrong))
        with patch("msq_grouped_flags.review_pops", return_value={}):
            self.assertIsNone(bind(ctx, original))
            self.assertFalse(matches(ctx, wait))

    def test_counter_and_actor_disagreements_remain_closed(self):
        for q in (67159, 68026, 69928):
            for error in ("field", "actor", "announce", "accept", "qty", "clip"):
                with self.subTest(q=q, error=error):
                    ctx, stages = source(q)
                    step = ctx["definition"]["steps"][1]
                    raw = ctx["raw"]
                    if error == "field":
                        if q == 67159:
                            step["todos"][0]["counter"] = "UI8AL"
                        else:
                            step["counters"][0]["var"] = "UI8AL"
                    elif error == "actor":
                        step["targetEnpc"][0]["enpcBaseId"] += 1
                    elif error in ("announce", "accept"):
                        name = "IsAnnounce" if error == "announce" else "IsAcceptEvent"
                        branch = next(v for v in raw["hooks"][name]["steps"]
                                      if "== SEQ_1 and p3 ==" in v.get("condition", ""))
                        branch["args"] = [not branch["args"][0]]
                    elif error == "qty":
                        step["todos"][0]["qty"] += 1
                    else:
                        call = next(v for n in raw["scenes"] for v in n["steps"] if v["method"] == "PlayCutScene")
                        call["cutsceneIds"][0] += 1
                    self.assertIsNone(bind(ctx, stages))

    def test_empty_heads_repeats_and_prompt_cancel_are_required(self):
        for q, n, field, value in ((68026, 6, "args", [1]), (68026, 9, "method", "Wait"),
                                    (68026, 22, "text", "?"), (68026, 18, "method", "FadeIn"),
                                    (69928, 6, "condition", "ret#2 == true"), (67159, 10, "args", [1])):
            with self.subTest(q=q, n=n):
                ctx, original = source(q)
                steps = ctx["raw"]["scenes"][n]["steps"]
                index = {22: 1, 18: 3, 6: 3 if q == 69928 else 0}.get(n, 0)
                steps[index][field] = value
                self.assertIsNone(bind(ctx, original))
        self.assertIsNone(bind({"id": 1}, []))
        self.assertFalse(matches({"id": 1}, {}))

    def test_action_names_and_cast_durations_from_tc(self):
        entries = read(ROOT, "work/codex/lookups/05-event-actions.json")["declared_parameter_ids"]
        self.assertEqual({v["id"]: (v["row"]["Name"], v["row"]["CastTime"])
                          for v in entries if v["id"] in (12, 26)}, {26: ("救助", 2), 12: ("等待", 5)})


if __name__ == "__main__":
    unittest.main()
