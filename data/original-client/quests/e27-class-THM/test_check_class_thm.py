"""Tests for check_class_thm.py (stdlib unittest; run with: python -I -B -X utf8 -m unittest discover -s data/original-client/quests/e27-class-THM -p "test_*.py").
Sheet-backed tests skip when the installed TC tables are not on this machine. Nothing here writes a file or starts a process."""
import copy
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_class_thm as c  # noqa: E402

import os
ROOT = Path(os.environ.get("E27_ROOT") or c.DEFAULT_ROOT)   # E27_ROOT only for running a scratch copy against a checkout
SERVED = c.served_capabilities(ROOT)


def quest(steps, caps=()):
    return {"capabilities": list(caps), "steps": steps, "questBattles": [], "gates": []}


def step(seq, typ, **kw):
    d = {"seq": seq, "type": typ, "todos": [], "kills": [], "interactions": [], "targetEnpc": [], "targetEobj": []}
    d.update(kw)
    return d


class Derive(unittest.TestCase):
    def test_talk_kill_report_is_servable(self):
        spawns = {141: {"ambient": {289}, "quest": {}, "questByName": {}}}
        q = quest([step(0, "accept"), step(1, "talk", todos=[{"qty": 1, "counterMax": 0, "text": "t"}]),
                   step(2, "kill", kills=[{"bnpcNameId": 289, "bnpcBaseId": 160}]), step(255, "report")])
        b, f = c.derive(q, spawns, SERVED)
        self.assertEqual(b, {})
        self.assertEqual(f["kills"][0]["spawn"], ["141:ambient"])

    def test_each_blocker_kind(self):
        spawns = {145: {"ambient": set(), "quest": {4074126: (1177, "g")}, "questByName": {1177: {"g"}}}}
        q = quest([step(1, "interact-eobj"), step(2, "wait-at-location"), step(3, "investigate"),
                   step(4, "talk", todos=[{"qty": 5, "counterMax": 3, "text": "cry"}]),
                   step(5, "kill", kills=[{"bnpcNameId": None, "bnpcBaseId": 166, "eventEnemy": {"placement": {"levelId": 4074126}}}]),
                   step(6, "kill", kills=[{"bnpcNameId": 99, "bnpcBaseId": 1}])], caps=["eobj-interact", "quest-battle", "hand-over"])
        q["questBattles"] = [{"questBattleId": 40}]
        q["gates"] = ["steps [2] are mapped by order alone (order-dp)", "steps [3] have no scene mapping"]
        b, _ = c.derive(q, spawns, SERVED)
        self.assertEqual(sorted(b), sorted(["capability:eobj-interact", "step-type:interact-eobj",
                                            "step-type:wait-at-location", "step-type:investigate", "emote-or-multi-talk", "kill-no-bnpcname",
                                            "kill-quest-layer-only", "quest-battle", "order-dp", "no-scene-map"]))
        self.assertIn("legacyQuest:145:g:name1177", b["kill-no-bnpcname"][0])

    def test_battle_capability_is_not_a_verified_entry(self):
        q = quest([], ["quest-battle"])
        self.assertIn("quest-battle", SERVED)
        self.assertEqual(set(c.derive(q, {}, SERVED)[0]), {"quest-battle"})
        self.assertEqual(set(c.derive(q, {}, SERVED - {"quest-battle"})[0]),
                         {"quest-battle", "capability:quest-battle"})

    def test_spawn_sources(self):
        sp = {140: {"ambient": {262}, "quest": {7: (1216, "q")}, "questByName": {1216: {"q"}}}}
        self.assertEqual(c.spawn_sources(sp, 262, None), ["140:ambient"])
        self.assertEqual(c.spawn_sources(sp, 1216, 7), ["legacyQuest:140:q:name1216"])
        self.assertEqual(c.spawn_sources(sp, 1216, None), ["legacyQuest:140:q:name1216"])
        self.assertEqual(c.spawn_sources(sp, 5, 8), [])


class Register(unittest.TestCase):
    def test_register_agrees_with_data(self):
        errors, _, servable = c.check(ROOT, use_sheets=False)
        self.assertEqual(errors, [])
        self.assertEqual(servable, [])

    def test_register_rejects_held_battle(self):
        reg = c.jload(HERE / "register.json")
        reg["register"] = [65886]
        errors, _, _ = c.check(ROOT, use_sheets=False, register=reg)
        self.assertTrue(any("register must stay empty" in e for e in errors))

    def test_stale_register_is_caught(self):
        reg = copy.deepcopy(c.jload(HERE / "register.json"))
        reg["quests"][0]["blockers"] = reg["quests"][0]["blockers"][1:]
        errors, _, _ = c.check(ROOT, use_sheets=False, register=reg)
        self.assertTrue(any("blocker kinds differ" in e for e in errors))
        reg = copy.deepcopy(c.jload(HERE / "register.json"))
        reg["quests"][1]["kills"][0]["spawn"] = []
        errors, _, _ = c.check(ROOT, use_sheets=False, register=reg)
        self.assertTrue(any("spawn register" in e for e in errors))
        reg = copy.deepcopy(c.jload(HERE / "register.json"))
        reg["quests"][2]["status"] = "servable"
        errors, _, _ = c.check(ROOT, use_sheets=False, register=reg)
        self.assertTrue(errors)

    def test_levels_and_ids(self):
        reg = c.jload(HERE / "register.json")
        self.assertEqual([q["questId"] for q in reg["quests"]], [65883, 65884, 65885, 65886, 65887, 65888, 65889])
        self.assertTrue(all(5 <= q["level"] <= 30 for q in reg["quests"]))


@unittest.skipUnless(c.TABLES.exists(), "installed TC tables not present")
class Sheets(unittest.TestCase):
    def test_names_and_placements_against_sheets(self):
        errors, notes, _ = c.check(ROOT, use_sheets=True)
        self.assertEqual(notes, [])
        self.assertEqual(errors, [])

    def test_emote_row_and_candidate_names(self):
        sh = c.Sheets(ROOT)
        self.assertEqual(sh.rows("Emote", [10], column0=True)[10]["Column0"], "哭泣")
        names = sh.rows("BNpcName", [289, 1216, 1213, 1177], column0=True)
        self.assertEqual([names[i]["Column0"] for i in (289, 1216, 1213, 1177)], ["水蜥", "盤旋兀鷲", "茉門的傳教魔", "蜥蜴人破壞者"])


if __name__ == "__main__":
    unittest.main()
