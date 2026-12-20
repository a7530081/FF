"""Focused checks for single interactions inside search areas. Never launch the client."""
from collections import Counter
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from msq_area_evidence import resolve
from msq_batch import ROOT, context, movie_scenes, validate_stage


def source(quest, seq=1):
    ctx = context(ROOT, quest)
    rows = ctx["definition"]["steps"]
    index = next(i for i, row in enumerate(rows) if row["seq"] == seq)
    return ctx, rows[index], rows[index+1]["seq"]


class SearchAreaEvidence(unittest.TestCase):
    def test_hw_search_requires_the_named_npc(self):
        import msq_batch as batch
        from msq_area_evidence import bind_search
        for quest, seq, row in ((67165, 3, 5859565), (67532, 1, 5871986)):
            ctx, step, _ = source(quest, seq)
            providers = batch.providers()
            stages = batch.compile_row(ctx, providers)["steps"]
            self.assertFalse(any(s["block"] for s in stages))
            self.assertEqual(stages[-2]["op"], "talk")
            contact, = stages[-2]["sites"]
            self.assertEqual(contact["instance"], row)
            self.assertNotEqual(row, step["areaRows"][0]["levelId"])
            if quest == 67165:
                self.assertEqual(contact["move"]["pop"], 5907906)
                report, = stages[-1]["sites"]
                self.assertEqual((report["scenes"], report["rewardScene"], report["clips"]), ([13, 14, 15], 15, [14]))
            else:
                self.assertNotIn("move", contact)
                self.assertEqual(contact["scenes"], [2])
            initial = [*stages[:-2], batch.blocked(seq, "enter-area"), providers[0].make_report(ctx)]
            self.assertEqual(bind_search(ctx, initial), stages)
            with self.assertRaises(ValueError):
                validate_stage(step, stages[-2], Counter())
            from copy import deepcopy
            invalid = deepcopy(ctx)
            invalid["definition"]["steps"][-2]["targetEnpc"][0]["levelRow"] = step["areaRows"][0]["levelId"]
            self.assertIsNone(bind_search(invalid, initial))

    def test_layout_and_scene(self):
        # Quest, sequence, actor, actual layout instance, territory, handler.
        for quest, seq, actor, instance, zone, scene in (
            (67163, 1, 2005459, 5858852, 400, 5),
            (68014, 1, 2007848, 6829357, 613, 7),
            (68021, 1, 1019197, 6852591, 613, 3),
            (68823, 2, 1029834, 7929700, 820, 6),
            (70908, 3, 1054612, 11860973, 1191, 11),
            (67120, 1, 1011236, 5787491, 397, 2),
            (68032, 1, 2007839, 6790758, 614, 5),
            (68034, 1, 2007842, 6791391, 614, 4),
            (68041, 2, 1020549, 6860161, 622, 8),
            (68056, 5, 1020230, 6844001, 614, 21),
            (68859, 1, 2009861, 7926539, 813, 5),
            (69168, 1, 1030190, 7945825, 820, 8),
            (69168, 3, 1030191, 7945826, 820, 23),
            (69168, 5, 1030193, 7945833, 820, 41),
            (69215, 1, 1027306, 7790767, 814, 3),
            (69900, 6, 2011843, 8911555, 956, 41),
            (69908, 1, 1038620, 8952228, 957, 2),
            (69920, 2, 2012076, 8949723, 958, 8),
            (69922, 6, 1038865, 8950257, 958, 35),
            (69935, 5, 2012176, 8949779, 959, 25),
            (69949, 5, 2012200, 8952258, 957, 51),
            (69949, 7, 2012202, 8952270, 957, 65),
            (69953, 3, 1040358, 8953421, 963, 17),
            (69962, 1, 1040073, 8961366, 961, 5),
        ):
            with self.subTest(quest=quest, seq=seq):
                ctx, step, following = source(quest, seq)
                stage = resolve(ctx, step, following, "special-objective")
                self.assertIsNotNone(stage)
                validate_stage(step, stage, Counter(v["scene"] for v in ctx["raw"]["scenes"]))
                site, = stage["sites"]
                self.assertEqual((site["actor"], site["instance"], site["territory"], site["scenes"]),
                                 (actor, instance, zone, [scene]))
                self.assertEqual(site["clips"], [scene] if scene in movie_scenes(ctx) else [])
                self.assertNotEqual(site["position"], step["areaRows"][0]["position"])

    def test_known_non_linear_or_unbound_steps(self):
        for quest, seq in ((65957, 3), (67154, 2), (67995, 1), (68026, 1), (68031, 5),
                           (68038, 1), (68079, 1), (68471, 1), (68821, 2), (69178, 2), (69902, 2)):
            with self.subTest(quest=quest, seq=seq):
                self.assertIsNone(resolve(*source(quest, seq), "special-objective"))

    def test_progress_requires_exact_hook_and_counter(self):
        for bad in ("guard", "counter", "duplicate", "quantity", "action", "fade", "choice",
                    "clip", "area", "condition", "listener", "anchor", "next", "role"):
            with self.subTest(bad=bad):
                ctx, step, following = source(68014)
                events = [v for v in ctx["dispatch"]["interactions"] if v["sequence"] == 1]
                if bad == "guard":
                    ctx["raw"]["hooks"]["IsAcceptEvent"]["steps"].clear()
                elif bad == "counter":
                    step["counters"][0]["max"] = 2
                elif bad == "duplicate":
                    step["targetEobj"] *= 2
                elif bad == "quantity":
                    step["todos"][0]["qty"] = 2
                elif bad == "action":
                    step["eventActionId"] = 1
                elif bad == "fade":
                    events[0]["needsFadeOrZoneMove"] = True
                elif bad == "choice":
                    events[0]["scenes"][0]["returns"][0]["args"] = "[1]"
                elif bad == "clip":
                    handler = next(v for v in ctx["raw"]["scenes"] if v["scene"] == 7)
                    next(v for v in handler["steps"] if v["method"] == "PlayCutScene")["cutsceneIds"] = []
                elif bad == "area":
                    step["areaRows"][0]["position"][0] += 10
                elif bad == "condition":
                    events[0]["actor"]["condition"] = [1, 1]
                elif bad == "listener":
                    events[0]["actor"]["listenerRow"] += 1
                elif bad == "anchor":
                    events[1]["confidence"] = "order-dp"
                elif bad == "next":
                    following = 255
                else:
                    ctx["story"]["objectives"]["sequences"][1]["listeners"][1]["role"] = "area-target"
                self.assertIsNone(resolve(ctx, step, following, "special-objective"))

    def test_distinct_evidence_by_schema(self):
        for quest, seq, bad in ((67163, 1, "layout"), (67163, 1, "old-counter"),
                                (68021, 1, "standing"), (68823, 2, "level"), (70908, 3, "missing")):
            with self.subTest(quest=quest, bad=bad):
                ctx, step, following = source(quest, seq)
                self.assertIsNone(resolve(ctx, step, following, "scene-gap"))
                if bad == "layout":
                    step["targetEobj"][0]["rows"][0]["instanceId"] = step["areaRows"][0]["levelId"]
                elif bad == "old-counter":
                    step["todos"][0]["counter"] = "UI8BH"
                elif bad == "standing":
                    step["targetEnpc"][0]["npcTable"]["instanceId"] += 1
                elif bad == "level":
                    step["targetEnpc"][0]["position"][0] += 2
                else:
                    step["targetEnpc"][0]["levelRowCandidates"] = [11860975]
                self.assertIsNone(resolve(ctx, step, following, "special-objective"))


if __name__ == "__main__":
    unittest.main()
