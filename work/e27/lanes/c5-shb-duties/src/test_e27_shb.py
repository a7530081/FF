"""Tests for data/original-client/duties/e27-shb (lane c5-shb-duties). Offline: no game, no server.
Run: python -I -B -X utf8 test_e27_shb.py
"""
import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_e27_shb as C  # noqa: E402


class E27Shb(unittest.TestCase):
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
            start = {s["quest"]: s["acceptedAtSeq"] for s in d["completion"]["clearSequence"]}
            ev = [("death", t, x["bnpcNameId"], x["bnpcBase"]) for x in
                  d["boss"]["midBosses"] + d["boss"]["helperBodiesWithBossNames"] + d["boss"]["otherRank2Bodies"]]
            ev.append(("death", t, r["requireNameId"], 9020))           # same name on the shared helper base
            ev.append(("death", t + 1, r["requireNameId"], r["requireBaseId"]))  # wrong territory
            seq, cr = C.replay(d, ev, start)
            self.assertEqual(cr, [], fn)
            seq, cr = C.replay(d, ev + [("death", t, r["requireNameId"], r["requireBaseId"])] * 2, start)
            self.assertEqual(cr, [(s["quest"], s["acceptedAtSeq"]) for s in d["completion"]["clearSequence"]], fn)
            self.assertEqual(seq, {s["quest"]: s["advancesToSeq"] for s in d["completion"]["clearSequence"]}, fn)
            seq, cr = C.replay(d, [("leave", t, 0, 0), ("death", t, r["requireNameId"], r["requireBaseId"])], start)
            self.assertEqual(cr, [], fn)
            seq, cr = C.replay(d, [("death", t, r["requireNameId"], r["requireBaseId"])], {q: v - 1 for q, v in start.items()})
            self.assertEqual(cr, [], fn)
            seq, cr = C.replay(d, [("death", t, r["requireNameId"], r["requireBaseId"])], {q: v + 1 for q, v in start.items()})
            self.assertEqual(cr, [], fn)

    def test_two_duties_one_quest_do_not_cross_credit(self):
        # 69190 carries 652 (accepted at stage 7) and 687 (stage 9, held). 652 credits only AT stage 7; a 652 run at 6, 8 or 9 changes nothing.
        a = self.docs["cfc-652.json"]
        ra = a["boss"]["deathCreditRule"]
        death = [("death", a["territoryType"], ra["requireNameId"], ra["requireBaseId"])]
        s = a["completion"]["clearSequence"][0]
        self.assertEqual((s["quest"], s["acceptedAtSeq"], s["advancesToSeq"]), (69190, 7, 8))
        self.assertEqual(C.replay(a, death, {69190: 7}), ({69190: 8}, [(69190, 7)]))
        self.assertEqual(C.replay(a, death, {69190: 6})[1], [])
        self.assertEqual(C.replay(a, death, {69190: 8})[1], [])
        self.assertEqual(C.replay(a, death, {69190: 9})[1], [])
        # 687 is held: it has no file, so nothing can credit stage 9
        self.assertIn(687, {h["cfc"] for h in self.reg["heldOrOpen"]})

    def test_listener_sequence_is_accept_stage(self):
        # 68836: the 5010000 listener of todo 3 sits in objectives.sequences seq 4; accepted at 4, moves the quest to 5
        d = self.docs["cfc-676.json"]
        s = d["completion"]["clearSequence"][0]
        self.assertEqual((s["quest"], s["acceptedAtSeq"], s["advancesToSeq"]), (68836, 4, 5))
        r = d["boss"]["deathCreditRule"]
        self.assertEqual(C.replay(d, [("death", d["territoryType"], r["requireNameId"], r["requireBaseId"])], {68836: 3})[1], [])

    def test_656_rejects_instancecontent_link(self):
        d = self.docs["cfc-656.json"]
        self.assertEqual(d["boss"]["icLinkColumn38"]["value"], 257)
        self.assertNotEqual(d["boss"]["bnpcNameId"], 257)
        self.assertEqual(C.replay(d, [("death", d["territoryType"], 257, d["boss"]["deathCreditRule"]["requireBaseId"])], {69157: 2})[1], [])


if __name__ == "__main__":
    unittest.main(verbosity=1)
