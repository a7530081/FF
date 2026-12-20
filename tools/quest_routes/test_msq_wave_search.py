"""Offline reconstruction and rejection cases for the two surveys of 69983."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_wave_search as survey
from msq_sites import make_offer, make_report
from msq_steps import make_steps


class WaveSearch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx = batch.context(batch.ROOT, 69983)
        cls.route = [make_offer(cls.ctx), *make_steps(cls.ctx), make_report(cls.ctx)]

    def test_two_surveys_one_location_three_waves(self):
        before = deepcopy(self.route)
        result = survey.bind(self.ctx, self.route)
        self.assertIsNotNone(result)
        self.assertEqual(self.route, before)
        self.assertEqual(result[:2] + result[-1:], before[:2] + before[-1:])
        self.assertEqual([s["op"] for s in result], ["accept", "talk", "kill", "wait", "complete"])
        self.assertEqual([survey.matches(self.ctx, s) for s in result], [False, False, True, True, False])
        self.assertFalse(batch.unbound_content(self.ctx, result))
        self.assertIsNone(survey.bind(self.ctx, result))
        hunt, follow = result[2:4]
        trigger, = hunt["triggers"]
        wait, = follow["sites"]
        self.assertEqual(trigger["position"], wait["position"])
        keys = ("actor", "instance", "eventAction", "scenes", "fade")
        self.assertEqual(tuple(trigger[k] for k in keys), (2012225, 8950542, 50, [5, 6], False))
        self.assertEqual(tuple(wait[k] for k in keys), (2012442, 8962285, 68, [17, 18], True))
        self.assertNotIn("move", wait)
        self.assertEqual(result[-1]["sites"][0]["scenes"], [19])
        self.assertEqual([(s["instance"], s["actor"], s["enemy"]["wave"], s["enemy"]["nameId"])
                          for s in hunt["sites"]], [
            (8950544, 13982, 1, 11056), (8950546, 13981, 2, 11057), (8950547, 13981, 2, 11057),
            (8950548, 13980, 3, 11056), (8950549, 13980, 3, 11056)])
        self.assertEqual(len({tuple(s["position"]) for s in hunt["sites"]}), 5)
        for site in hunt["sites"]:
            enemy = site["enemy"]
            self.assertEqual((enemy["range"], enemy["scene"], enemy["counter"]), (8950542, 6, ""))

    def test_no_early_credit_or_cross_survey(self):
        hunt, follow = survey.bind(self.ctx, self.route)[2:4]
        self.assertFalse(survey.matches(self.ctx, dict(hunt, sites=hunt["sites"][:-1])))
        for index, edit in ((2, dict(wave=1)), (0, dict(wave=True)), (1, dict(counter="UI8AL")),
                            (3, dict(range=8962285))):
            changed = deepcopy(hunt)
            changed["sites"][index]["enemy"].update(edit)
            self.assertFalse(survey.matches(self.ctx, changed))
        for edit in (dict(instance=8950542), dict(eventAction=50), dict(scenes=[18]), dict(move=None)):
            changed = dict(follow, sites=[dict(follow["sites"][0], **edit)])
            self.assertFalse(survey.matches(self.ctx, changed))

    def test_fail_closed_on_source_drift(self):
        raw = deepcopy(self.ctx["raw"])
        raw["hooks"]["OnPopEnemy"]["steps"][1]["condition"] = "true"
        self.assertIsNone(survey.bind(dict(self.ctx, raw=raw), self.route))
        records = deepcopy(survey._bindings(batch.ROOT)["69983"])
        records["enemies"]["ENEMY4"]["layoutInstanceId"] = 8950548
        with patch.object(survey, "_bindings", return_value={"69983": records}):
            self.assertIsNone(survey.bind(self.ctx, self.route))
        route = deepcopy(self.route)
        route[-1]["sites"][0]["scenes"] = [20]
        self.assertIsNone(survey.bind(self.ctx, route))


if __name__ == "__main__":
    unittest.main()
