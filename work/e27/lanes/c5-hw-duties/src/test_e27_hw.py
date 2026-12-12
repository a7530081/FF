"""Tests for data/original-client/duties/e27-hw (lane c5-hw-duties). Offline: no game, no server.
Run: python -I -B -X utf8 test_e27_hw.py
"""
import copy, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_e27_hw as C  # noqa: E402


class E27Hw(unittest.TestCase):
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
            # the clear is accepted while the quest is AT completesSeq (the seq whose 5010000 todo is active)
            start = {s["quest"]: s["completesSeq"] for s in d["completion"]["clearSequence"]}
            after = {s["quest"]: C.next_seq(d, s) for s in d["completion"]["clearSequence"]}
            for s in d["completion"]["clearSequence"]:
                self.assertEqual(after[s["quest"]], s["completesSeq"] + 1, fn)  # HW data: the 5020000 todo follows directly
            ev = [("death", t, x["bnpcNameId"], x["bnpcBase"]) for x in d["boss"]["midBosses"] + d["boss"]["helperBodiesWithBossNames"]]
            ev.append(("death", t, r["requireNameId"], 434))          # same name on a helper base
            ev.append(("death", t + 1, r["requireNameId"], r["requireBaseId"]))  # wrong territory
            seq, cr = C.replay(d, ev, start)
            self.assertEqual(cr, [], fn)
            self.assertEqual(seq, start, fn)
            seq, cr = C.replay(d, ev + [("death", t, r["requireNameId"], r["requireBaseId"])] * 2, start)
            self.assertEqual(cr, [(s["quest"], s["completesSeq"]) for s in d["completion"]["clearSequence"]], fn)
            self.assertEqual(seq, after, fn)
            # after leaving, a late death record never credits
            seq, cr = C.replay(d, [("leave", t, 0, 0), ("death", t, r["requireNameId"], r["requireBaseId"])], start)
            self.assertEqual(cr, [], fn)
            # wrong stage (one before, one after): no credit
            for off in (-1, 1):
                seq, cr = C.replay(d, [("death", t, r["requireNameId"], r["requireBaseId"])], {q: v + off for q, v in start.items()})
                self.assertEqual(cr, [], (fn, off))

    def test_two_duties_one_quest_do_not_cross_credit(self):
        # 67205: CFC 38 clears at seq 3 (-> 4), CFC 90 clears at seq 5 (-> 6), MEASURED objectives.sequences
        a, b = self.docs["cfc-38.json"], self.docs["cfc-90.json"]
        q = 67205
        ra = a["boss"]["deathCreditRule"]
        rb = b["boss"]["deathCreditRule"]
        da = ("death", a["territoryType"], ra["requireNameId"], ra["requireBaseId"])
        db = ("death", b["territoryType"], rb["requireNameId"], rb["requireBaseId"])
        self.assertEqual(C.replay(a, [da], {q: 5}), ({q: 5}, []))
        self.assertEqual(C.replay(b, [db], {q: 3}), ({q: 3}, []))
        self.assertEqual(C.replay(a, [da], {q: 3}), ({q: 4}, [(q, 3)]))
        self.assertEqual(C.replay(b, [db], {q: 5}), ({q: 6}, [(q, 5)]))
        self.assertEqual(C.replay(b, [db], {q: 4}), ({q: 4}, []))  # stage 4 is the 5020000 report after CFC 38

if __name__ == "__main__":
    unittest.main(verbosity=1)
