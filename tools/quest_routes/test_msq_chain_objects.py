"""Source checks for two complete repeated-object routes. No client or server."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from msq_batch import ROOT, context, unbound_content
from msq_chain_objects import bind
from msq_landing import review_pops
from msq_sites import _zone_file, make_offer, make_report
from msq_steps import make_steps


def source(q):
    ctx = context(ROOT, q)
    return ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)]


class ObjectChains(unittest.TestCase):
    def test_waits_do_not_merge_at_the_same_instance(self):
        ctx, stages = source(69993)
        original = deepcopy(stages)
        route = bind(ctx, stages)
        self.assertEqual(stages, original)
        self.assertEqual([v["op"] for v in route], ["accept", "talk", "wait", "wait", "complete"])
        self.assertEqual([(s["actor"], s["instance"], s["territory"], s["eventAction"], s["scenes"], s["fade"])
                          for v in route[2:4] for s in v["sites"]],
                         [(2012358, 8960254, 960, 12, [16, 17], False),
                          (2012358, 8960254, 960, 12, [27, 28, 29], True)])
        self.assertFalse(unbound_content(ctx, route))
        self.assertIsNone(bind(ctx, route))

    def test_crystals_use_named_targets_and_keep_the_movie(self):
        ctx, stages = source(69312)
        original = deepcopy(stages)
        route = bind(ctx, stages)
        self.assertEqual(stages, original)
        self.assertEqual([s["op"] for s in route], ["accept"] + ["interact"]*6 + ["complete"])
        self.assertEqual([(s["actor"], s["instance"], s["scenes"]) for v in route[2:6] for s in v["sites"]],
                         [(2011091, 8371044, [5]), (2011093, 8371050, [7]),
                          (2011095, 8371054, [9]), (2011097, 8371055, [11])])
        self.assertEqual(route[6]["sites"][0]["clips"], [13])
        self.assertFalse(unbound_content(ctx, route))
        self.assertEqual([(s["seq"], v["move"]["pop"]) for s in route for v in s["sites"] if "move" in v],
                         [(1, 8401632), (6, 8401629)])

    def test_original_quest_layer_transforms(self):
        ctx, stages = source(69312)
        route = bind(ctx, stages)
        cache = ROOT / "work/codex/cache/territories"
        if not all((cache / bg / "scene/markers.json").is_file() for bg in ("n4f6", "n4f2")):
            self.skipTest("local conversion cache unavailable")
        points = review_pops(ctx)
        for seq, pop, layer in ((1, 8401632, "QST_LucKmi106_001"), (6, 8401629, "QST_LucKmi106_002")):
            move = route[seq]["sites"][0]["move"]
            self.assertEqual(points[pop]["pin"],
                             (move["territory"], move["pop"], layer, tuple(move["position"]), move["yaw"]))

    def test_no_partial_route_if_a_requirement_changes(self):
        for q, bad in ((69993, "timer"), (69993, "repeat"), (69993, "guard"), (69993, "extra"),
                       (69993, "action"), (69993, "choice"), (69312, "bindings"), (69312, "decoy"),
                       (69312, "radius"), (69312, "clip"), (69312, "pop"), (69312, "swap")):
            with self.subTest(quest=q, change=bad):
                ctx, stages = source(q)
                raw, definition = ctx["raw"], ctx["definition"]
                handlers = {v["scene"]: v["steps"] for v in raw["scenes"]}
                if bad == "timer":
                    raw["defines"]["EVENTACTION0"]["value"] = 13
                elif bad == "repeat":
                    handlers[28].clear()
                elif bad == "guard":
                    raw["hooks"]["IsAnnounce"]["steps"].clear()
                elif bad == "extra":
                    stages[1]["block"] = "scene-gap"
                elif bad == "action":
                    definition["steps"][2]["eventActionId"] = 11
                elif bad == "choice":
                    handlers[29][-1]["args"] = [1]
                elif bad == "bindings":
                    raw["defines"]["LOC_BIND_EOBJ_SOULCRYSTAL_05"]["value"] = 8401585
                elif bad == "decoy":
                    definition["steps"][3]["targetEobj"][0]["eobjId"] = 2011227
                elif bad == "radius":
                    definition["steps"][5]["areaRows"][0]["radius"] = 0
                elif bad == "clip":
                    handlers[13][1]["cutsceneIds"] = []
                elif bad == "pop":
                    definition["zone"]["popRanges"][1]["position"][0] += 1
                elif bad == "swap":
                    definition["zone"]["popRanges"].reverse()
                original = deepcopy(stages)
                self.assertIsNone(bind(ctx, stages))
                self.assertEqual(stages, original)

    def test_reject_shifted_companion_or_wait_object(self):
        for q, zone, instance in ((69312, 818, 8401585), (69993, 960, 8960254)):
            ctx, stages = source(q)
            table = json.loads(_zone_file(ctx, zone)[0].read_bytes())
            next(v for v in table["eobjs"] if v["instanceId"] == instance)["position"][1] += 3
            with patch("msq_chain_objects._zone_file") as fetch:
                fetch.return_value[0].read_bytes.return_value = json.dumps(table).encode()
                self.assertIsNone(bind(ctx, stages))

    def test_say_progress_sync_and_timed_report_remain_closed(self):
        for q in (68846, 69971, 68607):
            with self.subTest(quest=q):
                self.assertIsNone(bind(*source(q)))


if __name__ == "__main__":
    unittest.main()
