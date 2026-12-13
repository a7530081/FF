"""Offline test for E27 c5-sys-fishing data (work/e27/lanes/c5-sys-fishing/STATUS.md).

No packet is replayed: no docs/original-client-*-packets.md describes a fishing packet, so the wire stays OPEN.
What is replayed: the recorded Codex sample rows (work/codex/systems/solo-round1/fishing/sample.json, clue data)
against our sheet-built spots.json, plus refusal cases for the data checker.
  E27_REPO=<repo> python -I -B -X utf8 work/original-client-run/e27_fishing_replay_test.py -v
"""
import copy
import json
import os
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import e27_fishing_data as fd  # noqa: E402

REPO = Path(os.environ.get("E27_REPO", str(HERE.parents[1])))


def load():
    return json.loads(fd.OUT.read_text("utf-8"))


class FishingData(unittest.TestCase):
    def test_file_consistent(self):
        self.assertEqual(fd.check_file(load()), [])

    def test_default_off(self):
        d = load()
        self.assertIs(d["enabled"], False)
        d["enabled"] = True
        self.assertIn("enabled must be false", fd.check_file(d))

    def test_unplaced_rows_excluded(self):
        d = load()
        spots = {s["spot"] for s in d["spots"]}
        self.assertNotIn(0, spots)
        self.assertNotIn(1, spots)  # FishingSpot row 1: TerritoryType 0, PlaceName 0, yet lists 4776/4869/...
        self.assertIn(1, d["unplacedOrEmpty"])

    def test_codex_sample_replay(self):
        p = REPO / "work/codex/systems/solo-round1/fishing/sample.json"
        if not p.exists():
            self.skipTest("codex sample not present")
        sample = json.loads(p.read_text("utf-8"))
        spots = {s["spot"]: s for s in load()["spots"]}
        for ex in sample["examples"]:
            s = spots[ex["id"]]
            self.assertEqual(s["territory"], ex["TerritoryType"])
            self.assertEqual([i for i, _ in s["candidates"]], [ex[f"Item[{k}]"] for k in range(10) if ex[f"Item[{k}]"]])
        # Codex counts 492 rows because its reader drops key 0; the sheet has 493 (MEASURED).
        self.assertEqual(sample["totalRows"] + 1, load()["counts"]["sheetRows"])

    def test_name_mismatch_rejected(self):
        d = load()
        bad = copy.deepcopy(d)
        bad["questFish"][0]["itemName"] = bad["questFish"][0]["itemName"] + "X"
        self.assertTrue(any("items.json" in e for e in fd.check_file(bad)))

    def test_placed_spot_without_candidates_rejected(self):
        bad = copy.deepcopy(load())
        bad["spots"][0]["candidates"] = []
        self.assertTrue(any("without territory/candidates" in e for e in fd.check_file(bad)))

    def test_quest_fish_listed_somewhere(self):
        for qf in load()["questFish"]:
            self.assertTrue(qf["spots"], qf)

    def test_open_items_kept(self):
        self.assertTrue(any(o.startswith("bait-compatibility") for o in load()["open"]))
        self.assertTrue(any(o.startswith("wire:") for o in load()["open"]))

    @unittest.skipUnless((fd.EXD / "FishingSpot.exh").exists(), "TC sheets not present")
    def test_regenerates_from_sheets(self):
        self.assertEqual(fd.dump(fd.build()), fd.OUT.read_text("utf-8"))


if __name__ == "__main__":
    unittest.main()
