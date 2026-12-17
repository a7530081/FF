"""Offline regression tests for external_finals. No network or game calls."""
from dataclasses import replace
import json
from pathlib import Path
import unittest

import external_finals as ex


class ExternalFinals(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = ex.report()
        cls.rows = {r["level"]: r for r in cls.data["cases"]}
        cls.profile = ex.hp.read(ex.hp.PROFILE)
        samples, cls.targets, _ = ex.hp.load(cls.profile)
        cls.finals = [x for x in samples if x.role == "final"]

    def test_duties_not_source_count(self):
        self.assertEqual(set(self.rows), {20, 24, 28, 35, 38, 44, 47})
        self.assertEqual(self.data["training"], (1036, 1037, 1038, 1041, 1042))
        self.assertEqual(self.data["interior"]["all"]["duties"], 4)
        self.assertEqual(self.data["extrapolation"]["all"]["duties"], 1)
        self.assertEqual(self.data["interior"]["different_host"]["duties"], 3)
        self.assertEqual(self.rows[20]["different_host"]["values"], [8010])
        self.assertEqual(self.rows[38]["different_host"]["values"], [])
        self.assertEqual(self.rows[47]["different_host"]["values"], [67513])
        with self.assertRaises(ValueError):
            ex.summary([self.rows[24], self.rows[24]])

    def test_same_page_and_copies_do_not_add_votes(self):
        urls = (("https://a.test/q", 100), ("https://a.test/b", 200))
        copies = urls + (("https://a.test/q#boss", 100), ("https://b.test/quote", 100))
        pred = dict.fromkeys(ex.METHODS, 130)
        self.assertEqual(ex.score(pred, urls), ex.score(pred, copies))
        for item in (("https://a.test/q#boss", 300), ("file:/local", 99),
                     ("https://a.test/c", 0), ("https://a.test/c", True)):
            with self.subTest(item=item), self.assertRaises(ValueError):
                ex.score(pred, urls + (item,))

    def test_change_holdout_has_no_effect_on_fit(self):
        levels = {20: {"maxHp": 420, "g": .39}}
        original = ex.EXTRA[0]
        bogus = replace(original, readings=(("https://held.test", 1),))
        fit = ex.predict(self.finals, levels, original)
        self.assertEqual(fit, ex.predict(list(reversed(self.finals)), levels, bogus))
        self.assertEqual(fit["nearest_levels"], [17, 16, 15])
        self.assertEqual(fit["predicted"]["near_field"], 7727)
        high = [replace(x, hp=x.hp * 1000) if x.level == 17 else x for x in self.finals]
        self.assertEqual(ex.predict(high, levels, original)["predicted"]["near_field"], 7727)
        for bad in (self.finals[:-1], [*self.finals[1:], self.finals[-1]],
                    [*self.finals[1:], replace(self.finals[0], role="trial")]):
            with self.assertRaises(ValueError):
                ex.predict(bad, levels, original)

    def test_legacy_body_and_source_must_match(self):
        self.assertEqual(self.rows[24]["values"], [10948])
        self.assertEqual(self.rows[28]["values"], [13204])
        self.assertEqual(self.rows[24]["predicted"]["level2"], 16339)
        self.assertEqual(self.rows[28]["predicted"]["level2"], 22239)
        for change in (dict(base=14504), dict(role="mid"), dict(hp=13205), dict(phase="one")):
            altered = [dict(r, **change) if r["instance"] == 3632938 else r
                       for r in self.profile["historicalRows"]]
            with self.subTest(change=change), self.assertRaises(ValueError):
                ex.historical(dict(self.profile, historicalRows=altered), self.targets)

    def test_open_estimates_never_scored(self):
        for level, span, low, high in [(35, "interior", 30285, 44854),
                                       (44, "extrapolation", 47863, 70888)]:
            row = self.rows[level]
            self.assertEqual(row["status"], "OPEN")
            self.assertEqual(row["span"], span)
            self.assertEqual(row["values"], [])
            self.assertEqual(row["level2_envelope"], [low, high])
            self.assertEqual(row["signed_pct"]["level2"], [])
        self.assertEqual(self.rows[47]["span"], "extrapolation")
        self.assertEqual(self.rows[38]["span"], "interior")

    def test_per_duty_errors_and_source_sensitivity(self):
        metrics = self.data["interior"]["all"]["metrics"]
        self.assertEqual([round(metrics[k]["mape"], 2) for k in ex.METHODS], [45.08, 40.42, 29.5, 65.71])
        self.assertAlmostEqual(metrics["near_field"]["worst"], 55.07, places=2)
        self.assertEqual([round(x, 2) for x in metrics["level2"]["source_range"]], [43.71, 46.45])
        edge = self.data["extrapolation"]["all"]["metrics"]
        self.assertAlmostEqual(edge["level2"]["mape"], 4.18, places=2)

    def test_documented_values_reproduce(self):
        json.dumps(self.data, allow_nan=False)
        notes = Path(__file__).with_name("external-finals.md").read_text(encoding="utf-8-sig")
        self.assertIn("\n".join(ex.table(self.data)), notes)
        for row in self.data["cases"]:
            for page, _ in row["readings"]:
                self.assertIn(page, notes)


if __name__ == "__main__":
    unittest.main()
