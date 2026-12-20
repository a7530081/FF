"""Offline checks for repeated, independently gated hunt stages."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_repeated_hunts as hunts
from msq_sites import make_offer, make_report
from msq_steps import make_steps


class RepeatedHunts(unittest.TestCase):
    def bind(self, q, changed):
        ctx = batch.context(batch.ROOT, q)
        route = [make_offer(ctx), *make_steps(ctx), make_report(ctx)]
        before = deepcopy(route)
        result = hunts.bind(ctx, route)
        self.assertIsNotNone(result)
        self.assertEqual(route, before)
        self.assertFalse(batch.unbound_content(ctx, result))
        self.assertIsNone(hunts.bind(ctx, result))
        for source, stage in zip(route, result, strict=True):
            self.assertEqual(hunts.matches(ctx, stage), source["seq"] in changed)
            if source["seq"] not in changed:
                self.assertEqual(source, stage)
        return ctx, result

    def test_two_independent_cylinders_and_film(self):
        ctx, route = self.bind(67147, {2, 3, 255})
        for seq, marker, scene, rows in ((2, 5864385, 7, [5864387, 5864388, 5864389, 5930379]),
                                         (3, 5864386, 13, [5864390, 5864391, 5864392, 5864393])):
            stage = route[seq]
            self.assertNotIn("triggers", stage)
            self.assertEqual([s["instance"] for s in stage["sites"]], rows)
            self.assertEqual([s["enemy"]["nameId"] for s in stage["sites"]], [3900, 3901, 3902, 3902])
            for s in stage["sites"]:
                e = s["enemy"]
                self.assertEqual((e["range"], e["scene"], e["radius"], e["model"]), (marker, scene, 3.8, 832))
            self.assertFalse(hunts.matches(ctx, dict(stage, sites=stage["sites"][:-1])))
        self.assertFalse(hunts.matches(ctx, dict(route[2], sites=route[3]["sites"])))
        end, = route[-1]["sites"]
        self.assertEqual((end["scenes"], end["clips"], end["rewardScene"], end["move"]["pop"]),
                         ([19, 20, 21], [20], 21, 5856307))
        self.assertFalse(hunts.matches(ctx, dict(route[-1], sites=[dict(end, scenes=[21])])))

    def test_first_survey_then_two_ambushes(self):
        ctx, route = self.bind(68078, {1, 2, 4})
        self.assertEqual([s["op"] for s in route], ["accept", "wait", "kill", "talk", "kill", "complete"])
        points = [route[1]["sites"][0], route[2]["triggers"][0], route[4]["triggers"][0]]
        self.assertEqual([(p["instance"], p["eventAction"], p["scenes"]) for p in points],
                         [(7021337, 50, [12, 13]), (7021338, 50, [24, 25]), (7021339, 50, [43, 44])])
        self.assertEqual([(s["instance"], s["actor"], s["enemy"]["nameId"], s["enemy"]["range"])
                          for seq in (2, 4) for s in route[seq]["sites"]], [
            (7021929, 8045, 5578, 7021338), (7021930, 8032, 5845, 7021338), (7005949, 7569, 5848, 7021339)])
        self.assertIs(route[2]["sites"][0]["enemy"]["human"], True)
        self.assertFalse(hunts.matches(ctx, dict(route[2], triggers=[points[0]])))
        self.assertFalse(hunts.matches(ctx, dict(route[4], triggers=[points[1]])))

    def test_reject_changed_listener(self):
        for q in (67147, 68078):
            ctx = batch.context(batch.ROOT, q)
            route = [make_offer(ctx), *make_steps(ctx), make_report(ctx)]
            raw = deepcopy(ctx["raw"])
            raw["defines"]["ENEMY0"]["value"] = raw["defines"]["ENEMY1"]["value"]
            self.assertIsNone(hunts.bind(dict(ctx, raw=raw), route))


if __name__ == "__main__":
    unittest.main()
