"""Tests for data/original-client/e27-open-guildhest (stdlib unittest; no game, no server).

  work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tests/E27OpenGuildhest/test_open_guildhest.py
Set REPO_ROOT to the repo when running from a scratch copy. Tests marked sheet need the installed TC tables and skip without them.
"""
import copy
import os
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
REPO = Path(os.environ.get("REPO_ROOT") or HERE.parents[2])
DATA = Path(os.environ.get("E27_GH_DATA") or REPO / "data/original-client/e27-open-guildhest")
os.environ.setdefault("REPO_ROOT", str(REPO))
sys.path.insert(0, str(DATA))
import check_open_guildhest as K  # noqa: E402
import _common as C  # noqa: E402


class T(unittest.TestCase):
    def setUp(self):
        self.d = [copy.deepcopy(x) for x in K.load(DATA)]

    def run_check(self):
        return K.check(*self.d, repo=REPO)

    def test_current_data_has_no_issue(self):
        issues, _ = self.run_check()
        self.assertEqual(issues, [])

    def test_counts(self):
        self.assertEqual((len(self.d[0]["guildhests"]), len(self.d[1]["officers"]), len(self.d[2]["quests"])), (14, 10, 3))

    def test_register_inert(self):
        reg = self.d[3]
        self.assertFalse(reg["enabled"])
        self.assertEqual((reg["quests"], reg["duties"], reg["capabilities"]), ([], [], []))

    def test_register_nonempty_is_rejected(self):
        self.d[3]["register"].append(42)
        self.assertTrue(self.run_check()[0])

    def test_capability_drift_is_rejected(self):
        self.d[3]["servedCapabilitiesAtBuild"].remove("quest-battle")
        self.assertTrue(any("capability mismatch" in msg for msg in self.run_check()[0]))

    def test_gate_removal_is_rejected(self):
        self.d[3]["blocked"].pop()
        self.assertTrue(self.run_check()[0])

    def test_register_enabled_is_rejected(self):
        self.d[3]["enabled"] = True
        self.assertTrue(any("enabled:false" in i for i in self.run_check()[0]))

    def test_open_duty_is_rejected(self):
        self.d[0]["guildhests"][3]["closed"] = False
        self.assertTrue(any("closed" in i for i in self.run_check()[0]))

    def test_row_link_keyword_is_enforced(self):
        self.d[0]["guildhests"][0]["guildOrder"]["description"] = "x"
        self.d[0]["guildhests"][0]["guildOrder"]["hint1"] = "x"
        self.d[0]["guildhests"][0]["guildOrder"]["hint2"] = "x"
        self.d[0]["guildhests"][0]["guildOrder"]["objective"] = "x"
        self.assertTrue(any("keyword" in i for i in self.run_check()[0]))

    def test_wrong_officer_is_rejected(self):
        self.d[0]["guildhests"][0]["guildOrder"]["officerEnpcBase"] = 1004742
        self.assertTrue(any("captain" in i for i in self.run_check()[0]))

    def test_partial_unlock_on_later_duty_is_rejected(self):
        self.d[0]["guildhests"][1]["unlockedByRewardOfQuests"] = [65594]
        self.assertTrue(any("unlockedByRewardOfQuests" in i for i in self.run_check()[0]))

    def test_unlock_reward_moved_is_rejected(self):
        self.d[0]["guildhests"][1]["unlockedByRewardOfQuests"] = [65594, 65595, 65596]
        self.assertTrue(any("unlockedByRewardOfQuests" in i for i in self.run_check()[0]))

    def test_placement_claim_is_checked_against_disk(self):
        self.d[0]["guildhests"][0]["placementData"]["npcs"] = True
        self.assertTrue(any("does not exist" in i for i in self.run_check()[0]))

    def test_registerable_quest_is_rejected(self):
        self.d[2]["quests"][0]["registerable"] = True
        self.assertTrue(any("registerable" in i for i in self.run_check()[0]))

    def test_rebuild_matches_files_sheet(self):
        if not C.EXD.exists():
            self.skipTest("installed TC tables not available")
        import build_guildhest_tables as B
        issues, _ = K.check(*self.d, repo=REPO, sheet_rebuild=B.build)
        self.assertEqual(issues, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
