"""68832. Require two separately placed enemies, not one per map marker."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_sin_hunt as hunt
from msq_sites import make_offer, make_report
from msq_steps import make_steps


class SinHunt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx = batch.context(batch.ROOT, 68832)
        cls.route = [make_offer(cls.ctx), *make_steps(cls.ctx), make_report(cls.ctx)]

    def test_three_searches_two_distinct_enemies(self):
        before = deepcopy(self.route)
        result = hunt.bind(self.ctx, self.route)
        self.assertIsNotNone(result)
        self.assertEqual(before, self.route)
        self.assertEqual(result[:1] + result[2:], before[:1] + before[2:])
        self.assertEqual([s["op"] for s in result], ["accept", "kill", "talk", "complete"])
        self.assertEqual([hunt.matches(self.ctx, s) for s in result], [False, True, False, False])
        self.assertFalse(batch.unbound_content(self.ctx, result))
        stage = result[1]
        self.assertEqual(stage["huntGroupCounter"], "UI8AH")
        self.assertEqual([(s["instance"], s["eventAction"], s["scenes"], s.get("searchCounter"))
                          for s in stage["triggers"]], [
            (7926055, 50, [2, 3], None), (7926057, 50, [6, 7], "UI8AL"), (7926060, 50, [8, 9], None)])
        self.assertIs(stage["triggers"][1]["searchOnly"], True)
        self.assertEqual([(s["instance"], s["enemy"]["range"], s["enemy"]["scene"])
                          for s in stage["sites"]], [(7926419, 7926055, 3), (7926422, 7926060, 9)])
        for s in stage["sites"]:
            e = s["enemy"]
            self.assertEqual((s["actor"], e["nameId"], e["model"], e["counter"]), (10876, 8443, 2524, ""))

    def test_reject_wrong_credit(self):
        stage = hunt.bind(self.ctx, self.route)[1]
        for change in (dict(searchOnly=False), dict(searchCounter="UI8BH"), dict(eventAction=1)):
            edited = deepcopy(stage)
            edited["triggers"][1].update(change)
            self.assertFalse(hunt.matches(self.ctx, edited))
        edited = deepcopy(stage)
        edited["sites"][0]["enemy"]["range"] = 7926057
        self.assertFalse(hunt.matches(self.ctx, edited))
        self.assertFalse(hunt.matches(self.ctx, dict(stage, sites=stage["sites"][:1])))

    def test_reject_source_drift(self):
        raw = deepcopy(self.ctx["raw"])
        raw["hooks"]["IsAcceptEvent"]["steps"][2]["args"] = [True]
        self.assertIsNone(hunt.bind(dict(self.ctx, raw=raw), self.route))
        binding = deepcopy(hunt._bindings(batch.ROOT)["68832"])
        binding["enemies"]["ENEMY1"]["position"] = self.route[0]["sites"][0]["position"]
        with patch.object(hunt, "_bindings", return_value={"68832": binding}):
            self.assertIsNone(hunt.bind(self.ctx, self.route))


if __name__ == "__main__":
    unittest.main()
