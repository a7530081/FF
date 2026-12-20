"""Run the real offline ambient audit once, sharing it across the regression checks."""
from collections import Counter
from pathlib import Path
import json
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ambient

BASELINE = ambient.BASELINE
DIGEST = ambient.BASELINE_SHA


class DeltaSites(unittest.TestCase):
    @staticmethod
    def fixture():
        common = dict(stage="stage", release="version", modules={"Q": "digest"}, catalogHash="rows", profileHash="p")
        data = dict(common, mode="delta", liveClient=False, executed=[1], carried=[2], changes=[{"id":1}, {"id":2}])
        raw = json.dumps(data).encode()
        return dict(common, evidenceHash=ambient.sha(raw)), raw

    def test_collect_once_including_remount_gate_and_triggers(self):
        def npc(i):
            return dict(kind="npc", territory=813, actor=5, instance=i)
        stages = {(1,0): dict(sites=[npc(1)], triggers=[npc(2)]),
                  (1,1): dict(sites=[{"kind":"arrival"}], remount=npc(3)),
                  (2,1): dict(sites=[npc(3)], departure=npc(4)),
                  (3,1): dict(sites=[npc(5)])}
        self.assertEqual(ambient.delta_contacts(*self.fixture(), stages), {813: {(5,1), (5,2), (5,3), (5,4)}})

    def test_reject_wrong_digest_build_and_unknown_quest(self):
        d, raw = self.fixture()
        stages = {(1,0): dict(sites=[]), (2,0): dict(sites=[])}
        for doc, data, routes in ((d, raw + b" ", stages), (dict(d, stage="other"), raw, stages), (d, raw, {})):
            with self.assertRaises(ValueError):
                ambient.delta_contacts(doc, data, routes)


class AmbientAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = ambient.audit(baseline=BASELINE, digest=DIGEST)
        ambient.report(cls.rows, BASELINE)

    def test_mounted_inventory(self):
        self.assertEqual(len(self.rows), 105)
        self.assertFalse(any(c["missingMap"] for _, c in self.rows.values()))
        self.assertEqual([z for z, (_, c) in self.rows.items() if c["disabledMap"]], [388])
        self.assertEqual(self.rows[388][1]["talk"], 0)

    def test_every_position_accounted_for(self):
        for zone, (_, c) in self.rows.items():
            with self.subTest(zone=zone):
                self.assertLessEqual(c["talk"], c["positions"])
                self.assertEqual(c["talk"], c["visible"] + c["hidden"] + c["disabled"])
                self.assertEqual(c["hidden"], sum(n for k, n in c.items() if k.startswith("hidden/")))
                self.assertEqual(c["visible"], c["passed"])
                self.assertEqual(c["direct"] + c["nested"], c["passed"])
                self.assertEqual(c["noData"] + c["noBranch"] + c["fallback"], 0)
                self.assertEqual(c["passedMaps"], int(c["passed"] > 0))
                self.assertEqual(c["passedMaps"] + c["emptyMap"] + c["noTalkMap"] + c["hiddenMap"], 1)

    def test_chapter_dispatch_totals(self):
        fields = "maps passedMaps positions talk hidden passed direct nested".split()
        expected = {
            2: (32, 30, 5362, 1533, 239, 1294, 979, 315),
            3: (12, 11, 2425, 318, 71, 247, 147, 100),
            4: (16, 12, 3077, 504, 60, 444, 287, 157),
            5: (10, 9, 2299, 437, 70, 367, 61, 306),
            6: (18, 9, 3182, 512, 75, 437, 153, 284),
            7: (17, 12, 2728, 382, 70, 312, 87, 225),
        }
        for era, want in expected.items():
            with self.subTest(era=era):
                total = sum((c for k, c in self.rows.values() if k == era), Counter())
                self.assertEqual(tuple(total[key] for key in fields), want)


class GatedAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = ambient.audit(gated_only=True, baseline=BASELINE, digest=DIGEST)
        ambient.gated_report(cls.rows, BASELINE)

    def test_only_hidden_quest_placements(self):
        total = sum((c for _, c in self.rows.values()), Counter())
        self.assertEqual((total["baselineVisible"], total["gated"]), (3101, 546))
        self.assertEqual(total["noPlan"], 260)
        self.assertEqual(total["unqualified"] + total["stillHidden"] + total["offerGap"], 0)
        for zone, (_, c) in self.rows.items():
            with self.subTest(zone=zone):
                self.assertEqual(c["gated"], c["noPlan"] + c["offer"] + c["passed"])
                self.assertEqual(c["visible"], c["passed"])
                self.assertEqual(c["direct"] + c["nested"], c["passed"])
                self.assertEqual(c["fallback"] + c["noBranch"] + c["noData"], 0)
                self.assertLessEqual(c["otherIssuer"], c["passed"])

    def test_previously_hidden_maps(self):
        self.assertEqual([z for z, (_, c) in self.rows.items() if c["passed"] and not c["baselineVisible"]],
                         [212, 829, 1056, 1077, 1089, 1160])

    def test_quest_invitations_separate_from_talk(self):
        fields = "gatedMaps gated noPlan offer passedMaps passed direct nested".split()
        expected = {
            2: (23, 200, 106, 17, 7, 77, 68, 9),
            3: (9, 71, 32, 2, 7, 37, 18, 19),
            4: (12, 60, 21, 10, 10, 29, 10, 19),
            5: (8, 70, 36, 9, 7, 25, 10, 15),
            6: (12, 75, 37, 3, 11, 35, 22, 13),
            7: (10, 70, 28, 4, 9, 38, 8, 30),
        }
        for era, want in expected.items():
            with self.subTest(era=era):
                total = sum((c for k, c in self.rows.values() if k == era), Counter())
                self.assertEqual(tuple(total[key] for key in fields), want)


if __name__ == "__main__":
    options = ambient.arguments(scoped=False)
    BASELINE, DIGEST = options.baseline, options.digest
    unittest.main(argv=[sys.argv[0]], defaultTest="GatedAudit" if options.gated_only else "AmbientAudit",
                  verbosity=2)
