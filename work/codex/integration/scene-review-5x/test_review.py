"""Negative checks on in-memory copies only. No host or game packets are sent."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify


class ReviewChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = {q: verify.read_quest(q) for q in verify.ROUTES}

    def changed(self, q, source, key, value):
        old = source[key]
        self.assertNotEqual(old, value)
        source[key] = value
        try:
            with self.assertRaises(ValueError):
                verify.build(q, *self.rows[q])
        finally:
            source[key] = old

    def test_ordinary_route_and_supplement_are_distinct(self):
        plans = {p["questId"]: p for p in json.loads(verify.render())["quests"]}
        self.assertEqual(list(plans), [69546, 69550])
        for q in plans:
            original = self.rows[q][4]["steps"]
            supplement = plans[q]["steps"]
            self.assertEqual([s["seq"] for s in supplement], [1,255])
            self.assertEqual([s["scenes"] for s in original],
                             [[0,1],[3],[9]] if q == 69546 else [[0,1],[4],[11]])
            self.assertEqual([(s["scenes"],s["cutscenes"],s["clipIds"]) for s in supplement],
                             [([3,4],[4],[2430]),([8,9],[9],[2431])] if q == 69546 else
                             [([4,5],[5],[2436]),([11],[],[])])
            for step in supplement:
                self.assertEqual([s["playAfter"] for s in step["playPlan"]], [None] + step["scenes"][:-1])
                self.assertTrue(all(s["when"] is None for s in step["playPlan"]))

    def test_same_actor_does_not_merge_steps(self):
        x, mapped, book, native, plan, secondary, tables = self.rows[69550]
        self.assertEqual(plan["steps"][1]["npc"], plan["steps"][2]["npc"])
        self.changed(69550, mapped["interactions"][3]["actor"], "listenerRow", 8)
        self.changed(69550, mapped["interactions"][9]["actor"], "listenerRow", 2)
        self.changed(69550, book["objectives"]["sequences"][1]["listeners"][0], "role", "present")
        self.changed(69550, plan["steps"][2], "scenes", [10,11])
        self.changed(69550, plan["steps"][1], "scenes", [3,4])

    def test_no_travel_prompt_or_acceptance_menu_in_progress(self):
        n = self.rows[69550][3]
        for scene in (10,16):
            ops = n["scenes"][scene]["steps"]
            choice = verify.one(a for a in ops if a["method"] == "YesNo")
            fade = verify.one(a for a in ops if a["method"] == "FadeOut")
            self.changed(69550, choice, "method", "PlayCutSceneAllowed")
            self.changed(69550, fade, "condition", "ret#6 == false")
        m = self.rows[69550][1]
        for scene in (3,10,16):
            other = verify.one(a for a in m["interactions"] if a["headScene"] == scene)
            self.changed(69550, other, "completesStep", True)
        n = self.rows[69546][3]
        choice = verify.one(a for a in n["scenes"][1]["steps"] if a["method"] == "Menu")
        self.changed(69546, choice, "method", "YesNo")
        self.changed(69546, n["defines"]["BIND_ACTOR0"], "value", 8538286)

    def test_clip_and_reward_are_both_required(self):
        for q, inputs in self.rows.items():
            x, mapped, book, native, plan, secondary, tables = inputs
            final = verify.ROUTES[q][-1].original
            reward = native["scenes"][final]["steps"]
            complete = verify.one(a for a in reward if a["method"] == "QuestCompleted")
            self.changed(q, complete, "condition", "always")
            self.changed(q, reward[-2], "args", [])
            self.changed(q, reward[-1], "args", [1])
            for scene in verify.CALLS[q]:
                steps = native["scenes"][scene]["steps"]
                call = verify.one(a for a in steps if a["method"] == "PlayCutScene")
                self.changed(q, call, "cutsceneIds", [1])
                self.changed(q, call, "method", "Skip")
                self.changed(q, steps[-1], "args", [1])
                self.changed(q, native["defines"][call["args"][0]["define"]], "value", 0)
        self.changed(69546, self.rows[69546][4]["steps"][2], "cutscenes", [])

    def test_unreviewed_sources_no_longer_qualify(self):
        for q, inputs in self.rows.items():
            x, mapped, book, native, plan, secondary, tables = inputs
            self.changed(q, mapped, "unusedScenes", [])
            self.changed(q, x["sceneDispatch"], "isAcceptPins", 1)
            self.changed(q, secondary, "noUnassignedContent", True)
            self.changed(q, book, "id", q + 1)
            self.changed(q, plan["steps"][1], "instance", 1)
            for stage in verify.ROUTES[q]:
                where = verify.one(r for r in tables[stage.zone] if r["instanceId"] == stage.instance)
                self.changed(q, where, "position", [0,0,0])
                self.changed(q, where, "enpcBaseId", stage.npc + 1)
        self.assertEqual(verify.render(), verify.text(verify.OUTPUT))


if __name__ == "__main__":
    unittest.main(verbosity=2)
