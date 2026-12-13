"""unittest for check_doh_min.py. Project data root: env E27_ROOT or the checkout this folder sits in. Sheet tests skip when the TC install is absent.
Run: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 -m unittest discover -s data/original-client/quests/e27-doh-MIN -p "test_*.py" """
import copy, json, os, sys, unittest
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_doh_min as C

ROOT = Path(os.environ.get("E27_ROOT") or HERE.parents[3])
REG = C.jload(HERE / "register.json")


def run(reg, sheets=False):
    return C.check(ROOT, sheets, register=reg)


class T(unittest.TestCase):
    def test_register_matches_data(self):
        errors, notes, servable = run(REG)
        self.assertEqual(errors, [])

    def test_only_two_servable(self):
        _, _, servable = run(REG)
        self.assertEqual(sorted(servable), [65728, 66133])
        served, _ = C.served_capabilities(ROOT)
        for q in REG["quests"]:
            if q["status"] == "servable":
                self.assertTrue(set(q["capabilitiesNeeded"]) <= served)

    def test_every_chain_quest_has_the_measured_item_and_quantity(self):
        want = {66135: (5106, 10), 66136: (5432, 10), 66138: (5124, 10), 66139: (5519, 10), 66140: (5599, 15), 66141: (5491, 15),
                66142: (5125, 15), 66179: (5138, 20), 66180: (5168, 20), 66181: (5115, 20), 66182: (5121, 3)}
        got = {q["questId"]: (q["requiredItem"]["itemId"], q["requiredItem"]["qty"]) for q in REG["quests"] if q["requiredItem"]}
        self.assertEqual(got, want)

    def test_stale_quantity_detected(self):
        bad = copy.deepcopy(REG)
        next(q for q in bad["quests"] if q["questId"] == 66135)["requiredItem"]["qty"] = 11
        self.assertTrue(any("66135 requiredItem" in e for e in run(bad)[0]))

    def test_blocked_quest_cannot_be_promoted(self):
        bad = copy.deepcopy(REG)
        next(q for q in bad["quests"] if q["questId"] == 66135)["status"] = "servable"
        bad["servable"] = sorted(bad["servable"] + [66135])
        errs = run(bad)[0]
        self.assertTrue(any("66135" in e for e in errs))

    def test_missing_register_quest_detected(self):
        bad = copy.deepcopy(REG)
        bad["quests"] = [q for q in bad["quests"] if q["questId"] != 66182]
        self.assertTrue(run(bad)[0])

    def test_inventory_hand_over_is_never_a_served_capability(self):
        served, _ = C.served_capabilities(ROOT)
        for c in ("inventory-item-hand-over", "inventory-item-count-todo", "gather-node"):
            self.assertNotIn(c, served)

    def test_blocked_definitions_are_inert_and_record_the_item(self):
        for q in REG["quests"]:
            d = C.jload(HERE / q["definitionFile"])
            if q["status"] != "servable":
                self.assertIn("inert", d["status"])
            self.assertEqual(d["requiredItems"], [q["requiredItem"]] if q["requiredItem"] else [])

    def test_sheets(self):
        sh = C.Sheets(ROOT, True)
        if not sh.ok:
            self.skipTest(sh.reason)
        errors, _, _ = run(REG, True)
        self.assertEqual(errors, [])

    def test_sheet_stale_gathering_detected(self):
        sh = C.Sheets(ROOT, True)
        if not sh.ok:
            self.skipTest(sh.reason)
        bad = copy.deepcopy(REG)
        next(q for q in bad["quests"] if q["questId"] == 66136)["gathering"][0]["baseLevel"] = 6
        self.assertTrue(any("66136 gathering" in e for e in run(bad, True)[0]))


if __name__ == "__main__":
    unittest.main()
