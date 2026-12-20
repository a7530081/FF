"""Offline positive and rejection checks for collected event-item reports."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_collection_chain as chain
import msq_sites as sites
from msq_steps import make_steps


def source(q):
    ctx = batch.context(batch.ROOT, q)
    return ctx, [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)]


class CollectionChain(unittest.TestCase):
    def test_reports_and_scope(self):
        for q, changed, actor, held, item, order in (
            (67141, [1, 255], 1012601, 1, 2001578, [15, 16]),
            (68000, [1, 255], 1020416, 255, 2002109, [20, 21]),
            (68001, [1, 2, 255], 1020422, 2, 2002110, [37, 38]),
            (68058, [1, 5, 255], 1020239, 255, 2002178, [42, 43]),
            (68171, [1, 255], 1019470, 1, 2002076, [7, 8]),
            (68172, [2, 255], 1019476, 2, 2002077, [14, 15]),
            (68842, [2, 255], 1028970, 255, 2002533, [19, 20, 21]),
            (68870, [2, 255], 1029231, 2, 2002551, [20, 21]),
            (69303, [1, 2, 255], 1027757, 255, 2002971, [43, 44]),
        ):
            with self.subTest(q=q):
                ctx, base = source(q)
                original = deepcopy(base)
                route = chain.bind(ctx, base)
                self.assertEqual(base, original)
                self.assertIsNotNone(route)
                self.assertFalse(any(v["block"] for v in route) or batch.unbound_content(ctx, route))
                self.assertEqual([v["seq"] for v in route if chain.matches(ctx, v)], changed)
                self.assertEqual([v["seq"] for v, old in zip(route, base, strict=True) if v != old], changed)
                site, = route[-1]["sites"]
                self.assertEqual((site["actor"], site["heldFrom"], site["eventItem"]), (actor, held, item))
                self.assertEqual((site["scenes"], site["rewardScene"]), (order, order[-1]))
                self.assertEqual(site["clips"], [21] if q == 68842 else [])
                self.assertIs(site["fade"], q in (68000, 68001, 68058, 68870, 69303))
                if q not in (67141, 68001, 68172, 68870):
                    self.assertFalse({"collectSeq", "collectStart", "tradeCount"}.intersection(site))

    def test_object_pair_ranges_and_exact_stacks(self):
        for q, seq, action, first, initial, total, instances in (
            (67141, 1, 1, 5, 0, 3, [5853416, 5853417, 5853418]),
            (68001, 2, 23, 19, 0, 3, [6844548, 6844549, 6844550]),
            (68172, 2, 7, 4, 2, 6, [6869657, 6869658, 6869659, 6869662]),
        ):
            with self.subTest(q=q):
                ctx, base = source(q)
                route = chain.bind(ctx, base)
                stage, report = route[seq], route[-1]["sites"][0]
                self.assertEqual((stage["op"], stage["counter"]), ("wait", "UI8AL"))
                self.assertEqual([v["instance"] for v in stage["sites"]], instances)
                for i, site in enumerate(stage["sites"]):
                    n = first + 2*i
                    self.assertEqual((site["eventAction"], site["scenes"]), (action, [n, n+1]))
                    self.assertFalse(site["clips"] or site["fade"])
                self.assertEqual((report["collectSeq"], report["collectStart"], report["tradeCount"]),
                                 (seq, initial, total))
                self.assertEqual(initial + len(stage["sites"]), total)
                if q == 68001:
                    self.assertEqual(base[1]["sites"][0]["scenes"], [8])
                    self.assertEqual(route[1]["sites"][0]["scenes"], [7])

    def test_interviews_and_keepsake(self):
        notebook = chain.bind(*source(68171))
        self.assertEqual(notebook[1]["counter"], "UI8AL")
        self.assertEqual([v["scenes"] for v in notebook[1]["sites"]], [[2], [3], [4], [5]])
        self.assertEqual(notebook[-1]["sites"][0]["heldFrom"], 1)
        relic = chain.bind(*source(68000))[1]
        self.assertEqual((relic["op"], relic["sites"][0]["actor"], relic["sites"][0]["scenes"]),
                         ("talk", 1020411, [10]))
        gear = chain.bind(*source(68058))
        self.assertEqual(gear[1]["counter"], "UI8AH")
        self.assertEqual([(v["scenes"], v["flag"]) for v in gear[1]["sites"]],
                         [([6], "UI8BL"), ([8], "UI8AL"), ([10], "UI8BH")])
        pick, = gear[5]["sites"]
        self.assertEqual((pick["instance"], pick["scenes"], pick["eventAction"]), (6850077, [35, 36], 1))

    def test_grass_ignores_decoys_and_requires_movie(self):
        ctx, base = source(68842)
        route = chain.bind(ctx, base)
        site, = route[2]["sites"]
        self.assertEqual((site["actor"], site["instance"], site["eventAction"], site["scenes"]),
                         (2009816, 7926100, 3, [9, 10]))
        for actor, instance, n in ((2009817, 7926113, 11), (2009818, 7926119, 13)):
            decoy = dict(site, actor=actor, instance=instance, scenes=[n, n+1])
            self.assertFalse(chain.matches(ctx, dict(route[2], sites=[decoy])))
        report = route[-1]["sites"][0]
        self.assertFalse(chain.matches(ctx, dict(route[-1], sites=[dict(report, clips=[])])))
        film = next(v for v in sites._script(ctx)[21] if v["method"] == "PlayCutScene")
        film["cutsceneIds"] = [1988]
        with self.assertRaises(ValueError):
            chain._transaction(ctx, sites._script(ctx), chain._REPORTS[68842], 21)
        self.assertIsNone(chain.bind(ctx, base))

    def test_only_korille_gives_the_topic(self):
        ctx, base = source(68870)
        route = chain.bind(ctx, base)
        stage = route[2]
        self.assertEqual((stage["op"], stage["counter"]), ("talk", "UI8AH"))
        self.assertEqual([(v["instance"], v["scenes"], v["flag"]) for v in stage["sites"]], [
            (7819206, [9], "UI8CH"), (7819200, [11], "UI8AL"),
            (7819201, [13], "UI8BH"), (7819208, [15], "UI8BL")])
        report, = route[-1]["sites"]
        self.assertEqual((report["collectSeq"], report["collectStart"], report["tradeCount"]), (2, 0, 1))
        self.assertEqual((report["collectInstance"], report["collectField"]), (7819206, "UI8CL"))
        for candidate in stage["sites"][1:]:
            wrong = dict(report, collectInstance=candidate["instance"])
            self.assertFalse(chain.matches(ctx, dict(route[-1], sites=[wrong])))
        wrong = dict(report, collectField="UI8BH")
        self.assertFalse(chain.matches(ctx, dict(route[-1], sites=[wrong])))
        message = next(v for v in sites._script(ctx)[9] if v["method"] == "SystemTalk")
        message["text"] = ""
        with self.assertRaises(ValueError):
            chain._contacts(ctx, sites._script(ctx))
        self.assertIsNone(chain.bind(ctx, base))

    def test_bag_wait_and_actor_equipment_are_separate(self):
        ctx, base = source(69303)
        route = chain.bind(ctx, base)
        talk, = route[1]["sites"]
        self.assertEqual((talk["actor"], talk["scenes"]), (1027757, [8]))
        self.assertNotIn("eventAction", talk)
        bag, = route[2]["sites"]
        self.assertEqual((bag["actor"], bag["instance"], bag["eventAction"]), (2010814, 8260230, 53))
        self.assertEqual(bag["scenes"], [15, 16, 17])
        self.assertIs(bag["fade"], True)
        for bad in (dict(bag, actor=2010815), dict(bag, scenes=[15, 16]), dict(bag, eventAction=3)):
            self.assertFalse(chain.matches(ctx, dict(route[2], sites=[bad])))
        equip = next(v for v in sites._script(ctx)[8] if v["method"] == "Equip")
        equip["actor"] = "player"
        with self.assertRaises(ValueError):
            chain._bag(ctx, sites._script(ctx), list(base))
        self.assertIsNone(chain.bind(ctx, base))

    def test_missing_click_wrong_timing_and_counter_replacement(self):
        ctx, base = source(68172)
        route = chain.bind(ctx, base)
        objects = route[2]["sites"]
        for invalid in (objects[:-1], objects[::-1], [objects[1], *objects[1:]],
                        [dict(objects[0], eventAction=1), *objects[1:]]):
            self.assertFalse(chain.matches(ctx, dict(route[2], sites=invalid)))
        self.assertFalse(chain.matches(ctx, dict(route[2], counter="UI8BH")))
        for field, wrong in (("collectStart", 0), ("collectSeq", 1), ("tradeCount", 4), ("heldFrom", 1)):
            site = dict(route[-1]["sites"][0], **{field: wrong})
            self.assertFalse(chain.matches(ctx, dict(route[-1], sites=[site])))
        info = ctx["raw"]["hooks"]["getNpcTradeItemInfo"]["steps"][0]
        info["args"][0]["expr"] = info["args"][0]["expr"].replace("2=6", "2=4")
        with self.assertRaises(ValueError):
            chain._stack(ctx, chain._REPORTS[68172], route[2])
        self.assertIsNone(chain.bind(ctx, base))

    def test_trade_and_reward_cancel_conditions_are_distinct(self):
        for n, method in ((15, "return"), (16, "CancelNpcTrade")):
            with self.subTest(method=method):
                ctx, base = source(67141)
                script = sites._script(ctx)
                op = next(v for v in script[n] if v["method"] == method)
                op["condition"] = "ret#10 == 0"
                with self.assertRaises(ValueError):
                    chain._transaction(ctx, script, chain._REPORTS[67141], 16)
                self.assertIsNone(chain.bind(ctx, base))

    def test_reject_non_reviewed_sources_and_modified_routes(self):
        ctx, base = source(68001)
        route = chain.bind(ctx, base)
        self.assertIsNone(chain.bind(ctx, route))
        self.assertIsNone(chain.bind(dict(ctx, id=68002), base))
        self.assertIsNone(chain.bind(ctx, base[:-1]))
        self.assertFalse(chain.matches(ctx, None))
        self.assertFalse(chain.matches(ctx, dict(seq=True)))
        self.assertFalse(chain.matches(ctx, chain.bind(*source(67141))[-1]))
        ctx["definition"]["steps"][2]["targetEobj"][0]["eobjId"] += 1
        self.assertIsNone(chain.bind(ctx, base))


if __name__ == "__main__":
    unittest.main()
