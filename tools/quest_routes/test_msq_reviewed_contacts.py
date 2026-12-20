"""Local projection and refusal checks. No host, save or native process."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from msq_batch import ROOT, context, unbound_content, validate_stage
from msq_reviewed_contacts import _candle, _say, bind, matches, say_route
from msq_sites import _script, make_offer, make_report
from msq_steps import make_steps


def source(q):
    ctx = context(ROOT, q)
    return ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)]


class ReviewedContacts(unittest.TestCase):
    def test_existing_batch_contract_for_picker_wait_and_report(self):
        for q, project, indices in ((68864, bind, (3, 4)), (68846, say_route, (-1,))):
            ctx, base = source(q)
            route = project(ctx, base)
            script = Counter(v["scene"] for v in ctx["raw"]["scenes"])
            for i in indices:
                with self.subTest(q=q, seq=route[i]["seq"]):
                    self.assertTrue(matches(ctx, route[i]))
                    validate_stage(ctx["definition"]["steps"][i], route[i], script, verified_contact=route[i])

    def test_two_routes_are_disjoint_and_atomic(self):
        for q, project, other, changed in ((68846, say_route, bind, [1, 2, 3, 255]),
                                           (68864, bind, say_route, [3, 4])):
            with self.subTest(q=q):
                ctx, base = source(q)
                before = deepcopy(base)
                route = project(ctx, base)
                self.assertEqual(base, before)
                self.assertIsNone(other(ctx, base))
                self.assertIsNone(project(ctx, route))
                self.assertFalse(unbound_content(ctx, route) or any(v["block"] for v in route))
                self.assertEqual([v["seq"] for v in route if matches(ctx, v)], changed)
                self.assertEqual([a["seq"] for a, b in zip(route, before, strict=True) if a != b], changed)
                self.assertFalse(any(matches(ctx, v) for v in base))
                base[changed[0]] = route[changed[0]]
                self.assertIsNone(project(ctx, base))
        ctx, base = source(69216)
        self.assertIsNone(bind(ctx, base))
        self.assertIsNone(say_route(ctx, base))

    def test_candle_has_separate_item_and_wait_targets(self):
        ctx, base = source(68864)
        route = bind(ctx, base)
        self.assertEqual([v["op"] for v in route], ["accept", "talk", "talk", "interact", "wait", "complete"])
        picker, = route[3]["sites"]
        wait, = route[4]["sites"]
        self.assertEqual((picker["actor"], picker["instance"], picker["scenes"], picker["selectScene"],
                          picker["selectItem"], picker["selectFrom"], picker["selectCounter"]),
                         (2009871, 7927399, [9, 10], 9, 2002546, 2, "UI8BH"))
        self.assertEqual((wait["actor"], wait["instance"], wait["scenes"], wait["clips"], wait["eventAction"]),
                         (2009872, 7927401, [14, 15], [15], 12))
        self.assertNotIn("selectItem", wait)
        self.assertFalse(picker["clips"] or picker["fade"] or wait["fade"])

    def test_say_hints_cannot_advance(self):
        ctx, base = source(68846)
        route = say_route(ctx, base)
        for i, phrase in enumerate(("菲奧", "菲奧幫幫我嘛", "我可愛又美麗的小樹枝菲奧"), 1):
            stage = route[i]
            site, = stage["sites"]
            self.assertEqual(stage["op"], "say")
            self.assertEqual((site["territory"], site["actor"], site["instance"]), (816, 2009827, 7929736))
            self.assertEqual((site["sayHint"], site["sayText"], site["sayRadius"], site["sayBit"]),
                             (6*i-4, phrase, 1.0, 1))
            self.assertEqual(site["scenes"], [6*i-3])
            self.assertEqual(site["clips"], [15] if i == 3 else [])
            self.assertFalse(matches(ctx, dict(stage, op="interact")))
            self.assertFalse(matches(ctx, dict(stage, sites=[dict(site, scenes=[site["sayHint"]])])))
        report, = route[-1]["sites"]
        self.assertEqual((report["scenes"], report["clips"], report["rewardScene"]), ([24, 25], [25], 25))
        self.assertFalse(matches(ctx, dict(route[-1], sites=[dict(report, rewardScene=24)])))

    def test_refuse_substituted_stage(self):
        for q, project, seq, patches in (
            (68846, say_route, 1, [dict(sayBit=True), dict(sayRadius=2.0), dict(sayHint=8), dict(sayText="")]),
            (68846, say_route, 3, [dict(clips=[]), dict(sayText="菲奧"), dict(instance=7929735)]),
            (68864, bind, 3, [dict(selectItem=2002547), dict(selectFrom=3), dict(scenes=[9])]),
            (68864, bind, 4, [dict(eventAction=1), dict(scenes=[15]), dict(instance=7927399)])):
            ctx, base = source(q)
            stage = project(ctx, base)[seq]
            for patch in patches:
                with self.subTest(q=q, patch=patch):
                    self.assertFalse(matches(ctx, dict(stage, sites=[dict(stage["sites"][0], **patch)])))

    def test_reject_hook_drift_independently_of_source_digest(self):
        for q, project, verify, hook, index in (
            (68846, say_route, _say, "IsAcceptSayEvent", 0),
            (68846, say_route, _say, "IsAcceptSayEvent", 4),
            (68846, say_route, _say, "IsAcceptSayEvent", 8),
            (68864, bind, _candle, "IsTargetingPossible", 0),
            (68864, bind, _candle, "IsEventItemUsable", 0)):
            with self.subTest(q=q, hook=hook, index=index):
                ctx, base = source(q)
                ctx["raw"]["hooks"][hook]["steps"][index]["condition"] = "true"
                with self.assertRaises(ValueError):
                    verify(ctx, list(base), _script(ctx))
                self.assertIsNone(project(ctx, base))

    def test_missing_continuation_closes_the_whole_route(self):
        for q, project, scene in ((68846, say_route, 15), (68864, bind, 10), (68864, bind, 14),
                                  (68864, bind, 15)):
            with self.subTest(q=q, scene=scene):
                ctx, base = source(q)
                _script(ctx)[scene].clear()
                self.assertIsNone(project(ctx, base))


if __name__ == "__main__":
    unittest.main()
