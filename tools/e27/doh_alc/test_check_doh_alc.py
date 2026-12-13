"""unittest for the doh-ALC lane. python -I -B -X utf8 -m unittest discover -s tools/e27/doh_alc  (E27_ROOT = repo with data/story and the sheets)."""
import json, os, shutil, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import alc_lib as L
import build_doh_alc as B
import check_doh_alc as C

ROOT = Path(os.environ.get("E27_ROOT") or L.ROOT_DEFAULT)
DATA = Path(os.environ.get("E27_DATA") or ROOT / C.LAYOUT)


def fails(res):
    return [r["check"] for r in res if not r["ok"]]


class T(unittest.TestCase):
    def copy(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        for f in DATA.glob("*.json"):
            shutil.copy(f, d / f.name)
        return d

    def test_clean_no_sheets(self):
        self.assertEqual(fails(C.run(ROOT, DATA, with_sheets=False)), [])

    def test_clean_with_sheets(self):
        self.assertEqual(fails(C.run(ROOT, DATA, with_sheets=True)), [])

    def test_register_hand_over_quest_is_refused(self):
        d = self.copy()
        r = L.jload(d / "register.json"); r["register"] = [66113]
        (d / "register.json").write_text(json.dumps(r), encoding="utf-8")
        self.assertTrue(any("register 66113" in f for f in fails(C.run(ROOT, d, with_sheets=False))))

    def test_tampered_quantity_fails(self):
        d = self.copy()
        q = L.jload(d / "66116.json"); q["e27"]["itemRequirements"][0]["qty"] = 1
        (d / "66116.json").write_text(json.dumps(q, ensure_ascii=False), encoding="utf-8")
        self.assertTrue(any("66116: itemRequirements" in f for f in fails(C.run(ROOT, d, with_sheets=False))))

    def test_tampered_name_fails(self):
        d = self.copy()
        q = L.jload(d / "66114.json"); q["name"] = "第二法則"
        (d / "66114.json").write_text(json.dumps(q, ensure_ascii=False), encoding="utf-8")
        self.assertTrue(any("66114: name" in f for f in fails(C.run(ROOT, d, with_sheets=False))))

    def test_removing_closed_tag_fails(self):
        d = self.copy()
        q = L.jload(d / "66113.json"); q["capabilities"] = ["hand-over"]
        (d / "66113.json").write_text(json.dumps(q, ensure_ascii=False), encoding="utf-8")
        self.assertTrue(any("closed capability tag" in f for f in fails(C.run(ROOT, d, with_sheets=False))))

    def test_lua_filter_and_quantity(self):
        req = B.build_requirements(ROOT, with_sheets=False)["quests"]
        self.assertEqual([(r["filter"], r["qty"]) for r in req["66116"]["itemRequirements"]], [("NQ_OR_HQ", 12)])
        self.assertEqual([(r["filter"], r["qty"]) for r in req["66184"]["itemRequirements"]], [("HQ", 3)])
        self.assertEqual(req["66186"]["itemRequirements"][0]["positionalExtraArgs"][:2], [25, 2])

    def test_lua_parser_on_synthetic_doc(self):
        doc = {"hooks": {"GetTodoArgs": {"steps": [{"args": [{"expr": "p1:GetNumOfItems(RITEM0, NUM_OF_ITEMS_FILTER_HQ, false, true)"}, 3]}]},
                          "IsQualified": {"steps": [{"args": [], "condition": "p1:GetNumOfItems(RITEM0, NUM_OF_ITEMS_FILTER_HQ, false, true) < 3"}]}}}
        got = L.lua_item_checks(doc)
        self.assertEqual([(g["hook"], g["filter"], g["todoArgsQty"], g["lessThan"]) for g in got], [("GetTodoArgs", "HQ", 3, None), ("IsQualified", "HQ", None, 3)])

    def test_served_sets_agree(self):
        py, cs = C.served_capabilities(ROOT)
        self.assertEqual(py, cs)
        self.assertNotIn(B.NEW_TAG, py)
        self.assertNotIn(B.CLASS_TAG, py)


if __name__ == "__main__":
    unittest.main()
