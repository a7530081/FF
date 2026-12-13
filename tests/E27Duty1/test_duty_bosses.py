"""Offline tests for data/original-client/duties/e27-1 (run: python -I -B -X utf8 tests/E27Duty1/test_duty_bosses.py)."""
import copy
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "e27"))
import check_duty_bosses as checker  # noqa: E402

FILES = ROOT / "data/original-client/duties/e27-1"


class DutyBosses(unittest.TestCase):
    def test_current_data_passes(self):
        checked, issues = checker.check(ROOT, checker.TABLES)
        self.assertEqual(issues, [])
        self.assertEqual(sorted(c["route"] for c in checked), sorted(f"cfc-{n}" for n in (6, 8, 57, 11, 58, 15)))

    def test_all_default_off(self):
        for path in FILES.glob("*.json"):
            d = json.loads(path.read_text("utf-8"))
            self.assertFalse(d["registered"])
            self.assertFalse(d["completion"]["registrable"])
            self.assertIsNone(d["completion"]["finalDeathBinding"])

    def test_open_holds(self):
        by = {json.loads(p.read_text("utf-8"))["cfc"]: json.loads(p.read_text("utf-8")) for p in FILES.glob("*.json")}
        self.assertEqual(by[8]["completion"]["status"], "OPEN")
        self.assertIsNone(by[8]["finalBoss"]["bnpcBase"])
        self.assertEqual(by[15]["completion"]["status"], "OPEN")

    def negative(self, mutate):
        tmp = Path(tempfile.mkdtemp())
        try:
            for sub in ("duties/e27-1", "duties/result-contracts"):
                shutil.copytree(ROOT / "data/original-client" / sub, tmp / "data/original-client" / sub)
            (tmp / "data/original-client/spawns/encounters").mkdir(parents=True)
            for n in (1040, 1041, 1042, 1043, 1046, 1047):
                shutil.copy(ROOT / f"data/original-client/spawns/encounters/{n}.json", tmp / f"data/original-client/spawns/encounters/{n}.json")
            target = tmp / "data/original-client/duties/e27-1/6.json"
            d = json.loads(target.read_text("utf-8"))
            mutate(d)
            target.write_text(json.dumps(d, ensure_ascii=False), "utf-8")
            return checker.check(tmp, checker.TABLES)[1]
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_wrong_display_name_rejected(self):
        issues = self.negative(lambda d: d["finalBoss"].update(displayName="阿芒迪娜夫人"))
        self.assertTrue(any(i["field"] == "displayName" for i in issues))

    def test_wrong_duty_name_rejected(self):
        issues = self.negative(lambda d: d["duty"].update(tcName="名門府邸靜語庄園"))
        self.assertTrue(any(i["field"] == "duty.tcName" for i in issues))

    def test_wrong_quest_name_rejected(self):
        issues = self.negative(lambda d: d["entryRequirements"]["msqQuest"].update(tcName="達爾坦庫爾家的悲劇X"))
        self.assertTrue(any(i["field"] == "entryRequirements.msqQuest.tcName" for i in issues))

    def test_helper_base_rejected(self):
        issues = self.negative(lambda d: d["finalBoss"].update(bnpcBase=434))
        self.assertTrue(any(i["field"] == "bnpcBase" for i in issues))

    def test_registered_rejected(self):
        issues = self.negative(lambda d: d.update(registered=True))
        self.assertTrue(any(i["field"] == "registered" for i in issues))


if __name__ == "__main__":
    unittest.main()
