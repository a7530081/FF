"""Tests for the doh-LTW lane. Run: venv python -I -B -X utf8 -m unittest discover -s tools/e27-doh-ltw   (or run this file).
Sheet-dependent tests are skipped when the install tables are absent."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402
import check_doh_ltw as K  # noqa: E402

REG = C.REG_DIR / "register.json"


class T(unittest.TestCase):
    def test_item_ref_decoder(self):
        rec = C.quest_record(65673)
        self.assertEqual(C.journal_items(rec)["SEQ_01"], [3784, 3784, 3784])
        self.assertEqual(C.journal_items(C.quest_record(65587))["SEQ_01"], [5280])      # 0x48 0x51 prefix form
        self.assertEqual(C.journal_items(C.quest_record(65599))["SEQ_01"], [3616])      # decimal literal form
        self.assertEqual(C.journal_items(C.quest_record(65602))["SEQ_03"], [5696, 3206])

    def test_served_lists_equal(self):
        rules, front = C.served_capabilities()
        self.assertEqual(rules, front)
        self.assertIn("hand-over", rules)
        self.assertNotIn("emote", rules)

    def test_register_clean(self):
        reg, issues, _ = K.run(REG, False)
        self.assertIsNotNone(reg)
        self.assertEqual(issues, [])
        self.assertEqual(reg["quests"], [])
        self.assertEqual(sorted(d["questId"] for d in reg["defined"]), sorted([65724, 65641, 65745, 65642, 65671, 65599, 65587, 65597, 65600]))
        self.assertEqual(sorted(d["questId"] for d in reg["blocked"]), [65601, 65602, 65672, 65673])

    def test_every_gate_list_has_the_three_core_gates(self):
        reg = json.loads(REG.read_text(encoding="utf-8"))
        for d in reg["defined"]:
            self.assertIn("scene-map-missing", d["gates"])
        for d in reg["defined"]:
            if d["questId"] != 65724:
                self.assertIn("class-12-not-modelled", d["gates"])
                self.assertIn("hand-over-flag-default-off", d["gates"])

    def test_registering_a_gated_quest_is_an_issue(self):
        reg = json.loads(REG.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as td:
            for f in REG.parent.glob("*.json"):
                (Path(td) / f.name).write_bytes(f.read_bytes())
            bad = copy.deepcopy(reg)
            bad["quests"] = [65745]
            (Path(td) / "register.json").write_text(json.dumps(bad, ensure_ascii=False), encoding="utf-8")
            _, issues, _ = K.run(Path(td) / "register.json", False)
            self.assertTrue(any("65745" in i and "registered" in i for i in issues))

    def test_moved_npc_is_an_issue(self):
        with tempfile.TemporaryDirectory() as td:
            for f in REG.parent.glob("*.json"):
                (Path(td) / f.name).write_bytes(f.read_bytes())
            d = json.loads((Path(td) / "65745.json").read_text(encoding="utf-8"))
            d["steps"][0]["targets"][0]["placement"]["position"][0] += 5
            (Path(td) / "65745.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
            _, issues, _ = K.run(Path(td) / "register.json", False)
            self.assertTrue(any("placement" in i for i in issues))

    def test_item_requirements_match_script(self):
        j = json.loads((REG.parent / "65671.json").read_text(encoding="utf-8"))
        self.assertEqual([(i["itemId"], i["name"], i["countFromJournal"]) for i in j["itemRequirements"]], [(5276, "硬革", 12)])
        self.assertEqual(j["tradeScenes"][0]["qty"], 12)    # NpcTrade literal 'RITEM0 x12' (MEASURED)

    @unittest.skipUnless(C.sheets_available(), "install tables not available")
    def test_rebuild_equals_register_and_codex_clean(self):
        reg, issues, notes = K.run(REG, True)
        self.assertEqual(issues, [])
        self.assertEqual(reg["codex"]["diffs"], [])
        self.assertEqual(reg["codex"]["facts"]["codexExtractRaises"], 0)
        self.assertEqual(reg["codex"]["facts"]["ltwRecipes"], 1918)
        self.assertEqual(reg["recipeLevelAboveQuestLevel"][0]["questId"], 65587)

    @unittest.skipUnless(C.sheets_available(), "install tables not available")
    def test_names_are_tc_names(self):
        reg = json.loads(REG.read_text(encoding="utf-8"))
        self.assertEqual(reg["classJob"]["Name"], "皮革師")
        self.assertEqual(reg["craftType"]["name"], "皮革")
        self.assertEqual(reg["classJob"]["DohDolJobIndex"], 4)


if __name__ == "__main__":
    unittest.main()
