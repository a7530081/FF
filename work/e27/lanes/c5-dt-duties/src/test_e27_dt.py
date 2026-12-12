"""Tests for data/original-client/duties/e27-dt (lane c5-dt-duties). Offline: no game, no server.
Run: python -I -B -X utf8 test_e27_dt.py
"""
import copy, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_e27_dt as C  # noqa: E402

HELPER_BASE = 9020   # shared helper body (ModelChara 480) seen under every DT boss name


class E27Dt(unittest.TestCase):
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
        self.assertEqual(sorted(h["cfc"] for h in self.reg["heldOrOpen"]), [831, 984, 995])

    def test_mutations_detected(self):
        n, missed = C.selftest(self.docs, self.reg, self.sh)
        self.assertEqual(missed, [], n)

    def test_register_mutations_detected(self):
        for label, m in [("held-seq", lambda r: r["heldOrOpen"][0]["clearSequence"][0].__setitem__(1, 99)),
                         ("held-one-body", lambda r: r["heldOrOpen"][0].__setitem__("bodyCandidates", r["heldOrOpen"][0]["bodyCandidates"][:1])),
                         ("solo-terr", lambda r: r["soloBattlesOpen"][0].__setitem__("territoryType", 1)),
                         ("switch", lambda r: r.__setitem__("registered", True))]:
            rr = copy.deepcopy(self.reg)
            m(rr)
            self.assertNotEqual(C.check(self.docs, rr, self.sh), [], label)

    def test_replay_credit_only_final_body_once(self):
        for fn, d in self.docs.items():
            r = d["boss"]["deathCreditRule"]
            t = d["territoryType"]
            start = {s["quest"]: s["acceptedAtSeq"] for s in d["completion"]["clearSequence"]}
            b = d["boss"]
            ev = [("death", t, x["bnpcNameId"], x["bnpcBase"]) for x in b["midBosses"] + b["helperBodiesWithBossNames"] + b["otherRank2Bodies"]]
            ev.append(("death", t, r["requireNameId"], HELPER_BASE))            # same name on the shared helper base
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

    def _pair(self, first, second, q, s1, s2):
        a, b = self.docs[first], self.docs[second]
        ra, rb = a["boss"]["deathCreditRule"], b["boss"]["deathCreditRule"]
        self.assertEqual([(x["quest"], x["completesSeq"]) for x in a["completion"]["clearSequence"]], [(q, s1)])
        self.assertEqual([(x["quest"], x["completesSeq"]) for x in b["completion"]["clearSequence"]], [(q, s2)])
        # waiting for the second duty (quest at s2): a first-duty boss death changes nothing
        seq, cr = C.replay(a, [("death", a["territoryType"], ra["requireNameId"], ra["requireBaseId"])], {q: s2})
        self.assertEqual(cr, [])
        seq, cr = C.replay(b, [("death", b["territoryType"], rb["requireNameId"], rb["requireBaseId"])], {q: s2})
        self.assertEqual((cr, seq[q]), ([(q, s2)], s2 + 1))
        # the second-duty boss never advances the first-duty step
        seq, cr = C.replay(b, [("death", b["territoryType"], rb["requireNameId"], rb["requireBaseId"])], {q: s1})
        self.assertEqual(cr, [])
        seq, cr = C.replay(a, [("death", a["territoryType"], ra["requireNameId"], ra["requireBaseId"])], {q: s1})
        self.assertEqual((cr, seq[q]), ([(q, s1)], s1 + 1))
        # in between (s1 + 1 = post-result step 5020000) neither boss credits
        for d_, r_ in ((a, ra), (b, rb)):
            seq, cr = C.replay(d_, [("death", d_["territoryType"], r_["requireNameId"], r_["requireBaseId"])], {q: s1 + 1})
            self.assertEqual(cr, [])

    def test_two_duties_one_quest_70840(self):
        # 70840 names CFC 1027 (INSTANCEDUNGEON0, seq 2) and CFC 1030 (INSTANCEDUNGEON1, seq 4)
        self._pair("cfc-1027.json", "cfc-1030.json", 70840, 2, 4)

    def test_two_duties_one_quest_70907(self):
        # 70907 names CFC 1028 (seq 2) and CFC 1061 (seq 4)
        self._pair("cfc-1028.json", "cfc-1061.json", 70907, 2, 4)

    def test_first_duty_bound_second_held(self):
        # 70495: 827 bound (seq 2), 984 held (seq 4); 70481: 825 bound (seq 2), 995 held (seq 4)
        for fn, q, s, held in (("cfc-827.json", 70495, 2, 984), ("cfc-825.json", 70481, 2, 995)):
            d = self.docs[fn]
            r = d["boss"]["deathCreditRule"]
            seq, cr = C.replay(d, [("death", d["territoryType"], r["requireNameId"], r["requireBaseId"])], {q: 4})
            self.assertEqual(cr, [])
            h = next(x for x in self.reg["heldOrOpen"] if x["cfc"] == held)
            self.assertEqual([tuple(x) for x in h["clearSequence"]], [(q, 4)])

    def test_listener_sequence_is_accept_stage(self):
        # 70427: the 5010000 listener of todo 0 sits in sequence 1; the clear is accepted at seq 1 and moves the quest to 2
        s = self.docs["cfc-824.json"]["completion"]["clearSequence"][0]
        self.assertEqual((s["quest"], s["acceptedAtSeq"], s["advancesToSeq"]), (70427, 1, 2))
        seq, cr = C.replay(self.docs["cfc-824.json"], [("death", 1193, 12705, 16735)], {70427: 0})
        self.assertEqual(cr, [])

    def test_names_verbatim(self):
        self.assertEqual(self.docs["cfc-1061.json"]["boss"]["displayName"], "永恆黑暗 ")
        h = next(x for x in self.reg["heldOrOpen"] if x["cfc"] == 831)
        self.assertEqual(h["nameCandidate"]["displayName"], "蟒蛇將 詹德")

    def test_msq_duty_set_complete(self):
        names = {x["cfc"] for x in self.reg["duties"]} | {x["cfc"] for x in self.reg["heldOrOpen"]} | \
                {x["cfc"] for x in self.reg["crossExpansionCredit"]}
        self.assertEqual(names, set(self.reg["msqSet"]["dutiesNamed"]))
        self.assertEqual(C.derive_msq_duties(), set(self.reg["msqSet"]["dutiesNamed"]))


if __name__ == "__main__":
    unittest.main(verbosity=1)
