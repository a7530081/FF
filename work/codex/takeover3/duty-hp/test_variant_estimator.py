"""Offline unit and snapshot checks. Run python -B test_variant_estimator.py."""
from dataclasses import replace
import unittest

from variant_estimator import Point, analyze, behavior, compare, load


class VariantChecks(unittest.TestCase):
    def setUp(self):
        self.p = Point((4, 1036, 18, 418, 1207, 15), 1, "a",
                       {"linkRaw": {"group": 3}, "moveAiRaw": 0}, 315, "layout", "add")
        self.q = replace(self.p, site=2, pack="b")

    def test_site_and_pack_holdout(self):
        for donor in (self.p, replace(self.q, hp=None)):
            self.assertEqual(compare(self.p, [donor])["status"], "no_peer")
        for pack in ("a", None, ""):
            d = replace(self.q, pack=pack)
            self.assertEqual(compare(self.p, [d])["status"], "agreement")
            self.assertEqual(compare(self.p, [d], True)["status"], "no_peer")
            self.assertEqual(compare(d, [self.p], True)["status"], "no_peer")

    def test_each_identity_field_and_role(self):
        for index in range(len(self.q.identity)):
            altered = list(self.q.identity)
            altered[index] += 1
            self.assertEqual(compare(self.p, [replace(self.q, identity=tuple(altered))])["status"], "no_peer")
        result = compare(self.p, [replace(self.q, role="mid")])
        self.assertEqual(result["status"], "different_behavior")
        self.assertEqual(result["peers"][0]["differences"]["role"]["donor"], "mid")

    def test_keep_raw_behavior(self):
        raw = dict(position=[0], rotationRad=1, sourceRow="source", instanceId=10,
                   x_arr={"packId": "x", "layerRole": "boss"}, linkRaw={"group": 0},
                   moveAiRaw=False, newFlag=None)
        variant = behavior(raw)
        self.assertEqual(variant["x_arr"], {"layerRole": "boss"})
        diff = compare(self.p, [replace(self.q, behavior=variant)])["peers"][0]["differences"]
        self.assertEqual(set(diff), {"linkRaw", "moveAiRaw", "newFlag", "x_arr"})
        self.assertEqual(diff["newFlag"], {"donor": None})
        self.assertEqual(diff["linkRaw"]["target"], {"group": 3})

    def test_conflicts_errors_and_empty(self):
        other = replace(self.q, site=3, pack="c", hp=111)
        report = analyze([self.p, self.q, other])
        for fold in report["validation"].values():
            self.assertEqual((fold["conflicts"], fold["wrong"], fold["effective"]), (2, 1, 1))
            self.assertEqual(fold["exact_rate"], 0)
        self.assertIsNone(analyze([self.p])["validation"]["pack"]["exact_rate"])

    def test_current_snapshot(self):
        report = analyze(*load())
        self.assertEqual((report["populated_duties"], len(report["missing_maps"])), (13, 10))
        self.assertEqual((report["known"], report["missing"], report["without_identity_peer"]), (325, 505, 497))
        self.assertEqual(report["failures"], [])
        for mode, effective in (("site", 138), ("pack", 39)):
            fold = report["validation"][mode]
            self.assertEqual((fold["total"], fold["effective"], fold["correct"]), (325, effective, effective))
            self.assertEqual(fold["multi_source"], 0)
            self.assertEqual(fold["no_peer"] + fold["different_behavior"] + effective, 325)
            by_site = {r["site"]: r[mode + "_fold"] for r in report["candidates"]}
            self.assertEqual(len(by_site), 8)
            for site in range(3425506, 3425511):
                self.assertEqual(by_site[site]["distinct_hp"], [80])
                self.assertEqual(by_site[site]["matching_sites"], 1)
            self.assertEqual(by_site[4064937]["distinct_hp"], [315])
            self.assertEqual(by_site[4064937]["packs"], 3)
            for site in (3981872, 4106627):
                self.assertEqual(by_site[site]["status"], "different_behavior")
                self.assertTrue(all(peer["differences"] for peer in by_site[site]["peers"]))


if __name__ == "__main__":
    unittest.main()
