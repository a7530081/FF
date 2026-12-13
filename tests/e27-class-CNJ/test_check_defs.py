"""Tests for tools/e27-class-CNJ/check_defs.py. Static: reads repo data, copies a small subset into a temp dir for the negative cases.
python -I -B -X utf8 tests/e27-class-CNJ/test_check_defs.py [--repo <root>]   (writes nothing in the repo)"""
import copy
import importlib.util
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if "--repo" in sys.argv:
    i = sys.argv.index("--repo")
    REPO = Path(sys.argv[i + 1]).resolve()
    del sys.argv[i:i + 2]
spec = importlib.util.spec_from_file_location("check_defs", REPO / "tools/e27-class-CNJ/check_defs.py")
cd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cd)
DIR = cd.DIR
NEEDED = [DIR, "data/original-client/quests/class-CNJ-WHM.json", "work/original-client-run/event_flow.py", "src/Reimagined.Runs/ClientQuests.cs"] + \
         [f"data/original-client/spawns/{t}.json" for t in (148, 152, 153, 154)]


class T(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="e27cnj-"))
        for rel in NEEDED:
            src, dst = REPO / rel, self.tmp / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(src, dst) if src.is_dir() else shutil.copyfile(src, dst)
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def edit(self, name, fn):
        p = self.tmp / DIR / name
        d = json.loads(p.read_text("utf-8"))
        fn(d)
        p.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", "utf-8")

    def issues(self):
        return [i["issue"] for i in cd.check(self.tmp)[0]]

    def kill(self, d, seq):
        return next(k for s in d["steps"] if s["seq"] == seq for k in s["kills"])

    def test_baseline_clean_and_complete(self):
        iss, rows = cd.check(self.tmp)
        self.assertEqual(iss, [])
        self.assertEqual(len(rows), 10)
        self.assertTrue(all(r["availability"] == "event-spawn-required" and r["legacyTwinNameOk"] for r in rows))
        reg = json.loads((self.tmp / DIR / "register.json").read_text("utf-8"))
        self.assertEqual(reg["register"], [])
        self.assertEqual({h["questId"] for h in reg["held"]}, {65584, 65627, 65683, 65628, 65629, 65976, 65977, 66615})

    def test_no_record_is_open_and_none_needs_only_served_caps(self):
        py, net = cd.served_caps(self.tmp)
        self.assertEqual(py, net)
        for p in (self.tmp / DIR).glob("[0-9]*.json"):
            d = json.loads(p.read_text("utf-8"))
            self.assertEqual(d["status"], "held")
            self.assertFalse(d["registrable"])
            self.assertTrue(set(d["capabilities"]) - py, p.name)

    def test_wrong_kill_name(self):
        self.edit("65584.json", lambda d: self.kill(d, 2).update(name="污濁的風元精"))
        self.assertTrue(any("kill name" in i for i in self.issues()))

    def test_wrong_npc_name(self):
        def f(d):
            d["steps"][1]["targetEnpc"][0]["name"] = "諾拉內爾X"
        self.edit("65584.json", f)
        self.assertTrue(any("NPC 1000764 name" in i for i in self.issues()))

    def test_moved_kill_placement(self):
        def f(d):
            self.kill(d, 2)["eventEnemy"]["placement"]["position"][0] += 5.0
        self.edit("65584.json", f)
        self.assertTrue(any("placement differs" in i for i in self.issues()))

    def test_moved_npc_placement(self):
        def f(d):
            d["issuer"]["position"][0] += 1.0
        self.edit("65628.json", f)
        self.assertTrue(any("NPC 1000692 placement" in i for i in self.issues()))

    def test_65977_reuse_of_first_row_is_caught(self):
        # the class file binds all three kill steps to row 3876178; the checker must reject that (Lua spawns 3876179 at seq 3)
        def f(d):
            k = self.kill(d, 3)
            first = self.kill(d, 1)
            k["eventEnemy"] = copy.deepcopy(first["eventEnemy"])
        self.edit("65977.json", f)
        iss = self.issues()
        self.assertTrue(any("do not spawn Level row 3876178" in i for i in iss), iss)
        self.assertTrue(any("m from the nearest EObj" in i for i in iss), iss)

    def test_spawn_row_missing_in_dataset(self):
        p = self.tmp / "data/original-client/spawns/154.json"
        d = json.loads(p.read_text("utf-8"))
        d["separate"]["levelSheet"] = [r for r in d["separate"]["levelSheet"] if r["levelRowId"] != 2320919]
        p.write_text(json.dumps(d, ensure_ascii=False), "utf-8")
        self.assertTrue(any("levelSheet rows for 2320919" in i for i in self.issues()))

    def test_legacy_twin_name_mismatch(self):
        p = self.tmp / "data/original-client/spawns/152.json"
        d = json.loads(p.read_text("utf-8"))
        for r in d["separate"]["levelSheet"]:
            if r["levelRowId"] == 3799227:
                r["legacyTwin"]["bnpcNameId"] = 56
        p.write_text(json.dumps(d, ensure_ascii=False), "utf-8")
        self.assertTrue(any("legacy twin of row 3799227" in i for i in self.issues()))

    def test_open_entry_with_unserved_capability(self):
        def f(d):
            d["status"] = "open"
            d["registrable"] = True
        self.edit("65584.json", f)
        self.assertTrue(any("record is open" in i for i in self.issues()))
        def g(d):
            d["register"].append(d["held"].pop(0))
        self.edit("register.json", g)
        self.assertTrue(any("open entry has unserved capability" in i for i in self.issues()))

    def test_capability_dropped_is_caught(self):
        def f(d):
            d["capabilities"] = [c for c in d["capabilities"] if c != "eobj-interact"]
            d["missingCapabilities"] = [c for c in d["missingCapabilities"] if c != "eobj-interact"]
        self.edit("65584.json", f)
        self.assertTrue(any("lack ['eobj-interact']" in i for i in self.issues()))

    def test_eobj_territory_or_row_wrong(self):
        def f(d):
            d["steps"][2]["targetEobj"][0]["levelRow"] = 3766546
        self.edit("65584.json", f)
        self.assertTrue(any("no Level row in the snapshot" in i for i in self.issues()))

    def test_served_literal_drift(self):
        p = self.tmp / "work/original-client-run/event_flow.py"
        original = p.read_text("utf-8")
        marker = "SUPPORTED_CAPABILITIES = {"
        self.assertEqual(original.count(marker), 1)
        p.write_text(original.replace(marker, marker + "'eobj-interact', ", 1), "utf-8")
        iss = self.issues()
        self.assertTrue(any("served capability literals differ" in i for i in iss), iss)


if __name__ == "__main__":
    unittest.main(verbosity=1)
