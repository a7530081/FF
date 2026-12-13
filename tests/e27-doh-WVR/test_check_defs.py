"""Unit tests for tools/e27-doh-WVR/check_defs.py. Run: python -I -B -X utf8 -m unittest discover -s tests/e27-doh-WVR (from the repo root).
Reads only data/original-client/quests/e27-doh-WVR (snapshot); no TC install, no repo literals except the temp ones the drift test writes."""
import copy
import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("check_defs", ROOT / "tools/e27-doh-WVR/check_defs.py")
cd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cd)
BASE = cd.load(ROOT)


def fresh():
    return copy.deepcopy(BASE)


def has(issues, text):
    return any(text in i for i in issues)


class Baseline(unittest.TestCase):
    def test_clean(self):
        issues, _ = cd.check(fresh())
        self.assertEqual(issues, [])

    def test_counts(self):
        d = fresh()
        self.assertEqual(sorted(d["records"]), sorted(cd.QUESTS))
        self.assertEqual([e["questId"] for e in d["register"]["register"]], [65725, 66070])
        self.assertEqual(len(d["register"]["held"]), 11)


class Negative(unittest.TestCase):
    def test_wrong_qty(self):
        d = fresh()
        d["records"][66125]["itemRequirements"]["items"][0]["qty"] = 1
        self.assertTrue(has(cd.check(d)[0], "qty"))

    def test_wrong_hq(self):
        d = fresh()
        d["records"][66187]["itemRequirements"]["items"][0]["hqRequired"] = False
        self.assertTrue(has(cd.check(d)[0], "hqRequired"))

    def test_wrong_item_name(self):
        d = fresh()
        d["records"][66071]["itemRequirements"]["items"][0]["name"] = "草绳"
        self.assertTrue(has(cd.check(d)[0], "name"))

    def test_wrong_npc_name(self):
        d = fresh()
        d["records"][66123]["issuer"]["name"] = "雷多倫特"
        self.assertTrue(has(cd.check(d)[0], "ENpcResident"))

    def test_wrong_quest_name(self):
        d = fresh()
        d["records"][66190]["name"] = "戀愛戰士的戰鬥衣"
        self.assertTrue(has(cd.check(d)[0], "name/nativeId"))

    def test_wrong_issuer_level_row(self):
        d = fresh()
        d["records"][66126]["issuer"]["levelRow"] = 1
        self.assertTrue(has(cd.check(d)[0], "IssuerLocation"))

    def test_recipe_material_missing(self):
        d = fresh()
        rid = next(iter(d["snap"]["recipes"]))
        d["snap"]["recipes"][rid]["materials"].append({"item": 999999, "name": "x", "qty": 1})
        self.assertTrue(has(cd.check(d)[0], "not in item table"))

    def test_recipe_wrong_result(self):
        d = fresh()
        d["snap"]["recipes"]["464"]["result"] = 1
        self.assertTrue(has(cd.check(d)[0], "does not produce"))

    def test_held_registered(self):
        d = fresh()
        d["register"]["register"].append(d["records"][66071])
        self.assertTrue(has(cd.check(d)[0], "register ids"))

    def test_held_becomes_served_only(self):
        d = fresh()
        d["records"][66071]["capabilitiesNeeded"] = ["hand-over"]
        issues = cd.check(d)[0]
        self.assertTrue(has(issues, "all served") or has(issues, "needs no unserved"))

    def test_register_unserved_capability(self):
        d = fresh()
        d["register"]["register"][1]["capabilities"] = ["eobj-interact"]
        self.assertTrue(has(cd.check(d)[0], "unserved capability"))

    def test_missing_blocker(self):
        d = fresh()
        d["records"][66128]["blockers"] = [b for b in d["records"][66128]["blockers"] if b["id"] != "hq-output"]
        self.assertTrue(has(cd.check(d)[0], "hq-output"))

    def test_melded_lost(self):
        d = fresh()
        d["records"][66127]["itemRequirements"]["meldedItemRequired"]["value"] = False
        self.assertTrue(has(cd.check(d)[0], "melded"))

    def test_territory1_point_counted(self):
        d = fresh()
        leaf = next(v for v in d["snap"]["leaves"].values() if v.get("gather") and v["gather"][0]["plainPoints"])
        leaf["gather"][0]["plainPoints"][0]["territory"] = 1
        self.assertTrue(has(cd.check(d)[0], "territory 1"))

    def test_npc_missing_in_npc_file(self):
        d = fresh()
        v = next(iter(d["records"][66126]["npcPresence"].values()))
        v["npcFile"] = [{"territory": 131, "inNpcFile": False}]
        self.assertTrue(has(cd.check(d)[0], "event-npc"))

    def test_codex_sample_mismatch(self):
        d = fresh()
        d["snap"]["codexCheck"]["craftingSample"]["mismatchVsSheet"] = [1]
        self.assertTrue(has(cd.check(d)[0], "codex sample"))

    def test_scene_file_missing_scene(self):
        d = fresh()
        d["scenes"][66070]["interactions"][1]["scenes"][0]["scene"] = 9
        self.assertTrue(has(cd.check(d)[0], "not in scene file"))

    def test_drift(self):
        d = fresh()
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            (t / "work/original-client-run").mkdir(parents=True)
            (t / "src/Reimagined.Runs").mkdir(parents=True)
            (t / "work/original-client-run/event_flow.py").write_text("SUPPORTED_CAPABILITIES = {'guild-join', 'scene-zone-move', 'hand-over', 'cutscene', 'event-abort-cleanup', 'quest-battle', 'quest-var-sync', 'emote'}\n", encoding="utf8")
            (t / "src/Reimagined.Runs/ClientQuests.cs").write_text('FrontServedCapabilities = new HashSet<string>(StringComparer.Ordinal) { "guild-join", "scene-zone-move", "hand-over", "cutscene", "event-abort-cleanup", "quest-battle", "quest-var-sync" };\n', encoding="utf8")
            issues, _ = cd.check(d, t)
        self.assertTrue(has(issues, "drift"))

    def test_no_drift_when_equal(self):
        d = fresh()
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            (t / "work/original-client-run").mkdir(parents=True)
            (t / "work/original-client-run/event_flow.py").write_text("SUPPORTED_CAPABILITIES = {'guild-join', 'scene-zone-move', 'hand-over', 'cutscene', 'event-abort-cleanup', 'quest-battle', 'quest-var-sync'}\n", encoding="utf8")
            issues, _ = cd.check(d, t)
        self.assertFalse(has(issues, "drift"))


if __name__ == "__main__":
    unittest.main()
