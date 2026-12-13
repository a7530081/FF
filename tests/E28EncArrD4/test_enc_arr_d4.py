"""Tests for lane enc-arr-d4. Run from the repo root:
work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tests/E28EncArrD4/test_enc_arr_d4.py
(the module adds tools/e28 to sys.path itself; E28_ROOT / E28_DATA override the repo root and the data folder).
Engineering checks only; nothing here ran in the client."""
import copy
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(os.environ.get("E28_ROOT", Path(__file__).resolve().parents[2])).resolve()
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "e28"))
import check_enc_arr_d4 as C  # noqa: E402
import build_enc_arr_d4 as B  # noqa: E402

DATA = Path(os.environ.get("E28_DATA", ROOT / "data/original-client/encounters/e28-arr-d4"))


class EncArrD4(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx = C.Ctx(ROOT)
        cls.docs = {c: B.jload(DATA / ("%d.json" % c)) for c in C.CFCS}

    def test_current_data_passes(self):
        iss, _ = C.check_all(self.ctx, DATA)
        self.assertEqual(iss, [])

    def test_default_off(self):
        for c, d in self.docs.items():
            self.assertIs(d["registered"], False)
            self.assertIs(d["enabled"], False)
            self.assertEqual(d["clear"]["trigger"], "OPEN")
            self.assertIsNone(d["clear"]["finalDeathBinding"])

    def test_every_mutation_is_caught(self):
        for name, fn in C.mutations(self.docs):
            d2 = copy.deepcopy(self.docs)
            fn(d2)
            got, _ = C.check_all(self.ctx, DATA, d2)
            self.assertTrue(got, name)

    def test_open_items_stay_open(self):
        for d in self.docs.values():
            self.assertEqual(d["coffers"]["pools"], "OPEN")
            for b in d["bosses"]:
                self.assertEqual(b["hp"]["status"], "OPEN")
                self.assertTrue(b["fallback"]["label"].startswith("改編"))

    def test_timelines_only_where_a_source_exists(self):
        got = {c: sum(len(b["timeline"]) for b in d["bosses"]) for c, d in self.docs.items()}
        for c in (60,):
            self.assertGreater(got[c], 0)
        for c in set(got) - {60}:
            self.assertEqual(got[c], 0, c)

    def test_credit_bases(self):
        want = {15: [14538, 14541, 14542], 16: [14450, 14451, 14453], 27: [3335, 14711, 14713], 32: [14631, 3688, 14634],
                59: [209], 60: [247], 61: [242], 77: [2987], 830: [14592]}
        for c, d in self.docs.items():
            self.assertEqual([x["bnpcBase"] for b in d["bosses"] for x in b["creditBases"]], want[c])


if __name__ == "__main__":
    unittest.main()
