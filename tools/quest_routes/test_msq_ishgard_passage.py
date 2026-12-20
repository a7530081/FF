"""Offline checks for Fortemps Manor and the distinct quest battle 108."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_ishgard_passage as passage
import msq_sites as sites
from msq_steps import make_steps


def source(q):
    ctx = batch.context(batch.ROOT, q)
    return ctx, [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)]


class IshgardPassage(unittest.TestCase):
    def test_manor_arrival_keeps_existing_contacts_and_does_not_teleport(self):
        ctx, base = source(67138)
        original = deepcopy(base)
        route = passage.bind(ctx, base)
        self.assertEqual(original, base)
        self.assertEqual(route[:2] + route[3:], base[:2] + base[3:])
        self.assertFalse(any(v["block"] for v in route) or batch.unbound_content(ctx, route))
        self.assertEqual([v["seq"] for v in route if passage.matches(ctx, v)], [2])
        self.assertEqual(route[2], dict(seq=2, op="arrival", block="", sites=[
            dict(kind="arrival", actor=5020000, instance=5912488, territory=433,
                 position=[-0.107, -4.666, -3.084], scenes=[14], clips=[], fade=True)]))
        self.assertNotIn("move", route[1]["sites"][0])
        self.assertEqual(route[3]["sites"][0]["scenes"], [18])

    def test_map_marker_not_spawn_or_incidental_character(self):
        ctx, base = source(67138)
        stage = passage.bind(ctx, base)[2]
        for field, value in (("instance", 5912489), ("territory", 419), ("scenes", [15]),
                             ("clips", [14]), ("actor", 1012581), ("fade", 1)):
            with self.subTest(field=field):
                altered = deepcopy(stage)
                altered["sites"][0][field] = value
                self.assertFalse(passage.matches(ctx, altered))
        self.assertIsNone(passage.bind(ctx, base[:-1]))
        base[1]["sites"][0]["scenes"] = [5]
        self.assertIsNone(passage.bind(ctx, base))

    def test_missing_native_announcement_and_wrong_layout(self):
        ctx, base = source(67138)
        op = next(x for x in ctx["raw"]["hooks"]["IsAnnounce"]["steps"]
                  if x.get("condition", "").endswith("and p3 == BASE_ID_TERRITORY_TYPE"))
        op["args"] = [False]
        with self.assertRaises(ValueError):
            passage._territory(ctx)
        self.assertIsNone(passage.bind(ctx, base))
        op["args"] = [True]
        sites._script(ctx)[14][0]["args"] = [{"define": "LOC_ACTOR0"}]
        with self.assertRaises(ValueError):
            passage._conversation(ctx)
        self.assertIsNone(passage.bind(ctx, base))

    def test_director_result_cannot_be_substituted_with_a_talk(self):
        ctx, base = source(67142)
        battle, = ctx["story"]["content"]["questBattles"]
        prompt, = [v for v in sites._script(ctx)[5] if v["method"] == "YesNoQuestBattle"]
        self.assertEqual(prompt["args"], [{"define": "QUESTBATTLE0"}])
        self.assertEqual((battle["questBattleId"], battle["territoryIds"]), (108, [457]))
        result = ctx["raw"]["hooks"]["IsAcceptDirectorResult"]["steps"][0]
        self.assertIn("SEQ_1 and p3 == DIRECTOR_RESULT_ID_QUEST_BATTLE_1", result["condition"])
        self.assertEqual(result["args"], [True])
        self.assertIsNone(passage.bind(ctx, base))
        self.assertEqual(batch.unbound_content(ctx, base), "unbound-battle")


if __name__ == "__main__":
    unittest.main()
