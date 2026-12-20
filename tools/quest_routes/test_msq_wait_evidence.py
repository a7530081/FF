"""Source-level tests for reviewed, timed MSQ waits. No runtime manifests are written."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from msq_batch import ROOT, context
from msq_wait_evidence import resolve


def source(q):
    ctx = context(ROOT, q)
    steps = ctx["definition"]["steps"]
    i, = (i for i, step in enumerate(steps) if step["type"] == "wait-at-location")
    return ctx, steps[i], steps[i + 1]["seq"]


class TimedWaitEvidence(unittest.TestCase):
    def test_exact_eobj_and_scene(self):
        cases = [
            (67888, 1, 155, 2007472, 6487080, 11, 3, []),
            (68507, 1, 621, 2009047, 7074716, 12, 4, [4]),
            (68867, 2, 817, 2009878, 7927467, 12, 9, [9]),
            (68878, 2, 817, 2009894, 7928439, 12, 16, []),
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

    def test_unverified_area_branch_movement_or_clip(self):
        for q in (67694, 67887, 69944, 69955, 69986, 70436):
            with self.subTest(quest=q):
                self.assertIsNone(resolve(*source(q), "wait-at-location"))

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
