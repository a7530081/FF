"""Tests for lane blk-duty-bosses (needs the installed TC sheets or $E27_EXD)."""
from __future__ import annotations
import copy, json, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/duty_audit"))
import check_blk_duty_bosses as chk  # noqa: E402

DOCS = {d["cfc"]: d for d in chk.load_docs(ROOT)}
SHEETS = chk.Sheets(chk.TABLES, chk.text_rows(DOCS.values()))


def issues(doc):
    return [i["field"] for i in chk.check_doc(doc, SHEETS, ROOT)]


def mutate(cfc, fn):
    d = copy.deepcopy(DOCS[cfc]); fn(d); return issues(d)


class T(unittest.TestCase):
    def test_all_clean(self):
        self.assertEqual(len(DOCS), 14)
        for cfc, d in DOCS.items():
            self.assertEqual(issues(d), [], cfc)

    def test_loader_shape(self):
        for d in DOCS.values():
            for b in d["bosses"]:
                self.assertTrue(b["bnpcNameId"] > 0 and b["tcName"] and b["role"] in ("mid", "final"))

    def test_wrong_name(self):
        self.assertIn("tcName-vs-BNpcName", mutate(72, lambda d: d["bosses"][0].update(tcName="利維坦X")))

    def test_conflict_row_2505_rejected(self):
        out = mutate(72, lambda d: d["bosses"][0].update(bnpcNameId=2505))
        self.assertNotIn("tcName-vs-BNpcName", out)  # same text as 2550: the name rule alone cannot catch it
        self.assertIn("credit-base-not-observed", out)
        self.assertIn("web-id-decode", out)

    def test_same_text_rows_recorded(self):
        self.assertIn(2505, DOCS[72]["bosses"][0]["sameTextRows"])
        self.assertIn("sameTextRows", mutate(61, lambda d: d["bosses"][0].update(sameTextRows=[])))

    def test_helpers_rejected_from_legacy_groups(self):
        rej = lambda c: {r["bnpcBase"] for r in DOCS[c]["rejectedForDeathCredit"]}
        self.assertIn(434, rej(57)); self.assertIn(1570, rej(58))
        self.assertTrue({9020, 1438, 2027} <= rej(15)); self.assertTrue({9020, 410, 1441, 2032} <= rej(16))

    def test_helper_as_credit(self):
        def f(d): d["bosses"][0]["creditBases"] = [{"bnpcBase": 434, "modelChara": 480, "rank": 0, "observedInTerritory": True}]
        out = mutate(60, f)
        self.assertIn("helper-as-credit", out)

    def test_phase1_body_rejected(self):
        def f(d): d["bosses"][0]["creditBases"].append({"bnpcBase": 14587, "modelChara": 307, "rank": 2, "observedInTerritory": True})
        self.assertIn("credit-and-rejected", mutate(830, f))

    def test_rank_vs_role(self):
        self.assertIn("rank-vs-role", mutate(15, lambda d: d["bosses"][0].update(role="final")))

    def test_two_finals(self):
        self.assertIn("final-count", mutate(16, lambda d: d["bosses"][1].update(role="final")))

    def test_inert(self):
        self.assertIn("inert-state", mutate(84, lambda d: d.update(registered=True)))
        self.assertIn("inert-state", mutate(84, lambda d: d["clear"].update(trigger="death")))

    def test_place_name(self):
        self.assertIn("placeNameId", mutate(61, lambda d: d.update(placeNameId=359)))

    def test_web_flag(self):
        self.assertIn("web-zone-flag", mutate(830, lambda d: d["bosses"][0]["web"][0].update(zoneEqualsTerritoryPlaceName=True)))
        self.assertIn("web-id-decode", mutate(77, lambda d: d["bosses"][0]["web"][0].update(garlandMobId="29870000002833")))

    def test_confirmed_needs_web(self):
        self.assertIn("confirmed-without-web-zone", mutate(830, lambda d: d["bosses"][0].update(nameVerdict="confirmed")))

    def test_objective_text(self):
        def f(d): d["sequenceEvidence"]["objectives"][-1]["text"] = "打倒???"
        self.assertIn("objective-text", mutate(15, f))

    def test_unobserved_base(self):
        def f(d): d["bosses"][-1]["creditBases"] = [{"bnpcBase": 1438, "modelChara": 545, "rank": 2, "observedInTerritory": False}]
        self.assertIn("credit-base-not-observed", mutate(15, f))

    def test_duty_name(self):
        self.assertIn("tcName", mutate(27, lambda d: d.update(tcName="披雪大冰壁")))


if __name__ == "__main__":
    unittest.main()
