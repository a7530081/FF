"""Offline data and mutation checks for the Garlemald four-point survey."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_winter_search as survey
from msq_sites import make_offer, make_report
from msq_steps import make_steps


class WinterSearch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx = batch.context(batch.ROOT, 70208)
        cls.source = [make_offer(cls.ctx), *make_steps(cls.ctx), make_report(cls.ctx)]
        cls.result = survey.bind(cls.ctx, cls.source)

    def test_survey_points_and_independent_flags(self):
        stage = self.result[2]
        self.assertEqual(stage["huntGroupCounter"], "UI8AH")
        self.assertEqual([(t["instance"], t["scenes"], t["eventAction"], t.get("searchOnly"), t.get("searchCounter"))
                          for t in stage["triggers"]], [
            (9553296, [5, 6], 50, None, None), (9720935, [9, 10], 50, None, None),
            (9720939, [21, 22], 50, True, "UI8AL"), (9720940, [23, 24], 50, True, "UI8BH")])
        self.assertTrue(survey.matches(self.ctx, stage))

    def test_all_level_rows_keep_their_own_waves_and_sizes(self):
        sites = self.result[2]["sites"]
        self.assertEqual([s["instance"] for s in sites], [9629502, *range(9629497, 9629502)])
        self.assertEqual([(s["actor"], e["range"], e["nameId"], e["wave"], e["scale"], e["counter"])
                          for s in sites for e in [s["enemy"]]],
                         [(16030, 9553296, 12277, 1, 1, "")] +
                         [(16028, 9720935, 12276, 1, 1, "")] * 3 +
                         [(16029, 9720935, 12276, 2, 2, "")] * 2)

    def test_filmed_report_and_landing_are_atomic(self):
        self.assertEqual(self.source[2]["block"], "kill")
        self.assertEqual(self.source[-1]["sites"][0]["scenes"], [26])
        self.assertIsNone(survey.bind(self.ctx, self.result))
        self.assertFalse(batch.unbound_content(self.ctx, self.result))
        report = self.result[-1]
        site, = report["sites"]
        self.assertEqual((site["scenes"], site["clips"], site["rewardScene"], site["move"]["pop"]),
                         ([25, 26], [25], 26, 9553332))
        self.assertTrue(survey.matches(self.ctx, report))
        self.assertFalse(survey.matches(self.ctx, self.source[-1]))

    def test_changed_evidence_or_forced_progress_stays_closed(self):
        raw = deepcopy(self.ctx["raw"])
        raw["hooks"]["OnPopEnemy"]["steps"][0]["condition"] = ""
        self.assertIsNone(survey.bind(dict(self.ctx, raw=raw), self.source))
        for key, idx, changed in (("triggers", 2, dict(searchCounter="UI8BH")),
                                  ("sites", 4, dict(wave=1)), ("sites", 0, dict(counter="UI8AL"))):
            stage = deepcopy(self.result[2])
            site = stage[key][idx]
            site.get("enemy", site).update(changed)
            self.assertFalse(survey.matches(self.ctx, stage))


if __name__ == "__main__":
    unittest.main()
