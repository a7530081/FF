"""Focused offline tests for the four reviewed film routes."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_landing
import msq_report_films as films


CASES = {
    67172: ([[0, 1, 2], [4]], [2], [(0, 418, 5861454)]),
    69302: ([[0, 1], [5], [10], [15, 16, 17], [22]], [17, 22], [(3, 817, 8260018)]),
    70064: ([[0, 1], [3, 4], [5], [8], [11]], [4, 5, 8], [(1, 962, 9284314)]),
    69213: ([[0, 1], [4], [7]], [7], []),
}


def sample(q):
    sites, steps, _ = batch.providers()
    ctx = batch.context(batch.ROOT, q)
    ctx.pop("items")
    return ctx, [sites.make_offer(ctx), *steps.make_steps(ctx), sites.make_report(ctx)]


class FilmTests(unittest.TestCase):
    def test_routes_preserve_all_actors_and_require_every_movie(self):
        for q, (order, clips, destinations) in CASES.items():
            with self.subTest(quest=q):
                ctx, stages = sample(q)
                before = deepcopy((ctx, stages))
                route = films.bind(ctx, stages)
                self.assertEqual(before, (ctx, stages))
                self.assertIsNotNone(route)
                self.assertFalse(any(stage["block"] for stage in route))
                self.assertFalse(batch.unbound_content(ctx, route))
                self.assertIsNone(films.bind(ctx, route))
                sites = [v["sites"][0] for v in route]
                self.assertEqual([s["scenes"] for s in sites], order)
                self.assertEqual([n for s in sites for n in s["clips"]], clips)
                self.assertEqual([(i, s["move"]["territory"], s["move"]["pop"])
                                  for i, s in enumerate(sites) if "move" in s], destinations)
                for i, old in enumerate(stages):
                    if old["sites"]:
                        self.assertEqual(old["op"], route[i]["op"])
                        for key in ("kind", "actor", "instance", "territory", "position", "eventItem"):
                            self.assertEqual(old["sites"][0].get(key), sites[i].get(key))
                if q == 69213:
                    self.assertEqual((sites[-1]["actor"], sites[-1]["instance"]), (1031739, 8132235))
                    self.assertEqual(route[-1]["op"], "complete")
                else:
                    self.assertEqual(batch.unbound_content(ctx, stages), "unbound-clip")
                    marker, = msq_landing.review_pops(ctx).values()
                    self.assertEqual(sites[destinations[0][0]]["move"]["position"], marker["level"]["position"])
                if q == 69302:
                    self.assertEqual(route[3]["op"], "deliver")
                    self.assertEqual(sites[3]["eventItem"], 2002970)
                    self.assertEqual(route[-1], stages[-1])
                if q == 67172:
                    self.assertTrue(sites[0]["fade"])
                    self.assertEqual([op["cutsceneIds"] for op in ctx["raw"]["scenes"][2]["steps"]
                                      if op["method"] == "PlayCutScene"], [[846], [847], [849], [850]])

    def test_drift_and_unreviewed_routes_stay_closed(self):
        for q, (_, clips, moves) in CASES.items():
            original = sample(q)
            for change in ("actor", "clip", "listener", "reward", "stage", "duplicate", "step"):
                with self.subTest(quest=q, change=change):
                    ctx, stages = deepcopy(original)
                    if change == "actor":
                        ctx["story"]["target"]["id"] += 1
                    elif change == "clip":
                        ops = ctx["raw"]["scenes"][clips[0]]["steps"]
                        next(op for op in ops if op["method"] == "PlayCutScene")["cutsceneIds"] = [1]
                    elif change == "listener":
                        ctx["dispatch"]["interactions"][-1]["actor"]["id"] += 1
                    elif change == "reward":
                        ctx["definition"]["steps"][-1]["type"] = "talk"
                    elif change == "stage":
                        stages[0]["sites"][0]["scenes"].pop()
                    elif change == "duplicate":
                        stages.append(stages[-1])
                    else:
                        stages[-1]["block"] = "site-report-handover"
                    self.assertIsNone(films.bind(ctx, stages))
            if moves:
                ctx, stages = original
                markers = msq_landing.review_pops(ctx)
                record, = markers.values()
                record["pin"] = (*record["pin"][:-1], 0.0)
                with patch.object(msq_landing, "review_pops", return_value=markers):
                    self.assertIsNone(films.bind(ctx, stages))
        for q in (68020, 67177):
            self.assertIsNone(films.bind(*sample(q)))

    def test_trade_and_area_cannot_be_replaced_by_plain_dialogue(self):
        ctx, stages = sample(69302)
        stages[3]["sites"][0].pop("eventItem")
        self.assertIsNone(films.bind(ctx, stages))
        ctx, stages = sample(69213)
        ctx["story"]["target"]["finalTodoLevels"][0]["radius"] = 1.0
        self.assertIsNone(films.bind(ctx, stages))


if __name__ == "__main__":
    unittest.main()
