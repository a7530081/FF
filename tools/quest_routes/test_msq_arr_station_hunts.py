"""Offline checks for the four ARR stations. No client or service needed."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_arr_station_hunts as provider
import msq_batch as batch
from msq_sites import make_offer, make_report
from msq_steps import make_steps


class ArrStations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contexts, cls.routes, cls.results = {}, {}, {}
        for q in (65900, 65958, 65904):
            ctx = cls.contexts[q] = batch.context(batch.ROOT, q)
            route = cls.routes[q] = [make_offer(ctx), *make_steps(ctx), make_report(ctx)]
            cls.results[q] = provider.bind(ctx, deepcopy(route))

    def test_complete_routes_only_and_independent_stage_replay(self):
        for q, changed in ((65900, (2, 3)), (65958, (3, 4)), (65904, (1, 2, 3, 4))):
            with self.subTest(quest=q):
                ctx, route, result = self.contexts[q], self.routes[q], self.results[q]
                before = deepcopy(route)
                self.assertIsNotNone(result)
                self.assertEqual(provider.bind(ctx, route), result)
                self.assertEqual(route, before)
                self.assertFalse(batch.unbound_content(ctx, result))
                self.assertFalse(any(stage["block"] for stage in result))
                script = Counter(v["scene"] for v in ctx["raw"]["scenes"])
                for source, old, stage in zip(ctx["definition"]["steps"], route, result, strict=True):
                    self.assertEqual(stage != old, stage["seq"] in changed)
                    self.assertEqual(provider.matches(ctx, stage), stage["seq"] in changed)
                    batch.validate_stage(source, stage, script,
                                         verified_hunt=stage if stage["op"] == "kill" else None)

    def test_market_contact_and_wait_are_distinct(self):
        hunt, wait = self.results[65900][2:4]
        trigger, = hunt["triggers"]
        self.assertEqual((trigger["kind"], trigger["actor"], trigger["instance"], trigger["scenes"]),
                         ("npc", 1010847, 5580512, [4]))
        self.assertEqual([(s["instance"], s["actor"], s["enemy"]["nameId"]) for s in hunt["sites"]],
                         [(5589283, 363, 3332), (5589284, 372, 3332),
                          (5589285, 364, 3332), (5589286, 2844, 3333)])
        for site in hunt["sites"]:
            e = site["enemy"]
            self.assertEqual((e["human"], e["model"], e["range"], e["scene"], e["center"]),
                             (True, 0, 5580512, 4, trigger["position"]))
        self.assertEqual(hunt["sites"][0]["position"], [330.713, -11.7594, 141.57])
        target, = wait["sites"]
        self.assertEqual((wait["op"], target["actor"], target["instance"], target["eventAction"],
                          target["scenes"], target["fade"]), ("wait", 2005112, 5581446, 12, [11], True))
        for wrong in (dict(scenes=[8]), dict(instance=5589296), dict(eventAction=56)):
            self.assertFalse(provider.matches(self.contexts[65900], dict(wait, sites=[dict(target, **wrong)])))

    def test_fork_cast_opens_only_one_enemy(self):
        route = self.results[65958]
        hunt = route[3]
        trigger, = hunt["triggers"]
        site, = hunt["sites"]
        e = site["enemy"]
        self.assertEqual((trigger["kind"], trigger["actor"], trigger["instance"], trigger["scenes"],
                          trigger["eventAction"]), ("eobj", 2005064, 5584487, [], 56))
        self.assertEqual((site["actor"], site["instance"], e["nameId"], e["model"], e["scale"]),
                         (3660, 5584488, 3340, 772, 1.5))
        self.assertEqual((e["range"], e["center"], e["scene"], e["counter"], e["wave"]),
                         (5584487, trigger["position"], -1, "", 1))
        self.assertEqual(route[4]["sites"], [dict(route[2]["sites"][0], scenes=[10], fade=True)])
        self.assertNotIn("move", route[4]["sites"][0])
        bad = dict(hunt, triggers=[dict(trigger, scenes=[5, 6])])
        self.assertFalse(provider.matches(self.contexts[65958], bad))

    def test_intercept_owner_and_independent_cylinders(self):
        route = self.results[65904]
        for seq, actor, row, scene, fade in ((1, 1010924, 5580234, 9, True), (2, 1010867, 5579277, 17, False)):
            site, = route[seq]["sites"]
            self.assertEqual((site["actor"], site["instance"], site["scenes"], site["fade"]),
                             (actor, row, [scene], fade))
            self.assertNotIn("move", site)
        for seq, row, radius, warning, enemies in (
            (3, 5584274, 6.056, 21, [(5589314, 55, 53), (5589315, 3566, 3118), (5589318, 64, 61)]),
            (4, 5584276, 6.142, 27, [(5589325, 62, 59), (5589332, 3566, 3118), (5654263, 3657, 3335)]),
        ):
            stage = route[seq]
            self.assertNotIn("triggers", stage)
            self.assertEqual([(s["instance"], s["actor"], s["enemy"]["nameId"]) for s in stage["sites"]], enemies)
            for site in stage["sites"]:
                e = site["enemy"]
                self.assertEqual((e["range"], e["radius"], e["scene"], e["counter"], e["wave"]),
                                 (row, radius, warning, "", 1))
                self.assertEqual(e["center"], self.contexts[65904]["definition"]["steps"][seq]["eventRange"]["centre"])
                self.assertEqual((e.get("human", False), e["model"]), (False, 214) if site["actor"] == 3566 else (True, 0))

    def test_no_duplicates_or_credit_across_ranges(self):
        first, second = self.results[65904][3:5]
        for replacement in (first["sites"][0], second["sites"][1]):
            changed = deepcopy(first)
            changed["sites"][1] = replacement
            self.assertFalse(provider.matches(self.contexts[65904], changed))
        for change in (dict(range=5584276), dict(scene=27), dict(nameId=3118), dict(radius=6.0)):
            changed = deepcopy(first)
            changed["sites"][0]["enemy"].update(change)
            self.assertFalse(provider.matches(self.contexts[65904], changed))

    def test_source_drift_and_partial_routes_fail_closed(self):
        for q, ctx in self.contexts.items():
            with self.subTest(quest=q):
                route = self.routes[q]
                changed = deepcopy(route)
                changed[-1]["sites"][0]["scenes"] = [0]
                self.assertIsNone(provider.bind(ctx, changed))
                self.assertIsNone(provider.bind(ctx, route[:-1]))
                definition = deepcopy(ctx["definition"])
                definition["trial"]["eventEnemies"][0]["eventEnemy"]["levelRow"] += 1
                self.assertIsNone(provider.bind(dict(ctx, definition=definition), route))
                self.assertIsNone(provider.bind(dict(ctx, id=65959), route))
        raw = deepcopy(self.contexts[65958]["raw"])
        next(v for v in raw["scenes"][10]["steps"] if v["method"] == "Move")["actor"] = "player"
        self.assertIsNone(provider.bind(dict(self.contexts[65958], raw=raw), self.routes[65958]))
        self.assertFalse(provider.matches(self.contexts[65904], dict(self.results[65904][1], seq=True)))


if __name__ == "__main__":
    unittest.main()
