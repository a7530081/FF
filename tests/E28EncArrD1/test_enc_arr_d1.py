"""Tests for tools/e28/check_enc_arr_d1.py. Run from the repo root (or pass E28_ROOT / E28_DATA):
  work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tests/E28EncArrD1/test_enc_arr_d1.py
"""
import copy
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(os.environ.get("E28_ROOT", str(Path(__file__).resolve().parents[2])))
DATA = Path(os.environ.get("E28_DATA", str(ROOT / "data/original-client/encounters/e28-arr-d1")))
sys.path.insert(0, os.environ.get("E28_TOOLS", str(ROOT / "tools/e28")))
import check_enc_arr_d1 as chk  # noqa: E402

EXD = Path(os.environ.get("E27_EXD", (Path(__file__).resolve().parents[2].parent / "FINAL FANTASY XIV TC/素材提取/named_tables/exd")))
SCHEMA = Path(os.environ.get("E28_ACTION_SCHEMA", str(ROOT / "state/test-work/story-schemas")))


class T(unittest.TestCase):
    def run_on(self, mutate=None):
        tmp = Path(tempfile.mkdtemp())
        try:
            shutil.copytree(DATA, tmp / "d")
            if mutate:
                mutate(tmp / "d")
            return chk.check(ROOT, tmp / "d", EXD, SCHEMA)[0]
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def edit(self, fname, fn):
        def m(d):
            p = d / fname
            j = json.loads(p.read_text("utf-8"))
            fn(j)
            p.write_text(json.dumps(j, ensure_ascii=False), "utf-8")
        return m

    def test_clean(self):
        self.assertEqual(self.run_on(), [])

    def test_four_files_nine_bosses(self):
        idx = json.loads((DATA / "index.json").read_text("utf-8"))
        self.assertEqual(sorted(f["cfc"] for f in idx["files"]), [2, 3, 4, 56])
        self.assertEqual(sum(len(f["bosses"]) for f in idx["files"]), 9)
        self.assertFalse(idx["registered"])

    def test_boss_name_changed(self):
        out = self.run_on(self.edit("cfc4-sastasha.json", lambda j: j["bosses"][0].__setitem__("tcName", "Chopper")))
        self.assertTrue(any("name" in i for i in out))

    def test_switch_on(self):
        out = self.run_on(self.edit("cfc2-tam-tara.json", lambda j: j["switches"].__setitem__("enabled", True)))
        self.assertTrue(any("switches" in i for i in out))

    def test_helper_credited(self):
        def f(j):
            b = j["bosses"][0]
            b["creditBases"] = b["creditBases"] + [int(next(iter(b["helperBases"])))]
        out = self.run_on(self.edit("cfc56-ifrit.json", f))
        self.assertTrue(any("helper" in i or "480" in i for i in out))

    def test_action_cast_changed(self):
        out = self.run_on(self.edit("cfc4-sastasha.json", lambda j: j["bosses"][2]["abilities"][0].__setitem__("castSec", 9.9)))
        self.assertTrue(any("Action sheet" in i for i in out))

    def test_member_moved(self):
        def f(j):
            j["trashPacks"][0]["members"][0]["position"][0] += 1
        out = self.run_on(self.edit("cfc3-copperbell.json", f))
        self.assertTrue(any("spawn dataset" in i for i in out))

    def test_hp_invented(self):
        out = self.run_on(self.edit("cfc2-tam-tara.json", lambda j: j["bosses"][1]["hp"].__setitem__("value", 9999)))
        self.assertTrue(any("hp" in i for i in out))

    def test_ifrit_timeline_action_checked(self):
        def f(j):
            e = next(x for x in j["bosses"][0]["timeline"]["entries"] if x["actionIds"])
            e["actionIds"] = [1]
        out = self.run_on(self.edit("cfc56-ifrit.json", f))
        self.assertTrue(out)


if __name__ == "__main__":
    unittest.main()
