"""Local, read-only passage tests against the TC sources."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
from msq_reviewed_passages import bind, matches, review_ruby
from msq_sites import make_offer, make_report
from msq_steps import make_steps


def source(q):
    ctx = batch.context(batch.ROOT, q)
    return ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)]


class ReviewedPassages(unittest.TestCase):
    def test_festival_entry_and_guarded_reward(self):
        import msq_scene_routes
        ctx, original = source(67776)
        snapshot = deepcopy(original)
        route = msq_scene_routes.bind(ctx, original)
        self.assertEqual(original, snapshot)
        self.assertEqual(route[1:-1], original[1:-1])
        offer, = route[0]["sites"]
        self.assertEqual((offer["territory"], offer["move"]["territory"], offer["move"]["pop"]),
                         (155, 418, 6197372))
        site, = route[-1]["sites"]
        self.assertEqual((site["actor"], site["scenes"], site["clips"], site["prompt"], site["rewardScene"]),
                         (1016590, [25, 26, 27], [26], "normal", 27))
        self.assertNotIn("move", site)
        for scene, method, key, value in ((25, "CancelEventScene", "condition", "always"),
                                           (26, "PlayCutScene", "cutsceneIds", [1153]),
                                           (27, "Talk", "speaker", "unverified")):
            changed = deepcopy(ctx)
            calls = next(s["steps"] for s in changed["raw"]["scenes"] if s["scene"] == scene)
            next(v for v in calls if v["method"] == method)[key] = value
            self.assertIsNone(msq_scene_routes.bind(changed, original))
        changed = deepcopy(original)
        changed[1]["sites"][0]["position"][0] += 50
        self.assertIsNone(msq_scene_routes.bind(ctx, changed))

    def test_lucia_stages_the_cast_and_keeps_the_report(self):
        ctx, original = source(67773)
        snapshot = deepcopy(original)
        route = bind(ctx, original)
        self.assertEqual(original, snapshot)
        self.assertEqual(route[:1] + route[2:], original[:1] + original[2:])
        self.assertEqual([s["op"] for s in route], ["accept", "talk", "talk", "complete"])
        site, = route[1]["sites"]
        self.assertEqual(site, dict(kind="npc", actor=1016069, instance=6185623, territory=397,
                                    position=[540.368, 217.908, 769.039], scenes=[6], clips=[], fade=True))
        self.assertEqual(route[2]["sites"][0]["clips"], [12])
        self.assertEqual(route[-1]["sites"][0]["scenes"], [17])
        self.assertEqual([matches(ctx, st) for st in route], [False, True, False, False])
        self.assertFalse(batch.unbound_content(ctx, route))
        script = Counter(s["scene"] for s in ctx["raw"]["scenes"])
        for step, stage in zip(ctx["definition"]["steps"], route, strict=True):
            batch.validate_stage(step, stage, script)

    def test_reject_changed_movement_or_stage(self):
        ctx, route = source(67773)
        original = bind(ctx, route)[1]
        self.assertFalse(matches(ctx, route[1]))
        for edit in (dict(actor=1016579), dict(scenes=[7]), dict(fade=1), dict(move={})):
            self.assertFalse(matches(ctx, dict(original, sites=[dict(original["sites"][0], **edit)])))
        altered = deepcopy(route)
        altered[-1]["sites"][0]["scenes"] = [18]
        self.assertIsNone(bind(ctx, altered))
        calls = next(s["steps"] for s in ctx["raw"]["scenes"] if s["scene"] == 6)
        calls[1]["args"][1]["define"] = "LOC_MARKER1"
        self.assertIsNone(bind(ctx, route))
        self.assertFalse(matches(ctx, original))

    def test_ruby_requires_the_reviewed_binder(self):
        for q in (68018, 68020):
            with self.subTest(q=q):
                ctx, route = source(q)
                self.assertIsNone(bind(ctx, route))
                self.assertFalse(any(matches(ctx, s) for s in route))
                self.assertEqual(batch.unbound_content(ctx, route), "unbound-clip")
                ctx["raw"]["defines"]["POPRANGE0"]["value"] += 1
                self.assertIsNone(review_ruby(ctx, route))

    @unittest.skipUnless((batch.ROOT / "work/codex/cache/territories/e3f1/scene/markers.json").is_file(),
                         "local Ruby Sea marker pack unavailable")
    def test_ruby_triggers_and_reloan(self):
        ctx, route = source(68018)
        event = review_ruby(ctx, route)
        self.assertFalse(event["scenePinned"])
        self.assertFalse(event["enabledByDefault"])
        from msq_reviewed_passages import bind_range, matches_range
        stage = bind_range(ctx, route)[3]
        self.assertTrue(matches_range(ctx, stage))
        point, = stage["sites"]
        self.assertEqual((point["instance"], point["radius"], point["halfHeight"]), (6829506, 15, 13))
        for change in (dict(radius=104), dict(halfHeight=0), dict(actor=5020000), dict(scenes=[13])):
            self.assertFalse(matches_range(ctx, dict(stage, sites=[dict(point, **change)])))
        self.assertEqual((event["instance"], event["shape"], event["scale"]),
                         (6829506, "TriggerBoxShapeCylinder", [15, 13, 15]))
        self.assertNotEqual(event["instance"], ctx["definition"]["steps"][3]["areaRows"][0]["levelRow"])
        self.assertEqual((event["scene"], event["film"], event["dismount"], event["landing"][1], event["report"]),
                         (12, 1412, True, 6829508, 6829503))
        ctx["raw"]["hooks"]["GetConditionId"]["steps"][0]["condition"] = ""
        self.assertIsNone(review_ruby(ctx, route))
        ctx, route = source(68020)
        dive = review_ruby(ctx, route)
        self.assertFalse(dive["scenePinned"])
        self.assertEqual((dive["scene"], dive["film"], dive["mount"], dive["reward"], dive["howTo"]),
                         (5, 1414, 118, 340, 238))
        self.assertEqual((dive["landing"][1], dive["report"], dive["reloan"]["instance"],
                          dive["reloan"]["scenes"]), (6841288, 6830042, 6873400, [9]))
        ctx["raw"]["defines"]["MOUNT0"]["value"] = 0
        self.assertIsNone(review_ruby(ctx, route))


if __name__ == "__main__":
    unittest.main()
