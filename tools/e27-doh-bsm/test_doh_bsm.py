"""Tests of the doh-BSM lane. Run: python -I -B -X utf8 -m unittest test_doh_bsm   (from tools/e27-doh-bsm, or run this file).
E27_BSM_ROOT = repo root (default: the checkout this file is in), E27_BSM_DATA = the e27-doh-BSM folder (default: data/original-client/quests/e27-doh-BSM).
Sheet tests are skipped when the install tables are not present."""
import copy
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import doh_bsm_common as C  # noqa: E402
import build_doh_bsm as B  # noqa: E402
import check_doh_bsm as K  # noqa: E402

SHEETS = C.have_sheets()


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.data = self.tmp / "e27-doh-BSM"
        shutil.copytree(C.OUTDIR, self.data)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def edit(self, name, fn):
        p = self.data / name
        d = json.loads(p.read_text(encoding="utf-8"))
        fn(d)
        p.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")

    def issues(self, sheets=False):
        return K.check(self.data, sheets and SHEETS)[0]


class Clean(Base):
    def test_no_sheet_clean(self):
        self.assertEqual(self.issues(False), [])

    @unittest.skipUnless(SHEETS, "install tables not present")
    def test_sheet_clean(self):
        self.assertEqual(self.issues(True), [])

    def test_inert_and_empty_register(self):
        reg = json.loads((self.data / "register.json").read_text(encoding="utf-8"))
        self.assertEqual(reg["register"], [])
        self.assertTrue(reg["servedCapabilities"]["equal"])
        for n in [C.JOIN] + C.CHAIN:
            e = json.loads((self.data / ("%d.json" % n)).read_text(encoding="utf-8"))["e27"]
            self.assertFalse(e["enabled"] or e["registered"] or e["live"])

    def test_register_partition(self):
        reg = json.loads((self.data / "register.json").read_text(encoding="utf-8"))
        ids = [e["questId"] for k in ("eligibleIfIntegratorAccepts", "heldRealItemHandOver", "blocked") for e in reg[k]]
        self.assertEqual(sorted(ids), sorted([C.JOIN] + C.CHAIN + [67543]))
        self.assertEqual([e["questId"] for e in reg["eligibleIfIntegratorAccepts"]], [65721, 65827])
        self.assertEqual([e["questId"] for e in reg["blocked"]], [65834, 65838, 67543])


class LuaDecode(unittest.TestCase):
    def test_forms(self):
        t = {q: B.lua_trades(q, None) for q in C.CHAIN}
        self.assertEqual(t[65828][0]["slots"][0]["itemId"], 5056)
        self.assertEqual([s["itemId"] for s in t[65829][0]["slots"]], [2341, 2341, 2341])
        self.assertEqual(t[65830][0]["form"], "NpcTrade(mode,nil,nil,item,count,hq)")
        self.assertEqual((t[65830][0]["slots"][0]["itemId"], t[65830][0]["slots"][0]["count"]), (5091, 12))
        self.assertEqual(sorted(s["itemId"] for s in t[65831][0]["slots"]), [1605, 1753])
        self.assertEqual((t[65831][0]["seq"], t[65831][0]["enpcBaseId"]), (255, 1001005))
        self.assertEqual([x["seq"] for x in t[65837]], [2, 255])
        self.assertEqual(t[65838][0]["slots"][0]["materiaArgs"][:2], [16, 2])
        self.assertTrue(all(s["hqRequired"] for q in (65833, 65835, 65836, 65837, 65838) for tr in t[q] for s in tr["slots"]))
        self.assertFalse(any(s["hqRequired"] for q in (65828, 65829, 65830, 65831, 65832) for tr in t[q] for s in tr["slots"]))
        self.assertEqual(t[65832][0]["filters"]["RITEM0"]["tail"][-1], 1)

    def test_served_lists_equal(self):
        a, b = B.served_capabilities()
        self.assertEqual(a, b)
        self.assertIn("hand-over", a)


class Tamper(Base):
    def test_unserved_capability_on_eligible(self):
        self.edit("65827.json", lambda d: d.__setitem__("capabilities", ["eobj-interact"]))
        self.assertTrue(any("not all served" in i for i in self.issues()))

    def test_registered_flag(self):
        self.edit("65827.json", lambda d: d["e27"].__setitem__("registered", True))
        self.assertTrue(any("flags must all be false" in i for i in self.issues()))

    def test_register_not_empty(self):
        self.edit("register.json", lambda d: d.__setitem__("register", [{"questId": 65828}]))
        self.assertTrue(any("must be empty" in i for i in self.issues()))

    def test_count_tamper(self):
        self.edit("65830.json", lambda d: d["e27"]["itemRequirements"][0]["slots"][0].__setitem__("count", 1))
        self.assertTrue(any("fresh Lua decode" in i for i in self.issues()))

    def test_hq_tamper(self):
        self.edit("65833.json", lambda d: d["e27"]["itemRequirements"][0]["slots"][0].__setitem__("hqRequired", False))
        self.assertTrue(any("fresh Lua decode" in i or "contradicts filter" in i for i in self.issues()))

    def test_npc_name_and_position(self):
        def f(d):
            d["steps"][1]["targetEnpc"][0]["name"] = "X"
        self.edit("65831.json", f)
        self.assertTrue(any("npcs file" in i for i in self.issues()))

        def g(d):
            d["issuer"]["position"][0] += 1.0
        self.edit("65828.json", g)
        self.assertTrue(any("position" in i for i in self.issues()))

    def test_missing_quest_file(self):
        (self.data / "65836.json").unlink()
        self.assertTrue(any("quest files" in i for i in self.issues()))

    def test_investigate_without_eobj(self):
        def f(d):
            d["steps"][2]["type"] = "investigate"
        self.edit("65837.json", f)
        self.assertTrue(any("investigate" in i for i in self.issues()))

    @unittest.skipUnless(SHEETS, "install tables not present")
    def test_sheet_item_name(self):
        self.edit("65828.json", lambda d: d["e27"]["itemRequirements"][0]["slots"][0].__setitem__("name", "X"))
        self.assertTrue(any("Item sheet" in i for i in self.issues(True)))

    @unittest.skipUnless(SHEETS, "install tables not present")
    def test_recipe_tamper(self):
        def f(d):
            d["items"]["5056"]["recipes"][0]["materials"][0]["count"] = 9
        self.edit("requirements.json", f)
        self.assertTrue(any("recipes differ" in i for i in self.issues(True)))


@unittest.skipUnless(SHEETS, "install tables not present")
class Codex(unittest.TestCase):
    def test_statuses(self):
        d = json.loads((C.OUTDIR / "codex-compare.json").read_text(encoding="utf-8"))
        by = {c["id"]: c for c in d["checks"]}
        self.assertEqual(by["crafting-sample"]["status"], "ok")
        self.assertEqual(by["gathering-sample"]["status"], "ok")
        self.assertEqual(by["hq-required"]["status"], "mismatch")
        self.assertIn("65833", by["hq-required"]["detail"])
        self.assertEqual(by["gathering-coverage"]["status"], "gap")
        self.assertEqual(by["materia-meld"]["status"], "gap")
        self.assertEqual(d["counts"], {s: sum(1 for c in d["checks"] if c["status"] == s) for s in ("ok", "mismatch", "gap", "open")})


if __name__ == "__main__":
    unittest.main()
