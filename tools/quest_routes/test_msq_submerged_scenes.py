"""Check local TC scene and placement evidence without starting the game."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from msq_batch import ROOT, compile_row, context, providers, read, unbound_content
from msq_submerged_scenes import bind, matches, ruby_loan
from msq_sites import make_offer, make_report
from msq_steps import make_steps


def source(q=69304):
    ctx = context(ROOT, q)
    return ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)]


class Submerged(unittest.TestCase):
    def test_crossing_comes_before_the_arrival_dialogue(self):
        ctx, original = source()
        before = deepcopy(original)
        self.assertEqual(unbound_content(ctx, original), "unbound-clip")
        result = bind(ctx, original)
        self.assertIsNotNone(result)
        self.assertEqual(original, before)
        self.assertEqual(result[0], original[0])
        self.assertEqual(result[1]["sites"], [dict(original[1]["sites"][0], scenes=[7], clips=[7], move=dict(
            territory=813, pop=8260364, position=[-614.362, 27.73, 815.088], yaw=.67345102))])
        self.assertEqual(result[2]["sites"], [dict(original[2]["sites"][0], scenes=[8, 9])])
        self.assertEqual(result[4]["sites"], [dict(original[4]["sites"][0], scenes=[28, 29], fade=True, move=dict(
            territory=813, pop=8306951, position=[-132.253, 9.573, 699.554], yaw=2.52217437))])
        self.assertEqual(result[5]["sites"], [dict(original[5]["sites"][0], scenes=[35, 36], fade=True)])
        self.assertEqual(result[-1]["sites"], [dict(original[-1]["sites"][0], scenes=[38, 39], rewardScene=39)])
        self.assertFalse(unbound_content(ctx, result))
        self.assertFalse(any(s["block"] for s in result))
        self.assertIsNone(bind(ctx, result))
        for i, stage in enumerate(result):
            self.assertIs(matches(ctx, stage), i > 0)
        self.assertIsNone(ruby_loan(ctx, original))

    def test_submerged_objects_require_three_distinct_timed_removals(self):
        ctx, original = source()
        stage = bind(ctx, original)[3]
        self.assertEqual((stage["op"], stage["counter"]), ("wait", "UI8AL"))
        self.assertEqual([(s["actor"], s["instance"], s["position"], s["scenes"], s["eventAction"])
                          for s in stage["sites"]], [
            (2010278, 8260365, [-655.5058, -40.2828, 743.2352], [15, 16], 1),
            (2010280, 8260366, [-630.3964, -29.8446, 752.5603], [17, 18], 1),
            (2010282, 8260367, [-663.119, -25.7046, 738.8517], [19, 20], 1)])
        self.assertTrue(all(s["territory"] == 813 and s["kind"] == "eobj" and not s["clips"]
                            and not s["fade"] for s in stage["sites"]))
        actions = read(ROOT, "work/codex/lookups/05-event-actions.json")["declared_parameter_ids"]
        self.assertEqual([(v["row"]["Name"], v["row"]["CastTime"]) for v in actions if v["id"] == 1],
                         [("實行", 2)])
        self.assertFalse(matches(ctx, original[3]))

    def test_reject_alternate_handlers_or_positions(self):
        ctx, original = source()
        route = bind(ctx, original)
        for i, key, value in ((1, "scenes", [6, 7]), (1, "clips", []), (2, "scenes", [9]),
                              (3, "instance", 8260371), (3, "scenes", [16]), (3, "eventAction", True),
                              (3, "position", [-655.5058, 0., 743.2352]), (4, "move", route[1]["sites"][0]["move"]),
                              (5, "actor", 1032533), (6, "rewardScene", 38)):
            with self.subTest(i=i, key=key):
                stage = deepcopy(route[i])
                stage["sites"][0][key] = value
                self.assertFalse(matches(ctx, stage))
        with patch("msq_submerged_scenes.review_pops", return_value={}):
            self.assertIsNone(bind(ctx, original))
            self.assertFalse(matches(ctx, route[1]))

    def test_ambiguous_evidence_leaves_the_entire_route_closed(self):
        for change in ("actor", "clip", "line", "guard", "empty", "menu", "jump", "reward", "input"):
            with self.subTest(change=change):
                ctx, route = source()
                raw = ctx["raw"]
                ops = {s["scene"]: s["steps"] for s in raw["scenes"]}
                if change == "actor":
                    next(v for v in ctx["dispatch"]["interactions"] if v["headScene"] == 7)["confidence"] = "join"
                elif change == "clip":
                    ops[7][1]["cutsceneLines"] = [17]
                elif change == "line":
                    next(v for v in ctx["story"]["text"]["dialogue"] if v["key"] == "YSHTOLA_000_057")["text"] = "?"
                elif change == "guard":
                    raw["hooks"]["IsAcceptEvent"]["steps"][14]["args"] = [True]
                elif change == "empty":
                    ops[17][0]["args"] = [1]
                elif change == "menu":
                    next(v for v in ops[29] if v["method"] == "Menu")["id"] += 1
                elif change == "jump":
                    ops[36][111]["raw"]["dir"] = "backward"
                elif change == "reward":
                    ops[39][287]["condition"] = "true"
                else:
                    route[2]["sites"][0]["instance"] = 8260348
                self.assertIsNone(bind(ctx, route))

    def test_ruby_teaching_lands_before_the_report(self):
        ctx, original = source(68020)
        before = deepcopy(original)
        info = ruby_loan(ctx, original)
        result = bind(ctx, original)
        self.assertEqual(original, before)
        self.assertIsNone(bind(ctx, result))
        self.assertFalse(matches(ctx, original[1]))
        self.assertEqual((info["scene"], info["film"], info["screenImage"], info["howTo"],
                          info["mount"], info["reward"]), (5, 1414, 456, 238, 118, 340))
        self.assertEqual(info["teaching"], dict(original[1]["sites"][0], scenes=[4, 5], clips=[5], fade=True))
        self.assertEqual(info["landing"], (613, 6841288, "QST_StmBda308",
                                            (306.763, -115.517, -332.427), -2.34147166))
        self.assertEqual((info["report"], info["reportScene"]), (6830042, 7))
        self.assertTrue(info["reloanOptional"])
        self.assertEqual(info["reloan"], dict(kind="npc", actor=1021614, instance=6873400,
                         territory=613, position=[321.492, -120.42, -299.764], scenes=[9], clips=[], fade=False))
        self.assertFalse(info["scenePinned"])
        self.assertEqual(unbound_content(ctx, original), "unbound-clip")
        self.assertEqual(result, [
            original[0],
            dict(seq=1, op="talk", block="", sites=[dict(kind="npc", actor=1019969, instance=6830037,
                 territory=613, position=[322.567, -120.42, -300.505], scenes=[4, 5], clips=[5], fade=True,
                 move=dict(territory=613, pop=6841288, position=[306.763, -115.517, -332.427], yaw=-2.34147166))]),
            original[2],
        ])
        self.assertEqual(result[-1]["sites"], [dict(kind="npc", actor=1019970, instance=6830042, territory=613,
                         position=[19.436, -197.541, -143.932], scenes=[7], clips=[], fade=False)])
        self.assertEqual([s["seq"] for s in result if matches(ctx, s)], [1])
        self.assertFalse(unbound_content(ctx, result))
        row = compile_row(ctx, providers())
        self.assertEqual(row["steps"], result)
        self.assertFalse(row["rewards"]["block"])

    def test_ruby_rejects_a_wrong_landing_or_loan_in_the_required_path(self):
        ctx, original = source(68020)
        stage = bind(ctx, original)[1]
        site = stage["sites"][0]
        for attrs in (dict(scenes=[5]), dict(scenes=[4, 9]), dict(clips=[]), dict(fade=False),
                      dict(move=dict(site["move"], pop=6829508)), dict(move=dict(site["move"], yaw=0)),
                      dict(actor=1021614, instance=6873400)):
            with self.subTest(attrs=attrs):
                self.assertFalse(matches(ctx, dict(stage, sites=[dict(site, **attrs)])))
        with patch("msq_reviewed_passages.landing.review_pops", return_value={}):
            self.assertIsNone(bind(ctx, original))
            self.assertFalse(matches(ctx, stage))
            self.assertEqual(compile_row(ctx, providers())["steps"][-1]["block"], "unbound-clip")

    def test_cannot_use_reloan_as_reward_or_replace_tutorial(self):
        for change in ("cancel", "loan", "howto", "film", "reward", "report", "gate"):
            with self.subTest(change=change):
                ctx, route = source(68020)
                raw = ctx["raw"]
                if change == "cancel":
                    raw["scenes"][9]["steps"][6]["condition"] = "ret#5 == true"
                elif change == "loan":
                    raw["defines"]["MOUNT0"]["value"] = 119
                elif change == "howto":
                    raw["scenes"][5]["steps"][28]["args"] = []
                elif change == "film":
                    raw["scenes"][5]["steps"][4]["cutsceneIds"] = [1412]
                elif change == "reward":
                    route[-1]["sites"][0]["instance"] = 6873400
                elif change == "report":
                    raw["scenes"][7]["steps"][7]["condition"] = "true"
                else:
                    next(op for op in raw["hooks"]["IsAnnounce"]["steps"]
                         if op.get("condition", "").endswith("p3 == ACTOR7"))["args"] = [True]
                self.assertIsNone(ruby_loan(ctx, route))
                self.assertIsNone(bind(ctx, route))


if __name__ == "__main__":
    unittest.main()
