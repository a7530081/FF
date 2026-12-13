"""Plain unittest for check_gap_order_1.py.  Usage: python test_check_gap_order_1.py   (E27_ROOT=<repo root> to override)"""
import os, sys, unittest
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_gap_order_1 as C

ROOT = Path(os.environ.get("E27_ROOT", HERE.parents[3]))


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cx = C.Ctx(ROOT)

    def test_register_is_fresh(self):
        errs, _ = C.check(self.cx, use_sheets=False)
        self.assertEqual(errs, [])

    def test_66236_pinned(self):
        a = C.analyse(self.cx, 66236)
        self.assertEqual([(r["seq"], r["headScene"], r["verdict"]) for r in a["rows"]], [(1, 3, "pinned"), (2, 4, "pinned"), (2, 5, "pinned")])

    def test_65965_pinned(self):
        a = C.analyse(self.cx, 65965)
        self.assertEqual([(r["headScene"], r["verdict"]) for r in a["rows"]], [(6, "pinned")])

    def test_key_violation_is_flagged(self):
        self.assertIn(1006554, C.analyse(self.cx, 66540)["keyInconsistentActors"])

    def test_corrections_need_reference(self):
        for qid in C.ANALYSED:
            for r in C.analyse(self.cx, qid)["rows"]:
                if r["verdict"] == "corrected":
                    self.assertTrue(r["sapphire"] and r["headScene"] not in r["sapphire"])

    def test_definitions_disabled(self):
        for p in HERE.glob("[0-9]*.json"):
            self.assertIs(C.jload(p)["enabled"], False)


if __name__ == "__main__":
    unittest.main()
