"""Offline TC stage and landing evidence. No manifest writes or service calls."""
from copy import deepcopy
import json
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from msq_batch import ROOT, context, unbound_content
from msq_landing import review_pops
from msq_sites import make_offer, make_report
from msq_stage_landing import bind, matches_wait, _POINTS
from msq_steps import make_steps


def source(q):
    ctx = context(ROOT, q)
    return ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)]


class StageLandings(unittest.TestCase):
    def test_both_movie_landings_and_report_prelude(self):
        ctx, stages = source(70285)
        original = deepcopy(stages)
        route = bind(ctx, stages)
        self.assertEqual(stages, original)
        sites = [s["sites"][0] for s in route]
        self.assertEqual([(v["actor"], v["scenes"], v["clips"]) for v in sites],
                         [(1045674, [0, 1], [1]), (1045676, [6], []),
                          (1042201, [13], [13]), (1037106, [19, 20], [])])
        self.assertEqual([(x["move"]["pop"], x["move"]["territory"]) for x in sites if "move" in x],
                         [(9932111, 959), (10279281, 958)])
        self.assertEqual(sites[-1]["rewardScene"], 20)
        self.assertFalse(unbound_content(ctx, route))

    def test_resonance_then_confirmed_flight(self):
        ctx, stages = source(69936)
        original = deepcopy(stages)
        route = bind(ctx, stages)
        self.assertEqual(stages, original)
        self.assertEqual([v["op"] for v in route], ["accept", "talk", "talk", "wait", "talk", "talk", "complete"])
        obj, = route[3]["sites"]
        self.assertEqual((obj["actor"], obj["instance"], obj["eventAction"], obj["scenes"]),
                         (2012177, 8949780, 60, [13, 14]))
        self.assertTrue(matches_wait(ctx, route[3]))
        self.assertFalse(matches_wait(ctx, stages[3]))
        self.assertFalse(matches_wait(context(ROOT, 70285), route[3]))
        for edit in (dict(eventAction=12), dict(instance=8949781), dict(scenes=[14]), dict(fade=False)):
            self.assertFalse(matches_wait(ctx, dict(route[3], sites=[dict(obj, **edit)])))
        flight, = route[5]["sites"]
        self.assertEqual((flight["actor"], flight["scenes"], flight["prompt"], flight["move"]["pop"]),
                         (1040518, [27, 28, 29], "normal", 8949324))
        self.assertFalse(unbound_content(ctx, route))

    def test_fail_closed_for_changed_inputs(self):
        for q, bad in ((69936, "action"), (69936, "cancel"), (69936, "flight"), (69936, "override"),
                       (69936, "landing"), (69936, "counter"), (70285, "warp"), (70285, "order"),
                       (70285, "clip"), (70285, "prelude"), (70285, "report"), (70285, "position")):
            with self.subTest(q=q, bad=bad):
                ctx, stages = source(q)
                raw, source_rows = ctx["raw"], ctx["definition"]
                calls = {h["scene"]: h["steps"] for h in raw["scenes"]}
                if bad == "action":
                    raw["defines"]["EVENTACTION0"]["value"] = 12
                elif bad == "cancel":
                    calls[27][6]["condition"] = "ret#5 == true"
                elif bad == "flight":
                    calls[28][5]["args"][0]["define"] = "LOC_CPATH4"
                elif bad == "override":
                    ctx["dispatch"]["override"] = True
                elif bad == "landing":
                    source_rows["zone"]["popRanges"][0]["levelRow"] = 8953700
                elif bad == "counter":
                    raw["hooks"]["IsAnnounce"]["steps"].clear()
                elif bad == "warp":
                    calls[13].pop(0)
                elif bad == "order":
                    source_rows["zone"]["popRanges"].reverse()
                elif bad == "clip":
                    calls[13][2]["cutsceneIds"] = []
                elif bad == "prelude":
                    calls[19].clear()
                elif bad == "report":
                    stages[-1]["sites"][0]["actor"] = 1042201
                elif bad == "position":
                    ctx["story"]["content"]["popRanges"][1]["levelRow"]["position"][0] += 2
                original = deepcopy(stages)
                self.assertIsNone(bind(ctx, stages))
                self.assertEqual(stages, original)

    def test_native_transforms_and_optional_return_paths(self):
        cache = ROOT / "work/codex/cache/territories"
        if not all((cache / bg / "scene/markers.json").is_file() for bg in ("u5f1", "m5f2")):
            self.skipTest("local marker cache unavailable")
        for q, keys in _POINTS.items():
            ctx = context(ROOT, q)
            markers = review_pops(ctx)
            for zone, row, point, yaw in keys:
                layer = "QST_" + ctx["story"]["nativeId"].split("_")[0]
                self.assertEqual(markers[row]["pin"], (zone, row, layer, point, yaw))
        table = json.loads((cache / "u5f1/scene/markers.json").read_bytes())
        for key, expected in ((8953666, 8953700), (8953683, 8953700), (8953772, 8953785)):
            path, = (v for v in table["markers"]["clientPaths"] if v["InstanceId"] == key)
            self.assertEqual(path["layer"], "QST_AktKmc102")
            self.assertEqual(path["matrix"][:12], [1,0,0,0,0,1,0,0,0,0,1,0])
            tail = path["nativeData"]["ParentData"]["ControlPointsArray"][-1]["Translation"]
            endpoint = [x + tail[axis] for axis, x in zip("XYZ", path["position"])]
            self.assertEqual([row for _, row, pos, _ in _POINTS[69936] if math.dist(pos, endpoint) < .4], [expected])


if __name__ == "__main__":
    unittest.main()
