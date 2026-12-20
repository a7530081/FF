"""Original data and isolated negative cases for the two single-contact routes."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from msq_batch import ROOT, context
from msq_single_contact import resolve


def sample(qid):
    ctx = context(ROOT, qid)
    return ctx, ctx["definition"]["steps"][-2]


def handler(ctx, number):
    return next(h for h in ctx["raw"]["scenes"] if h["scene"] == number)["steps"]


class SingleContact(unittest.TestCase):
    def test_exact_placement_and_clip(self):
        for q, seq, actor, instance, territory, scene, clips in (
            (68471, 1, 1020053, 6782475, 614, 2, []),
            (69178, 2, 1030293, 7935270, 814, 6, [6]),
        ):
            ctx, st = sample(q)
            original = repr(handler(ctx, scene))
            result = resolve(ctx, st, 255, "special-objective")
            self.assertEqual((result["seq"], result["op"], result["block"]), (seq, "talk", ""))
            site, = result["sites"]
            self.assertEqual((site["actor"], site["instance"], site["territory"], site["scenes"], site["clips"]),
                             (actor, instance, territory, [scene], clips))
            self.assertNotEqual(site["position"], st["areaRows"][0]["position"])
            self.assertEqual(repr(handler(ctx, scene)), original)
            self.assertIsNone(resolve(ctx, st, 255, "objective-quantity"))
            self.assertIsNone(resolve(ctx, st, 2, "special-objective"))

    def test_only_presentation_can_depend_on_the_answer(self):
        for bad in ("other-camera", "cancel", "reply", "wrong-speaker", "different-result"):
            with self.subTest(bad=bad):
                ctx, st = sample(68471)
                calls = handler(ctx, 2)
                cameras = [v for v in calls if "ret#90" in (v.get("condition") or "")
                           and "GetRace()" in v["condition"]]
                if bad == "other-camera":
                    cameras[0]["condition"] = cameras[1]["condition"]
                elif bad == "cancel":
                    cameras[1].update(method="CancelEventScene", kind="scene_end")
                elif bad == "reply":
                    calls[-1]["args"] = [1]
                elif bad == "wrong-speaker":
                    next(v for v in calls if v["kind"] == "talk" and v["actor"] == "target")["speaker"] = "?"
                else:
                    next(v for v in calls if v["kind"] == "menu")["id"] += 1
                self.assertIsNone(resolve(ctx, st, 255, "special-objective"))

    def test_movie_requires_complete_span_and_clip(self):
        for bad in ("nonempty", "gap", "actor", "clip", "extra"):
            with self.subTest(bad=bad):
                ctx, st = sample(69178)
                d = ctx["dispatch"]
                if bad == "nonempty":
                    handler(ctx, 5).insert(0, {"method": "Talk", "kind": "talk"})
                elif bad == "gap":
                    d["unusedScenes"] = []
                elif bad == "actor":
                    next(v for v in d["interactions"] if v["headScene"] == 7)["actor"]["id"] += 1
                elif bad == "clip":
                    next(v for v in handler(ctx, 6) if v["method"] == "PlayCutScene")["cutsceneIds"] = [1]
                else:
                    d["noScene"].append({"sequence": 2})
                self.assertIsNone(resolve(ctx, st, 255, "special-objective"))

    def test_no_credit_without_listener_counter_and_layout(self):
        for quest in (68471, 69178):
            for bad in ("IsAcceptEvent", "IsAnnounce", "duplicate", "amount", "counter", "mixed", "instance"):
                with self.subTest(quest=quest, bad=bad):
                    ctx, st = sample(quest)
                    if bad.startswith("Is"):
                        ctx["raw"]["hooks"][bad]["steps"] = []
                    elif bad == "duplicate":
                        st["targetEnpc"] *= 2
                    elif bad == "amount":
                        st["todos"][0]["qty"] = 2
                    elif bad == "counter":
                        st["counters"][0]["max"] = 3
                    elif bad == "mixed":
                        st["eventActionId"] = 41
                    else:
                        st["targetEnpc"][0]["npcTable"]["instanceId"] = st["areaRows"][0]["levelRow"]
                    self.assertIsNone(resolve(ctx, st, 255, "special-objective"))


if __name__ == "__main__":
    unittest.main()
