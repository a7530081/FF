import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/job_audit"))
import check_duty_bosses_e27_2 as chk  # noqa: E402


class E27Duty2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sheets = chk.load_sheets()
        cls.docs = {p.stem: json.loads(p.read_text("utf-8")) for p in chk.DATA.glob("cfc-*.json")}

    def test_all_six_clean(self):
        checked, issues = chk.run()
        self.assertEqual(checked, [16, 27, 32, 72, 77, 830])
        self.assertEqual(issues, [])

    def test_states(self):
        held = {k for k, d in self.docs.items() if d["registration"]["state"] == "held"}
        self.assertEqual(held, {"cfc-72", "cfc-830"})

    def test_helper_as_final_is_rejected(self):
        doc = copy.deepcopy(self.docs["cfc-77"])
        doc["boss"]["finalBody"]["bnpcBase"] = 2988
        self.assertTrue(any("helper" in i["issue"] for i in chk.check_doc(doc, self.sheets)))

    def test_wrong_display_name_is_rejected(self):
        doc = copy.deepcopy(self.docs["cfc-16"])
        doc["boss"]["displayName"] = "蓋烏斯的幻影"
        self.assertTrue(any("displayName" in i["issue"] for i in chk.check_doc(doc, self.sheets)))

    def test_wrong_duty_or_quest_name_is_rejected(self):
        doc = copy.deepcopy(self.docs["cfc-27"])
        doc["tcName"] += "X"
        doc["entry"]["unlockQuest"]["tcName"] += "X"
        found = {i["issue"] for i in chk.check_doc(doc, self.sheets)}
        self.assertIn("tcName differs from ContentFinderCondition", found)
        self.assertIn("unlock quest name differs from Quest", found)

    def test_enabled_is_rejected(self):
        doc = copy.deepcopy(self.docs["cfc-27"])
        doc["completion"]["enabled"] = True
        self.assertTrue(any("default-off" in i["issue"] for i in chk.check_doc(doc, self.sheets)))

    def test_phantom_gaius_base_not_accepted(self):
        doc = copy.deepcopy(self.docs["cfc-16"])
        doc["boss"]["finalBody"]["bnpcBase"] = 14454
        self.assertTrue(chk.check_doc(doc, self.sheets))

    def test_conflicting_name_cannot_register(self):
        doc = copy.deepcopy(self.docs["cfc-72"])
        doc["registration"]["state"] = "registered-inert"
        doc["boss"]["finalBody"] = dict(doc["boss"]["heldBodies"][0], modelChara=305, rank=2)
        self.assertTrue(any("conflicting" in i["issue"] for i in chk.check_doc(doc, self.sheets)))


if __name__ == "__main__":
    unittest.main()
