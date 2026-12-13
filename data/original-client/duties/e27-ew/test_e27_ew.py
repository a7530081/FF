"""Tests for data/original-client/duties/e27-ew (lane c5-ew-duties). Offline: no game, no server.
Run: python -I -B -X utf8 test_e27_ew.py
"""
import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_e27_ew as C  # noqa: E402


class E27Ew(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs, cls.reg = C.load_docs()
        cls.sh = C.sheets()

    def test_current_data_passes(self):
        self.assertEqual(C.check(self.docs, self.reg, self.sh), [])

    def test_default_off(self):
        self.assertFalse(self.reg["enabled"] or self.reg["registered"])
        for d in self.docs.values():
            self.assertFalse(d["registration"]["registered"] or d["registration"]["enabled"] or d["completion"]["enabled"])
            self.assertIsNone(d["completion"]["finalDeathBinding"])

    def test_held_and_open_have_no_file(self):
        files = {d["cfc"] for d in self.docs.values()}
        for h in self.reg["heldOrOpen"] + self.reg["soloBattlesOpen"]:
            self.assertNotIn(h["cfc"], files)

    def test_mutations_detected(self):
        n, missed = C.selftest(self.docs, self.reg, self.sh)
        self.assertEqual(missed, [], n)

    def test_replay_credit_only_final_body_once(self):
        for fn, d in self.docs.items():
            r = d["boss"]["deathCreditRule"]
            t = d["territoryType"]
            s0 = d["completion"]["clearSequence"][0]
            start = {s0["quest"]: s0["atSeq"]}
            ev = [("death", t, x["bnpcNameId"], x["bnpcBase"]) for x in
                  d["boss"]["midBosses"] + d["boss"]["helperBodiesWithBossNames"] + d["boss"]["otherSameNameBodies"]]
            ev.append(("death", t, r["requireNameId"], 9020))                     # same name on the shared helper base
            ev.append(("death", t + 1, r["requireNameId"], r["requireBaseId"]))  # wrong territory
            seq, cr = C.replay(d, ev, start)
            self.assertEqual(cr, [], fn)
            seq, cr = C.replay(d, ev + [("death", t, r["requireNameId"], r["requireBaseId"])] * 2, start)
            self.assertEqual(cr, [(s0["quest"], s0["atSeq"])], fn)
            self.assertEqual(seq[s0["quest"]], s0["nextSeq"], fn)
            seq, cr = C.replay(d, [("leave", t, 0, 0), ("death", t, r["requireNameId"], r["requireBaseId"])], start)
            self.assertEqual(cr, [], fn)
            for wrong in (s0["atSeq"] - 1, s0["nextSeq"]):                       # early or already past: no credit
                seq, cr = C.replay(d, [("death", t, r["requireNameId"], r["requireBaseId"])], {s0["quest"]: wrong})
                self.assertEqual(cr, [], (fn, wrong))

    def test_two_duties_one_quest_do_not_cross_credit(self):
        for first, second in (("cfc-786.json", "cfc-790.json"), ("cfc-792.json", "cfc-796.json"), ("cfc-823.json", "cfc-964.json")):
            a, b = self.docs[first], self.docs[second]
            sa, sb = a["completion"]["clearSequence"][0], b["completion"]["clearSequence"][0]
            self.assertEqual(sa["quest"], sb["quest"])
            q = sa["quest"]
            ra, rb = a["boss"]["deathCreditRule"], b["boss"]["deathCreditRule"]
            # while the quest waits for the second duty, a death in the first duty changes nothing
            seq, cr = C.replay(a, [("death", a["territoryType"], ra["requireNameId"], ra["requireBaseId"])], {q: sb["atSeq"]})
            self.assertEqual(cr, [], first)
            # while the quest waits for the first duty, the second duty's boss changes nothing
            seq, cr = C.replay(b, [("death", b["territoryType"], rb["requireNameId"], rb["requireBaseId"])], {q: sa["atSeq"]})
            self.assertEqual(cr, [], second)
            seq, cr = C.replay(b, [("death", b["territoryType"], rb["requireNameId"], rb["requireBaseId"])], {q: sb["atSeq"]})
            self.assertEqual(cr, [(q, sb["atSeq"])], second)


if __name__ == "__main__":
    unittest.main(verbosity=1)
