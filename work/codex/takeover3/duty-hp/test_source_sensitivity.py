"""Offline regression for the five-duty sensitivity diagnostic."""
from dataclasses import replace
import unittest

import source_sensitivity as s


class SourceChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = s.diagnostic()

    def test_origin(self):
        self.assertEqual(s.origin("https://EXAMPLE.com:80/a#test"), "example.com")
        self.assertEqual(s.origin(s.LOCAL), s.LOCAL)
        with self.assertRaises(ValueError):
            s.origin("file:///local")

    def test_holdout_by_site(self):
        base = self.data["baseline"]
        self.assertEqual(base["interior_host_cases"], 0)
        folds = {f["held_host"]:f for f in base["leave_host_out"]}
        web = folds["finalfantasy.fandom.com"]
        self.assertEqual(web["train"], [1036])
        self.assertEqual(len(web["cases"]), 4)
        self.assertTrue(all(c["status"]=="insufficient_duties" and "predicted" not in c for c in web["cases"]))
        self.assertEqual(folds[s.LOCAL]["cases"][0]["status"], "edge_only")
        for branch in ("baseline", "alternative_1042"):
            for fold in self.data[branch]["leave_host_out"]:
                self.assertTrue(set(fold["train"]).isdisjoint(c["zone"] for c in fold["cases"]))

    def test_votes_and_substitution(self):
        base, alt = self.data["baseline"], self.data["alternative_1042"]
        self.assertEqual((base["duty_vote"],base["page_vote"]), (16339,16075))
        self.assertEqual(alt["duty_vote"],17625)
        self.assertEqual([r["zone"] for r in alt["training"]], sorted(s.ZONES))
        self.assertEqual(alt["training"][-1]["source"], s.ALTERNATE)
        self.assertEqual(alt["training"][-1]["hp"], 51436)
        self.assertEqual(alt["training"][:-1],base["training"][:-1])
        self.assertEqual(alt["leave_one_out"][-1],base["leave_one_out"][-1])
        for b in (base,alt):
            print(b["duty_vote"], b["page_vote"], b["hostname_vote"], b["leave_one_out"])

    def test_historical_is_comparison_only(self):
        history = self.data["historical_only"]
        self.assertEqual(history["delta"],5391)
        self.assertEqual(history["status"],"hold-version")
        self.assertAlmostEqual(history["signed_pct"],5391/10948*100)
        samples, targets, _ = s.hp.load()
        rows = [r for r in samples if r.role=="final"]
        target, = [r for r in targets if r.zone==1039]
        with self.assertRaises(ValueError):
            s.scenario(rows, replace(target,hp=10948), {})
        with self.assertRaises(ValueError):
            s.scenario(rows+[replace(target,hp=10948)], target, {})


if __name__ == "__main__":
    unittest.main()
