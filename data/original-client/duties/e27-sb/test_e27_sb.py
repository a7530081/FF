"""Tests for data/original-client/duties/e27-sb (lane c5-sb-duties). Offline: no game, no server.
Run: python -I -B -X utf8 test_e27_sb.py
"""
import copy, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_e27_sb as C  # noqa: E402


class E27Sb(unittest.TestCase):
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
            # the quest is AT the listener's sequence while the duty runs (objectives.sequences; DutyQuestResults.cs)
            start = {s["quest"]: s["acceptedAtSeq"] for s in d["completion"]["clearSequence"]}
            self.assertTrue(all(s["acceptedAtSeq"] == s["completesSeq"] for s in d["completion"]["clearSequence"]), fn)
            ev = [("death", t, x["bnpcNameId"], x["bnpcBase"]) for x in d["boss"]["midBosses"] + d["boss"]["helperBodiesWithBossNames"]]
            ev.append(("death", t, r["requireNameId"], 434))          # same name on a helper base
            ev.append(("death", t + 1, r["requireNameId"], r["requireBaseId"]))  # wrong territory
            seq, cr = C.replay(d, ev, start)
            self.assertEqual(cr, [], fn)
            seq, cr = C.replay(d, ev + [("death", t, r["requireNameId"], r["requireBaseId"])] * 2, start)
            self.assertEqual(cr, [(s["quest"], s["completesSeq"]) for s in d["completion"]["clearSequence"]], fn)
            self.assertEqual(seq, {s["quest"]: s["advancesToSeq"] for s in d["completion"]["clearSequence"]}, fn)
            # after leaving, a late death record never credits
            seq, cr = C.replay(d, [("leave", t, 0, 0), ("death", t, r["requireNameId"], r["requireBaseId"])], start)
            self.assertEqual(cr, [], fn)
            # wrong stage: one stage before (the earlier, off-by-one reading) and one stage after give no credit
            seq, cr = C.replay(d, [("death", t, r["requireNameId"], r["requireBaseId"])], {q: v - 1 for q, v in start.items()})
            self.assertEqual(cr, [], fn)
            seq, cr = C.replay(d, [("death", t, r["requireNameId"], r["requireBaseId"])], {q: v + 1 for q, v in start.items()})
            self.assertEqual(cr, [], fn)

    def test_two_duties_one_quest_do_not_cross_credit(self):
        # 68089 紅蓮解放者 names CFC 247 (seq 1) and CFC 239 (seq 3); CFC 242 is named too but has no clear step in it
        a, b = self.docs["cfc-247.json"], self.docs["cfc-239.json"]
        q = 68089
        ra = a["boss"]["deathCreditRule"]
        rb = b["boss"]["deathCreditRule"]
        # at seq 3 (the CFC 239 listener) a CFC 247 boss death changes nothing; the Shinryu death credits 3 -> 4
        seq, cr = C.replay(a, [("death", a["territoryType"], ra["requireNameId"], ra["requireBaseId"])], {q: 3})
        self.assertEqual(cr, [])
        seq, cr = C.replay(b, [("death", b["territoryType"], rb["requireNameId"], rb["requireBaseId"])], {q: 3})
        self.assertEqual((cr, seq), ([(q, 3)], {q: 4}))
        # at seq 1 (the CFC 247 listener) the Shinryu death changes nothing; the Ala Mhigo death credits 1 -> 2
        seq, cr = C.replay(b, [("death", b["territoryType"], rb["requireNameId"], rb["requireBaseId"])], {q: 1})
        self.assertEqual(cr, [])
        seq, cr = C.replay(a, [("death", a["territoryType"], ra["requireNameId"], ra["requireBaseId"])], {q: 1})
        self.assertEqual((cr, seq), ([(q, 1)], {q: 2}))
        # the old off-by-one start (seq 2 for CFC 239) no longer credits
        seq, cr = C.replay(b, [("death", b["territoryType"], rb["requireNameId"], rb["requireBaseId"])], {q: 2})
        self.assertEqual(cr, [])

    def test_declared_only_quest_never_credits(self):
        # 68089 names CFC 242 with INSTANCEDUNGEON1 but has no 5010000 todo in territory 1145
        d = self.docs["cfc-242.json"]
        self.assertIn(68089, [x["id"] for x in d["entry"]["msqQuests"]])
        self.assertNotIn(68089, [s["quest"] for s in d["completion"]["clearSequence"]])
        r = d["boss"]["deathCreditRule"]
        step = [s for s in d["completion"]["clearSequence"] if s["quest"] == 68080][0]
        self.assertEqual(step["acceptedAtSeq"], 6)
        seq, cr = C.replay(d, [("death", d["territoryType"], r["requireNameId"], r["requireBaseId"])], {68089: 0, 68080: 6})
        self.assertEqual(cr, [(68080, 6)])
        self.assertEqual(seq[68080], step["advancesToSeq"])
        self.assertEqual(seq[68089], 0)

    def test_msq_duty_set_complete(self):
        names = {x["cfc"] for x in self.reg["duties"]} | {x["cfc"] for x in self.reg["heldOrOpen"]} | \
                {x["cfc"] for x in self.reg["crossExpansionCredit"]}
        self.assertEqual(names, set(self.reg["msqSet"]["dutiesNamed"]))
        self.assertEqual(C.derive_msq_duties(), set(self.reg["msqSet"]["dutiesNamed"]))


if __name__ == "__main__":
    unittest.main(verbosity=1)
