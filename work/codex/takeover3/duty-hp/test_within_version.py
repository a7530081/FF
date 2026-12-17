"""Regression checks for the read-only, version-sensitive HP comparison."""
from copy import deepcopy
from dataclasses import replace
from fractions import Fraction
import unittest

import within_version as v


class VersionComparison(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = v.read(v.PROFILE)
        cls.stats = v.diagnostic(cls.profile)

    def test_manor_leave_out_whole_numeric_pair(self):
        x = self.stats[1040]
        self.assertTrue(x["compatible"])
        self.assertEqual((x["unique_names"], x["unique_pairs"]), (3, 2))
        self.assertEqual([(f["names"], f["old"], f["reference"], f["predicted"], f["training_pairs"])
                          for f in x["folds"]], [([431, 434], 2528, 2420, 2420, 1), ([427], 8116, 7768, 7769, 1)])

    def test_toto_rejects_shared_factor(self):
        x = self.stats[1039]
        self.assertFalse(x["compatible"])
        self.assertEqual(x["estimates"], [])
        self.assertEqual([(f["old"], f["reference"], f["predicted"]) for f in x["folds"]],
                         [(703, 467, 570), (2011, 1340, 1628), (6545, 6248, 4354)])

    def test_only_old_bodies_and_distinct_sentries(self):
        self.assertEqual([(r["name"], r["base"], r["low"], r["high"])
                          for r in self.stats[1040]["estimates"]], [
            (633, 276, 1210, 1210), (428, 275, 8568, 8570), (428, 258, 1071, 1071),
            (423, 272, 17136, 17139), (426, 273, 7068, 7070), (422, 255, 12638, 12640)])

    def test_repeated_actors_not_votes(self):
        pairs = [x for x in v.CALIBRATION if x.zone == 1040]
        self.assertEqual(v.compare(pairs), v.compare(list(reversed(pairs)) + pairs[:2] * 15))
        for wrong in [replace(pairs[0], base=111), replace(pairs[0], ref=2421), replace(pairs[0], old=2530)]:
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                v.compare(pairs + [wrong])

    def test_insufficient_mixed_or_invalid(self):
        p, q = v.CALIBRATION[:2]
        for sample in [[], [p], [p, p], [p, replace(q, old=p.old)], [p, replace(q, ref=p.ref)],
                       [p, replace(q, zone=1040)], [p, replace(q, old=True)], [p, replace(q, ref=0)]]:
            with self.subTest(sample=sample), self.assertRaises(ValueError):
                v.compare(sample)

    def test_upper_bound_excluded(self):
        self.assertEqual(v.nearest(Fraction(5, 2)), 3)
        pairs = [v.Pair(1040, 1, 1, 3, 1), v.Pair(1040, 2, 2, 5, 3)]
        self.assertFalse(v.compare(pairs)["compatible"])

    def test_source_drift_rejected(self):
        for key, name, change in [
            ("historicalRows", 422, dict(base=14504)), ("historicalRows", 427, dict(hp=7768)),
            ("rows", 434, dict(hp=2528)), ("rows", 434, dict(estimated=True)),
            ("rows", 441, dict(base=1355)), ("rows", 442, dict(role="normal"))]:
            profile = deepcopy(self.profile)
            row = next(r for r in profile[key] if r["territory"] in (1039, 1040) and r["name"] == name
                       and (name != 441 or r["base"] == 271))
            row.update(change)
            with self.subTest(key=key, name=name, change=change), self.assertRaises(ValueError):
                v.diagnostic(profile)


if __name__ == "__main__":
    unittest.main()
