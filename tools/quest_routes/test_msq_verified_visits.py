"""Verify projected routes against local TC evidence only."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from msq_batch import ROOT, context, unbound_content
from msq_verified_visits import bind, matches, say_route
from msq_sites import make_offer, make_report
from msq_steps import make_steps


def source(q):
    ctx = context(ROOT, q)
    return ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)]


class Visits(unittest.TestCase):
    def test_verified_stages_only(self):
        for q, changed in ((67893, {1, 2, 255}), (69182, {1, 3}), (70489, {1, 3}),
                           (68083, {1, 2}), (70400, {0, 2, 4}), (67772, {0, 1, 2}), (70406, {1, 2, 3})):
            with self.subTest(q=q):
                ctx, original = source(q)
                before = deepcopy(original)
                project, other = (say_route, bind) if q == 70406 else (bind, say_route)
                self.assertIsNone(other(ctx, original))
                result = project(ctx, original)
                self.assertIsNotNone(result)
                self.assertEqual(original, before)
                self.assertFalse(any(stage["block"] for stage in result))
                self.assertFalse(unbound_content(ctx, result))
                self.assertEqual([s["seq"] for s in result], [s["seq"] for s in original])
                self.assertIsNone(project(ctx, result))
                for stage, prior in zip(result, original, strict=True):
                    self.assertEqual(stage != prior, stage["seq"] in changed)
                    self.assertIs(matches(ctx, stage), stage["seq"] in changed)

    def test_airship_and_report(self):
        ctx, original = source(67893)
        result = bind(ctx, original)
        cid, hida, report = [result[n]["sites"][0] for n in (1, 2, -1)]
        self.assertEqual((cid["scenes"], cid["move"]["pop"]), ([3, 4], 6741703))
        self.assertEqual((hida["actor"], hida["scenes"], hida["prompt"], hida["clips"], hida["fade"]),
                         (1000107, [7], "direct", [], False))
        self.assertEqual(hida["move"], dict(territory=156, pop=6606377,
                                           position=[124.716, -15.168, -426.058], yaw=2.86106535))
        self.assertEqual((report["scenes"], report["clips"], report["rewardScene"], report["move"]["pop"]),
                         ([12, 13], [12], 13, 6562405))
        self.assertFalse(matches(ctx, dict(result[2], sites=[dict(hida, prompt="normal")])))
        self.assertFalse(matches(ctx, dict(result[-1], sites=[dict(report, rewardScene=12)])))

    def test_observatory_nested_movie_arguments(self):
        ctx, route = source(69182)
        result = bind(ctx, route)
        gate, boarding = [result[i]["sites"][0] for i in (1, 3)]
        self.assertEqual((gate["actor"], gate["prompt"], gate["scenes"], gate["clips"], gate["move"]["pop"]),
                         (1030533, "normal", [2, 3], [3], 7936302))
        self.assertEqual((boarding["scenes"], boarding["clips"]), ([5, 6], [6]))
        self.assertNotIn("move", boarding)
        changed = deepcopy(ctx["raw"])
        film = next(v for v in changed["scenes"] if v["scene"] == 3)["steps"][1]
        film["args"][3]["select"]["else"]["select"]["if"] = "p1:IsQuestCompleted(QUEST_01)"
        self.assertIsNone(bind(dict(ctx, raw=changed), route))

    def test_volcano_keeps_both_introductions(self):
        result = bind(*source(70489))
        self.assertEqual([(v["actor"], v["scenes"], v["clips"], v["move"]["pop"])
                          for i in (1, 3) for v in result[i]["sites"]],
                         [(1047917, [6, 7], [7], 10398216), (1047925, [15, 16], [16], 10398235)])

    def test_timed_markers(self):
        hospital = bind(*source(68083))
        meeting = bind(*source(70400))
        self.assertEqual(hospital[1]["sites"][0]["scenes"], [8, 9])
        self.assertEqual(hospital[1]["sites"][0]["move"]["pop"], 6997562)
        self.assertEqual(meeting[0]["sites"][0]["scenes"], [0, 1, 2])
        self.assertEqual(meeting[0]["sites"][0]["move"]["pop"], 10312644)
        self.assertEqual(meeting[2]["sites"][0]["scenes"], [12, 13])
        for stage, marker, instance, scenes, clips, prompt in (
                (hospital[2], 2008216, 6865669, [16], [16], None),
                (meeting[4], 2013594, 10318205, [23, 24], [], "normal")):
            site, = stage["sites"]
            self.assertEqual((stage["op"], site["kind"], site["actor"], site["instance"], site["eventAction"]),
                             ("wait", "eobj", marker, instance, 12))
            self.assertEqual((site["scenes"], site["clips"], site.get("prompt")), (scenes, clips, prompt))

    def test_interviews_are_not_repeats(self):
        ctx, route = source(67772)
        start, thancred, interviews, _ = bind(ctx, route)
        self.assertEqual(start["sites"][0]["move"]["pop"], 6184802)
        self.assertEqual(thancred["sites"][0]["scenes"], [10])
        self.assertEqual(interviews["counter"], "UI8AH")
        self.assertEqual([(v["actor"], v["scenes"], v["flag"]) for v in interviews["sites"]],
                         [(1016569, [22], "UI8BL"), (1016570, [24], "UI8AL"), (1011235, [26], "UI8BH")])
        interviews["sites"][0]["scenes"] = [23]
        self.assertFalse(matches(ctx, interviews))

    def test_hanu_say_and_hint_are_distinct(self):
        ctx, route = source(70406)
        result = say_route(ctx, route)
        greeting = result[1]
        self.assertEqual((greeting["op"], greeting["counter"]), ("say", "UI8AL"))
        self.assertEqual([(s["actor"], s["instance"], s["sayBit"], s["sayHint"], s["scenes"])
                          for s in greeting["sites"]],
                         [(1046699, 10312803, 1, 8, [9]), (1046752, 10313135, 2, 10, [11]),
                          (1046753, 10313136, 3, 12, [13])])
        for site in greeting["sites"]:
            self.assertEqual((site["sayText"], site["sayMode"], site["sayRadius"]), ("噢霍卡利", "include", 1.0))
        self.assertEqual([(v["scenes"], v["move"]["pop"]) for i in (2, 3) for v in result[i]["sites"]],
                         [([15, 16], 10313145), ([17, 18], 10313148)])
        for key, value in (("sayBit", True), ("sayBit", 128), ("sayText", ""), ("sayRadius", 8.), ("scenes", [8])):
            changed = deepcopy(greeting)
            changed["sites"][0][key] = value
            self.assertFalse(matches(ctx, changed))

    def test_changed_evidence_is_rejected(self):
        ctx, route = source(70400)
        with patch("msq_verified_visits.review_pops", return_value={}):
            self.assertIsNone(bind(ctx, route))
        self.assertIsNone(bind(dict(ctx, lane="wrong"), route))
        route[4]["block"] = "scene-gap"
        self.assertIsNone(bind(ctx, route))
        ctx, route = source(70406)
        raw = deepcopy(ctx["raw"])
        raw["hooks"]["IsAcceptSayEvent"]["steps"][1]["condition"] = "true"
        self.assertIsNone(say_route(dict(ctx, raw=raw), route))

    def test_unresolved_moon_actions_remain_closed(self):
        # Three investigation sites, two declared cast actions, no observed
        # selection of action 50 vs 41 for each individual site.
        ctx, route = source(70277)
        self.assertIsNone(bind(ctx, route))
        self.assertIsNone(say_route(ctx, route))
        self.assertFalse(matches(ctx, route[1]))


if __name__ == "__main__":
    unittest.main()
