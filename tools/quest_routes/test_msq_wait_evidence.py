"""Source-level tests for reviewed, timed MSQ waits. No runtime manifests are written."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from msq_batch import ROOT, compile_row, context, providers
from msq_wait_evidence import resolve

PROMPTS = {
    69944: (987, 2012188, 8951430, [23, 24, 25]),
    69955: (819, 2012123, 8960031, [8, 9]),
    69986: (962, 2012347, 8958982, [28, 30, 31]),
}


def source(q):
    ctx = context(ROOT, q)
    steps = ctx["definition"]["steps"]
    i, = (i for i, step in enumerate(steps) if step["type"] == "wait-at-location")
    return ctx, steps[i], steps[i + 1]["seq"]


class TimedWaitEvidence(unittest.TestCase):
    def test_exact_eobj_and_scene(self):
        cases = [
            (67694, 2, 478, 2006605, 6083008, 13, 9, [9]),
            (67888, 1, 155, 2007472, 6487080, 11, 3, []),
            (68507, 1, 621, 2009047, 7074716, 12, 4, [4]),
            (68867, 2, 817, 2009878, 7927467, 12, 9, [9]),
            (68878, 2, 817, 2009894, 7928439, 12, 16, []),
            (69904, 2, 962, 2011947, 8949692, 12, 6, [6]),
            (69953, 5, 963, 2012209, 8953434, 12, 21, [21]),
            (70210, 1, 958, 2013224, 9553476, 12, 6, []),
            (70482, 1, 1185, 2013767, 10392620, 12, 4, [4]),
        ]
        for q, seq, territory, actor, instance, action, scene, clips in cases:
            with self.subTest(quest=q):
                ctx, step, nxt = source(q)
                result = resolve(ctx, step, nxt, "wait-at-location")
                self.assertEqual((result["op"], result["block"], result["seq"]), ("wait", "", seq))
                site, = result["sites"]
                self.assertEqual((site["kind"], site["actor"], site["instance"], site["territory"],
                                  site["eventAction"], site["scenes"], site["clips"]),
                                 ("eobj", actor, instance, territory, action, [scene], clips))
                self.assertIsNone(resolve(ctx, step, nxt, "qualification"))
                self.assertIsNone(resolve(ctx, step, 99, "wait-at-location"))

    def test_timed_prompt_requires_all_scenes(self):
        for q, (zone, actor, instance, order) in PROMPTS.items():
            with self.subTest(quest=q):
                ctx, step, following = source(q)
                stage = resolve(ctx, step, following, "wait-at-location")
                self.assertEqual((stage["seq"], stage["op"], stage["block"]), (step["seq"], "wait", ""))
                site, = stage["sites"]
                self.assertEqual((site["actor"], site["instance"], site["territory"], site["scenes"],
                                  site["eventAction"], site["prompt"], site["fade"], site["clips"]),
                                 (actor, instance, zone, order, 12, "normal", True, [25] if q == 69944 else []))
                if q == 69944:
                    self.assertEqual(site["move"], dict(territory=962, pop=8951429,
                                     position=[0.429, 2.511, -78.139], yaw=0.0))
                else:
                    self.assertNotIn("move", site)
                row = compile_row(ctx, providers())
                self.assertFalse(any(s["block"] for s in row["steps"]))
                self.assertEqual(row["steps"][-2], stage)
                self.assertEqual(row["steps"][-1]["op"], "complete")

    def test_prompt_cannot_skip_timer_or_cancel(self):
        for q, (_, _, _, order) in PROMPTS.items():
            ctx, step, following = source(q)
            raw, dispatch = ctx["raw"], ctx["dispatch"]
            calls = raw["scenes"][order[0]]["steps"]
            cancel = next(v for v in calls if v["method"] == "CancelEventScene")
            entry = next(v for v in dispatch["interactions"] if v["sequence"] == step["seq"])
            for obj, key, bad in (
                (cancel, "condition", "ret#0 == true"), (cancel, "method", "Wait"),
                (calls[-1], "args", [1]), (raw["scenes"][order[-1]]["steps"][-1], "args", [1]),
                (entry, "completesStep", True), (entry["actor"], "condition", [1, 0]),
                (raw["hooks"]["IsAcceptEvent"], "steps", []), (dispatch, "unusedScenes", []),
                (step["interactions"][0], "scenes", [order[0], order[-1]]),
                (raw["defines"]["EVENTACTION0"], "value", 11),
                (step["targetEobj"][0]["levelRows"][0], "levelRow", 1),
            ):
                with self.subTest(quest=q, field=key), patch.dict(obj, {key: bad}):
                    self.assertIsNone(resolve(ctx, step, following, "wait-at-location"))

    def test_wait_movement_and_clip_are_not_interchangeable(self):
        ctx, step, following = source(69944)
        ctx["story"]["content"]["popRanges"][0]["id"] += 1
        self.assertIsNone(resolve(ctx, step, following, "wait-at-location"))
        ctx, step, following = source(69944)
        ctx["definition"]["cutscenes"][0]["cutsceneId"] += 1
        self.assertIsNone(resolve(ctx, step, following, "wait-at-location"))
        ctx, step, following = source(69986)
        ctx["raw"]["defines"]["LOC_MARKER_00"]["value"] += 1
        self.assertIsNone(resolve(ctx, step, following, "wait-at-location"))
        ctx, step, following = source(69986)
        ctx["raw"]["scenes"][29]["steps"] = ctx["raw"]["scenes"][28]["steps"]
        self.assertIsNone(resolve(ctx, step, following, "wait-at-location"))

    def test_unresolved_multiple_landings(self):
        self.assertIsNone(resolve(*source(67887), "wait-at-location"))

    def test_transfer_does_not_consume_the_arrival_or_its_movie(self):
        ctx, step, nxt = source(69904)
        row = compile_row(ctx, providers())
        stage, = (s for s in row["steps"] if s["seq"] == 2)
        site, = stage["sites"]
        self.assertEqual((stage["op"], site["scenes"], site["clips"]), ("wait", [6], [6]))
        self.assertEqual(site["move"], dict(territory=957, pop=8949590,
                                           position=[193.792, 9.974, 591.596], yaw=2.33759386))
        self.assertEqual(nxt, 3)
        self.assertNotIn(11, site["scenes"])
        ctx["definition"]["steps"][3]["areaRows"][0]["territoryId"] = 962
        self.assertIsNone(resolve(ctx, step, nxt, "wait-at-location"))

    def test_reviewed_movies_require_both_sources(self):
        for q in (67694, 69904, 69953, 70212, 70436):
            with self.subTest(quest=q):
                ctx, step, nxt = source(q)
                ctx["definition"]["cutscenes"].clear()
                self.assertIsNone(resolve(ctx, step, nxt, "wait-at-location"))

    def test_timed_movie_precedes_verified_transfer(self):
        ctx, step, nxt = source(70212)
        site, = resolve(ctx, step, nxt, "wait-at-location")["sites"]
        self.assertEqual((site["actor"], site["instance"], site["territory"], site["eventAction"],
                          site["scenes"], site["clips"], site["fade"]),
                         (2013239, 9553522, 963, 12, [6], [6], False))
        self.assertEqual(site["move"], dict(territory=957, pop=9553543,
                                           position=[-211.512, 15.155, 462.284], yaw=-2.49265758))
        for name in ("hook", "listener", "target", "anchor", "gap", "movie", "warp", "pop", "second", "reply"):
            with self.subTest(change=name):
                ctx, step, nxt = source(70212)
                raw = ctx["raw"]
                scenes = {h["scene"]: h["steps"] for h in raw["scenes"]}
                if name == "hook":
                    raw["hooks"]["IsAcceptEvent"]["steps"][-2]["condition"] = "p3 == EOBJECT0"
                elif name == "listener":
                    ctx["dispatch"]["e28"]["crossCheck"]["listenerOrder"].append(
                        dict(sequence=1, actorDefine="EOBJECT0"))
                elif name == "target":
                    next(v for v in ctx["dispatch"]["interactions"] if v["headScene"] == 6)["actor"]["condition"] = [0, 1]
                elif name == "anchor":
                    next(v for v in ctx["dispatch"]["interactions"] if v["headScene"] == 7)["confidence"] = "order-dp"
                elif name == "gap":
                    scenes[5][0]["args"] = [0]
                elif name == "movie":
                    scenes[6][3], scenes[6][4] = scenes[6][4], scenes[6][3]
                elif name == "warp":
                    scenes[6].pop(1)
                elif name == "pop":
                    raw["defines"]["POPRANGE0"]["value"] += 1
                elif name == "second":
                    scenes[7].insert(0, dict(kind="bgm", method="ContinueEventBGMUntilWarp", args=[]))
                elif name == "reply":
                    scenes[6][-1]["args"] = [1]
                self.assertIsNone(resolve(ctx, step, nxt, "wait-at-location"))

    def test_dialogue_and_movie_keep_the_same_client_choice(self):
        ctx, step, nxt = source(70436)
        site, = resolve(ctx, step, nxt, "wait-at-location")["sites"]
        self.assertEqual((site["actor"], site["instance"], site["territory"], site["eventAction"],
                          site["scenes"], site["clips"], site["fade"]),
                         (2013649, 10310227, 1189, 12, [10, 11], [11], True))
        for name in ("condition", "clip", "extra", "gap", "reply", "skip", "pin", "listener"):
            with self.subTest(change=name):
                ctx, step, nxt = source(70436)
                scenes = {h["scene"]: h["steps"] for h in ctx["raw"]["scenes"]}
                if name == "condition":
                    next(v for v in scenes[10] if v["kind"] == "talk" and v.get("condition"))["condition"] = "true"
                elif name == "clip":
                    next(v for v in scenes[11] if v["kind"] == "cutscene")["args"][2]["select"]["then"] = 0
                elif name == "extra":
                    scenes[10].insert(1, dict(kind="gimmick", method="Gimmick", args=[]))
                elif name == "gap":
                    scenes[9][0]["args"] = [1]
                elif name == "reply":
                    scenes[10][-1]["args"] = [1]
                elif name == "skip":
                    ctx["dispatch"]["unusedScenes"].pop()
                elif name == "pin":
                    step["interactions"][0]["pinned"] = True
                elif name == "listener":
                    next(v for v in ctx["dispatch"]["interactions"] if v["headScene"] == 12)["actor"]["listenerRow"] += 1
                self.assertIsNone(resolve(ctx, step, nxt, "wait-at-location"))

    def test_marker_is_never_the_interaction(self):
        ctx, step, nxt = source(67694)
        site, = resolve(ctx, step, nxt, "wait-at-location")["sites"]
        hint, = step["areaRows"]
        self.assertNotEqual(site["position"], hint["position"])
        self.assertNotEqual(site["instance"], hint["levelRow"])
        for name in ("action", "extra-action", "instance", "point", "area", "role",
                     "listener", "scene", "speaker", "clip", "warp", "counter", "reply"):
            with self.subTest(change=name):
                ctx, step, nxt = source(67694)
                raw, story = ctx["raw"], ctx["story"]
                target, = step["targetEobj"]
                scenes = {h["scene"]: h["steps"] for h in raw["scenes"]}
                if name == "action":
                    step["eventActions"]["EVENT_ACTION_WAITING3_LONG"] = 12
                elif name == "extra-action":
                    raw["defines"]["EVENTACTION0"] = dict(define="EVENTACTION0", value=13)
                elif name == "instance":
                    target["tableRows"][0]["instanceId"] = target["levelRow"]
                elif name == "point":
                    target["tableRows"][0]["position"] = target["levelPosition"]
                elif name == "area":
                    step["areaRows"][0]["levelRow"] += 1
                elif name == "role":
                    target["role"] = "target"
                elif name == "listener":
                    next(v for v in story["objectives"]["sequences"] if v["seq"] == 2)["listeners"][0]["id"] += 1
                elif name == "scene":
                    step["scenes"][0]["scene"] = 8
                elif name == "speaker":
                    next(v for v in scenes[10] if v["kind"] == "talk")["speaker"] = "other"
                elif name == "clip":
                    scenes[9][1]["cutsceneIds"] = [1048]
                elif name == "warp":
                    ctx["definition"]["sceneDispatch"]["warpScenes"] = [9]
                elif name == "counter":
                    next(v for v in raw["hooks"]["IsAcceptEvent"]["steps"]
                         if "p3 == EOBJECT0" in v.get("condition", ""))["args"] = [True]
                elif name == "reply":
                    scenes[9][-1]["args"] = [1]
                self.assertIsNone(resolve(ctx, step, nxt, "wait-at-location"))

    def test_changed_evidence_stays_closed(self):
        for name in ("action", "parameter", "macro", "placement", "source", "counter",
                     "listener", "scene", "reply", "mixed", "extra-action", "movement"):
            with self.subTest(change=name):
                ctx, step, nxt = source(68507)
                story, raw = ctx["story"], ctx["raw"]
                event = step["interactions"][0]
                if name == "action":
                    raw["defines"]["EVENTACTION0"]["value"] = 13
                elif name == "parameter":
                    next(v for v in story["questParams"] if v["instruction"] == "EVENTACTION0")["value"] = 11
                elif name == "macro":
                    step["todos"][0]["textMacros"][0]["id"] += 1
                elif name == "placement":
                    step["targetEobj"][0]["levelRows"][0]["position"][1] += 2
                elif name == "source":
                    event["actorDefine"] = "ACTOR0"
                elif name == "counter":
                    step["counters"][0]["max"] = 2
                elif name == "listener":
                    row = next(v for v in story["objectives"]["sequences"] if v["seq"] == 1)
                    row["listeners"][0]["role"] = "present"
                elif name == "scene":
                    event["scenes"] = [5]
                elif name == "reply":
                    next(h for h in raw["scenes"] if h["scene"] == 4)["steps"][-1]["args"] = [1]
                elif name == "mixed":
                    step["alsoTypes"] = ["quest-battle"]
                elif name == "extra-action":
                    raw["defines"]["EVENTACTION1"] = dict(define="EVENTACTION1", value=12)
                elif name == "movement":
                    event["needsFadeOrZoneMove"] = True
                self.assertIsNone(resolve(ctx, step, nxt, "wait-at-location"))


if __name__ == "__main__":
    unittest.main()
