"""Synthetic and offline reference regression tests. Run python -B test_estimate_hp.py."""
from dataclasses import replace
import unittest

from estimate_hp import Actor, MODELS, analyse, group_samples, light_duties, predict, sastasha_role


def mob(t, level, hp, name=10, site=1, role="normal"):
    return Actor(t, site, name, level, level + 2, role, 100, 0.5, hp)


def results(samples, role="normal"):
    return analyse(samples)["buckets"][role]["models"]


class TestDutyEstimation(unittest.TestCase):
    def test_holdout_removes_every_identity_in_the_zone(self):
        training = [mob(20, 15, 100), mob(30, 25, 300)]
        held = [mob(10, 20, 800), mob(10, 20, 1600, 11, 2)]
        changed = [replace(r, hp=r.hp * 30) for r in held]
        before = results(held + training)
        after = results(training + changed)
        for model, expected in (("field", 200), ("level2", 185), ("sync_g", 187), ("level_g", 187)):
            a, b = (result[model]["folds"][0] for result in (before, after))
            self.assertEqual(a["held_out"], 10)
            self.assertEqual([c["predicted"] for c in a["cases"]], [expected] * 2)
            self.assertEqual([c["predicted"] for c in b["cases"]], [expected] * 2)
            self.assertNotEqual(a["mape_pct"], b["mape_pct"])

    def test_repeated_placement_variants_have_one_vote(self):
        a = mob(1, 15, 200)
        rows = [a, mob(1, 15, 400, 11, 2), mob(2, 18, 100), mob(3, 16, 100)]
        variants = [replace(a, site=i) for i in range(3, 110)]
        self.assertEqual(results(rows), results(variants + rows))
        self.assertEqual(results(rows)["field"]["folds"][2]["cases"][0]["predicted"], 200)
        with self.assertRaises(ValueError):
            results(rows + [a])

    def test_macro_mape_uses_duties_not_actor_or_point_counts(self):
        rows = [mob(1, 15, 100), mob(1, 15, 200, 11, 2), mob(2, 18, 200)]
        result = results(rows)["field"]
        self.assertAlmostEqual(result["macro_mape_pct"], (50 + 25) / 2)
        self.assertEqual(result["worst_actor_ape_pct"], 100)
        self.assertEqual(result["worst_duty_mape_pct"], 50)
        self.assertEqual(result["interpolation_duties"], 0)
        self.assertIsNone(result["interpolation_mape_pct"])
        self.assertIsNone(results(rows[:2])["field"]["macro_mape_pct"])

    def test_no_difficulty_or_role_transfer(self):
        rows = [mob(1, 15, 200), mob(2, 25, 300)]
        extra = [mob(1, 15, 30000, 12, 2, "mid"), mob(4, 15, 1, role="special")]
        self.assertEqual(results(rows), results(rows + extra))
        with self.assertRaises(ValueError):
            results(rows + [mob(3, 50, 500)])
        with self.assertRaises(ValueError):
            results(rows + [mob(3, 15, 200, role="typo")])
        only = dict(totalPlayers=4, parties=1, levelRequired=20, levelSync=22,
                    territoryType=7, instanceContentRow=8, cfc=9)
        docs = [{"duty": dict(only, **kw)} for kw in ({}, {"totalPlayers": 8}, {"levelSync": 50}, {"parties": 2})]
        self.assertEqual(list(light_duties(docs)), [7])
        with self.assertRaises(ValueError):
            light_duties(docs + [{"duty": dict(only, territoryType=100, cfc=99)}])

    def test_conflicts_or_phase_rows_cannot_supply_a_final(self):
        row = mob(1, 15, 200, role="final")
        other = replace(row, site=2, hp=500)
        groups, mixed = group_samples([row, other])
        self.assertFalse(groups["final"])
        self.assertEqual(mixed[0]["hp"], [200, 500])
        self.assertEqual(analyse([row, other], [replace(row, hp=None)])["targets"][0]["status"],
                         "known_or_ambiguous_final")
        with self.assertRaises(ValueError):
            group_samples([row, replace(other, name=99)])

    def test_level_inside_but_sync_outside_is_edge(self):
        rows = [mob(1, 15, 100), replace(mob(2, 20, 120), sync=35), mob(3, 25, 150)]
        m = results(rows)["field"]
        self.assertEqual(m["interpolation_duties"], 0)
        self.assertEqual(m["folds"][1]["training_sync"], [17, 27])
        self.assertFalse(m["folds"][1]["cases"][0]["in_range"])

    def test_source_holdout_excludes_whole_duties(self):
        rows = [replace(mob(i, 15+i, 100*i), source=s)
                for i,s in enumerate(["a","b","b","c"], 1)]
        rows += [replace(mob(2, 17, 888, 20, 2), source="other")]
        result = analyse(rows)["buckets"]["normal"]["source_models"]["field"]
        for fold in result["folds"][1:3]:
            self.assertEqual(fold["excluded_duties"], [2,3])
            self.assertEqual(fold["cases"][0]["predicted"], 250)
        self.assertTrue(result["folds"][1]["cases"][0]["in_range"])

    def test_reference_sensitivity(self):
        from estimate_hp import load
        samples, targets, excluded = load()
        report = analyse(samples, targets, excluded)
        base, alt = report["buckets"]["final"], report["sensitivity_1042"]["final"]
        self.assertEqual(base["duties"], alt["duties"])
        for bucket, hp in [(base,47684),(alt,51436)]:
            folds = {f["held_out"]: f for f in bucket["source_models"]["level2"]["folds"]}
            for t in (1041,1042):
                self.assertEqual(folds[t]["excluded_duties"], [1041,1042])
                self.assertFalse(folds[t]["cases"][0]["in_range"])
            self.assertEqual(folds[1042]["cases"][0]["observed"], hp)
        self.assertNotEqual(base["models"]["level2"]["macro_mape_pct"],
                            alt["models"]["level2"]["macro_mape_pct"])
        self.assertEqual(base["models"]["level2"]["interpolation_duties"], 3)
        self.assertEqual(base["source_models"]["level2"]["interpolation_duties"], 2)
        self.assertEqual([r["hp"]["level2"] for r in report["targets"]], [16339, 22239])
        self.assertEqual([r["hp"]["level2"] for r in report["sensitivity_1042"]["targets"]],
                         [17625, 23989])

    def test_targets_in_span_only(self):
        group = group_samples([mob(1, 15, 100, role="final"), mob(2, 25, 300, role="final")])[0]["final"]
        t = mob(3, 20, None, role="final")
        self.assertEqual(predict(group, t)["hp"].keys(), MODELS.keys())
        self.assertEqual(predict(group, replace(t, level=14))["status"], "outside_training_levels")
        self.assertEqual(predict(group, replace(t, sync=35))["status"], "outside_training_levels")
        self.assertEqual(predict({1: group[1]}, t)["status"], "insufficient_duties")
        for bad in (replace(t, role="trial"), replace(t, zone=1), replace(t, hp=400)):
            with self.assertRaises(ValueError):
                predict(group, bad)

    def test_sastasha_has_role_specific_variants(self):
        self.assertEqual(sastasha_role(1205, 414), "add")
        self.assertEqual(sastasha_role(1205, 1065), "normal")
        self.assertEqual(sastasha_role(342, 412), "special")
        self.assertEqual(sastasha_role(1382, 2281), "mid")
        self.assertEqual(sastasha_role(1206, 417), "final")


if __name__ == "__main__":
    unittest.main()
