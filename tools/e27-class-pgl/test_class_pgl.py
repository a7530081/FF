"""Tests for the E27 class-PGL blocker definitions. Run: py -I -B -X utf8 tools/e27-class-pgl/test_class_pgl.py [--repo ROOT] [--defs DIR]
Pure data checks: nothing was run in the client or the server."""
import copy, json, sys, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_class_pgl as B
import check_class_pgl as C

REPO = Path(sys.argv[sys.argv.index("--repo") + 1]) if "--repo" in sys.argv else HERE.parents[1]
if "--repo" in sys.argv:
    i = sys.argv.index("--repo"); del sys.argv[i:i + 2]
DEFS = REPO / "data/original-client/quests/e27-class-PGL"
if "--defs" in sys.argv:    # definitions living elsewhere (e.g. a scratch copy before the patch is applied)
    i = sys.argv.index("--defs"); DEFS = Path(sys.argv[i + 1]); del sys.argv[i:i + 2]
TABLES = B.TABLES if B.TABLES.exists() else None


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cx = C.Ctx(REPO, TABLES)
        cls.defs = {int(p.stem): B.jload(p) for p in DEFS.glob("[0-9]*.json")}

    def issues(self, qid, mut):
        d = copy.deepcopy(self.defs[qid]); mut(d)
        return C.check_def(d, self.cx)

    def test_clean(self):
        self.assertEqual(C.run(REPO, DEFS, TABLES), [])

    def test_seven_quests_nothing_registrable(self):
        self.assertEqual(sorted(self.defs), sorted(B.QUESTS))
        reg = B.jload(DEFS / "register.json")
        self.assertEqual(reg["register"], [])
        self.assertEqual(self.cx.served, B.SERVED)
        self.assertEqual([q for q, d in self.defs.items() if not d["capabilitiesMissing"]], [66103])
        self.assertEqual([b["questBattleId"] for b in self.defs[66103]["questBattles"]], [33, 34])
        self.assertTrue(all(not d["registrable"] and d["blockers"] for d in self.defs.values()))

    def test_generator_matches_files(self):
        if TABLES is None:
            self.skipTest("TC sheets absent")
        built = B.build(REPO, TABLES)
        for q, d in built.items():
            self.assertEqual(json.loads(json.dumps(d, ensure_ascii=False)), self.defs[q], q)

    def test_event_enemy_bindings(self):
        k = {(q, s["seq"], x["bnpcBaseId"]): x for q, d in self.defs.items() for s in d["steps"] for x in s["kills"]}
        self.assertEqual(k[(66090, 3, 131)]["name"], "土元精")
        self.assertEqual({k[(66098, 2, b)]["name"] for b in (57, 136)}, {"黃蜂雲"})
        self.assertEqual(k[(66098, 2, 139)]["name"], "毒水蜥")
        self.assertEqual(k[(66094, 1, 26)]["name"], "毒蟾蜍")
        self.assertEqual(k[(66103, 2, 357)]["name"], "沙蠕蟲")
        self.assertIsNone(k[(66091, 3, 771)]["bnpcNameId"])     # base 771 alone is ambiguous
        self.assertEqual(len(k[(66091, 3, 771)]["nameCandidates"]), 3)

    # negatives: each mutation must be reported
    def test_wrong_bnpc_name_fails(self):
        def m(d): d["steps"][3]["kills"][0]["name"] = "土元素精"
        self.assertTrue(any("土元素精" in i for i in self.issues(66090, m)))

    def test_wrong_bnpc_name_id_fails(self):
        def m(d): d["steps"][1]["kills"][0]["bnpcNameId"] = 217
        self.assertTrue(self.issues(66094, m))

    def test_wrong_level_row_fails(self):
        def m(d): d["steps"][3]["kills"][0]["conditionValues"][0] = 4068747
        self.assertTrue(self.issues(66090, m))

    def test_name_picked_from_base_only_fails(self):
        def m(d): k = d["steps"][3]["kills"][0]; k["bnpcNameId"] = 266; k["name"] = "盧恩族護甲手"
        self.assertTrue(any("ConditionType 0" in i for i in self.issues(66091, m)))

    def test_moved_npc_fails(self):
        def m(d): d["steps"][0]["targets"][0]["position"] = [0.0, 0.0, 0.0]
        self.assertTrue(any("placement" in i for i in self.issues(66103, m)))

    def test_renamed_npc_fails(self):
        def m(d): d["steps"][1]["targets"][0]["name"] = "哈蒙 "
        self.assertTrue(self.issues(66103, m))

    def test_spawn_label_fails(self):
        def m(d): d["steps"][2]["kills"][0]["spawn"][0]["tier"] = "client_layout"
        self.assertTrue(any("legacy_layout_candidate" in i for i in self.issues(66103, m)))

    def test_hidden_capability_fails(self):
        def m(d): d["capabilitiesMissing"] = []
        self.assertTrue(any("capabilitiesMissing" in i for i in self.issues(66094, m)))
        self.assertTrue(any("blockers" in i for i in self.issues(66103, lambda d: d.update(blockers=[]))))

    def test_registrable_fails(self):
        def m(d): d["registrable"] = True
        self.assertTrue(self.issues(66103, m))

    def test_register_with_blocked_quest_fails(self):
        reg = copy.deepcopy(B.jload(DEFS / "register.json")); reg["register"] = [66103]
        self.assertTrue(any("66103" in i for i in C.check_register(reg, self.defs, self.cx)))

    def test_playable_listing_flag(self):
        d = copy.deepcopy(self.defs); d[66094]["inPlayableJson"] = False
        self.assertTrue(any("66094" in i for i in C.check_register(B.jload(DEFS / "register.json"), d, self.cx)))


if __name__ == "__main__":
    unittest.main(verbosity=1)
