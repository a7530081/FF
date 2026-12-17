"""Offline checks for local_estimator. No persistence or live state."""
from dataclasses import replace
import unittest

from estimate_hp import Actor, load
from local_estimator import estimate, validate


def mob(n, hp=100):
    return Actor(1036, n, n, 15, 18, "normal", 90, 1.0, hp, str(n))


class LocalCheck(unittest.TestCase):
    def test_name_leakage_and_weight(self):
        rows = [mob(1), mob(2, 110), mob(3, 130), mob(4, 999)]
        rows += [replace(rows[0], site=i) for i in range(10, 80)]
        rows += [replace(rows[3], site=100, hp=222)]
        answer = estimate(rows, mob(4, None))
        self.assertEqual(answer["training_names"], [1,2,3])
        self.assertEqual((answer["hp"], answer["mad"]), (110, 10))
        self.assertEqual(estimate(rows, replace(mob(5, None),site=1))["status"], "insufficient_names")

    def test_no_transfer_or_unlabeled(self):
        rows = [mob(1), mob(2)]
        for kw in [dict(level=14), dict(sync=22), dict(zone=1037), dict(role=None),
                   dict(role="special"), dict(role="add"), dict(role="mid"), dict(role="trial")]:
            self.assertNotIn("hp", estimate(rows+[replace(mob(3), **kw)], mob(4,None)))
        for target in [mob(4), replace(mob(4, None), role=""), replace(mob(4,None), sync=50)]:
            with self.assertRaises(ValueError):
                estimate(rows, target)

    def test_source_exclusion_and_extremes(self):
        rows = [mob(i) for i in range(1,5)] + [mob(5,200)]
        rows.append(replace(mob(5,200), site=8, source="shared"))
        result = estimate(rows, mob(6,None))
        self.assertEqual(result["status"], "reject_extreme")
        self.assertEqual(result["mad"], 0)
        self.assertNotIn("hp", result)
        self.assertEqual(estimate(rows, mob(6,None), blocked_sources={"shared"})["training_names"], [1,2,3,4])
        rows.append(replace(mob(3), site=10, hp=222))
        self.assertEqual(estimate(rows, mob(6,None))["conflicting_names"], [3])

    def test_local_data(self):
        rows, _, _ = load()
        report = validate(rows)
        for mode in ("leave_name_out", "leave_source_out"):
            print(mode, report[mode])
        for key, cohort in report["cohorts"].items():
            print(key, cohort["full_cohort"], {k: (cohort[k]["scored"],cohort[k]["mape_pct"],
                  cohort[k]["bias_pct"]) for k in ("leave_name_out", "leave_source_out")})
            for mode in ("leave_name_out", "leave_source_out"):
                for fold in cohort[mode]["folds"]:
                    self.assertNotIn(fold["name"], fold["training_names"])
        copper = report["cohorts"]["1038/17/20"]
        self.assertEqual(copper["full_cohort"]["extreme_names"], [97,1302])
        self.assertEqual(copper["leave_name_out"]["scored"], 0)
        self.assertEqual(report["cohorts"]["1037/16/19"]["leave_source_out"]["scored"], 0)


if __name__ == "__main__":
    unittest.main()
