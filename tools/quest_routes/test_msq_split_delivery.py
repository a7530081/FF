"""Offline route checks for the two reviewed split hand-over quest scripts."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_sites as sites
import msq_split_delivery as split
from msq_steps import make_steps


def source(q):
    ctx = batch.context(batch.ROOT, q)
    return ctx, [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)]


class SplitDelivery(unittest.TestCase):
    def test_quest_recipients_and_reply_pairs(self):
        for q, changed, item, held, var, units, expected in (
            (69176, [3], 2002611, 1, "UI8CH", 5, [
                (1030240, 7943559, "UI8BL", 35),
                (1030243, 7943562, "UI8AL", 37),
                (1030244, 7943563, "UI8BH", 39)]),
            (69918, [1, 3, 4], 2003226, 2, "UI8DH", 1, [
                (1038811, 8949622, "UI8CL", 26),
                (1038812, 8949623, "UI8AL", 29),
                (1038813, 8949624, "UI8BH", 32),
                (1038814, 8949626, "UI8BL", 35),
                (1038815, 8949627, "UI8CH", 38)]),
        ):
            with self.subTest(q=q):
                ctx, base = source(q)
                before = deepcopy(base)
                route = split.bind(ctx, base)
                self.assertEqual(base, before)
                self.assertFalse(any(s["block"] for s in route) or batch.unbound_content(ctx, route))
                self.assertEqual([s["seq"] for s in route if split.matches(ctx, s)], changed)
                self.assertEqual([s["seq"] for s, orig in zip(route, base, strict=True) if s != orig], changed)
                stage = route[3]
                self.assertEqual((stage["op"], stage["counter"]), ("deliver", ""))
                for site, (actor, instance, flag, n) in zip(stage["sites"], expected, strict=True):
                    self.assertEqual((site["actor"], site["instance"], site["flag"], site["scenes"]),
                                     (actor, instance, flag, [n, n+1]))
                    self.assertEqual((site["eventItem"], site["heldFrom"], site["tradeCounter"],
                                      site["tradeCount"]), (item, held, var, units))
                    self.assertIs(site["fade"], q == 69176)
                    self.assertEqual(site["clips"], [])
                    self.assertNotIn("move", site)
                    self.assertNotIn("selectItem", site)
                remaining = sum(site["tradeCount"] for st in route if st["op"] == "deliver"
                                for site in st["sites"])
                self.assertEqual(remaining, 15 if q == 69176 else 6)

    def test_palace_movie_final_recipient_and_return(self):
        ctx, base = source(69918)
        route = split.bind(ctx, base)
        enter, = route[1]["sites"]
        self.assertEqual((route[1]["op"], enter["actor"], enter["territory"], enter["instance"]),
                         ("talk", 1024065, 621, 7074874))
        self.assertEqual((enter["scenes"], enter["clips"], enter["fade"]), ([10], [10], False))
        self.assertEqual(enter["move"], dict(territory=737, pop=8949637,
                                            position=[249.564, 122.0, -361.009], yaw=-3.10845218))
        self.assertNotIn("counter", route[4])
        last, = route[4]["sites"]
        self.assertNotIn("flag", last)
        self.assertEqual((last["actor"], last["instance"], last["territory"], last["scenes"]),
                         (1038816, 8949628, 737, [44, 45]))
        self.assertEqual((last["eventItem"], last["tradeCount"], last["tradeCounter"], last["heldFrom"]),
                         (2003226, 1, "UI8BH", 2))
        self.assertIs(last["fade"], True)
        self.assertEqual(last["move"], dict(territory=621, pop=8949642,
                                           position=[752.802, 70.0, 534.5], yaw=1.8789933))

    def test_trade_binding_does_not_follow_displaced_ambient_actors(self):
        ctx, base = source(69176)
        aligned = [v for v in ctx["dispatch"]["interactions"] if v["handsOverItems"]]
        self.assertEqual([(v["sequence"], v["actor"]["id"]) for v in aligned],
                         [(2, 1030249), (2, 1030595), (2, 1030596)])
        actual = split.bind(ctx, base)[3]
        for field, value in (("actor", 1030249), ("instance", 7943562), ("scenes", [35]),
                             ("flag", "UI8AL"), ("tradeCount", 1), ("tradeCounter", "UI8BH"),
                             ("eventItem", 2003226), ("heldFrom", True), ("fade", 1)):
            with self.subTest(field=field):
                bad = deepcopy(actual)
                bad["sites"][0][field] = value
                self.assertFalse(split.matches(ctx, bad))
        self.assertFalse(split.matches(ctx, dict(actual, sites=actual["sites"][:-1])))
        self.assertFalse(split.matches(ctx, dict(actual, counter="UI8AL")))

    def test_bad_quantity_guard_or_target_declaration_closes_route(self):
        ctx, base = source(69176)
        raw = ctx["raw"]
        info = raw["hooks"]["getNpcTradeItemInfo"]["steps"][0]
        value = info["args"][0]["expr"]
        info["args"][0]["expr"] = value.replace("2=5", "2=1")
        with self.assertRaises(ValueError):
            split._inventory(ctx, split._PHASES[69176])
        self.assertIsNone(split.bind(ctx, base))
        info["args"][0]["expr"] = value
        announce = next(v for v in raw["hooks"]["IsAnnounce"]["steps"]
                        if "ACTOR7 and 1 <= p1:GetQuestUI8BL" in v.get("condition", ""))
        original = announce["condition"]
        announce["condition"] = original.replace("UI8BL", "UI8CH")
        with self.assertRaises(ValueError):
            split._guards(ctx, 3, split._PHASES[69176][3])
        self.assertIsNone(split.bind(ctx, base))
        announce["condition"] = original
        ctx["definition"]["steps"][3]["targetEnpc"][0]["levelRow"] = 7943562
        self.assertIsNone(split.bind(ctx, base))

    def test_bad_trade_reply_and_cancel_are_rejected(self):
        ctx, base = source(69176)
        target = split._PHASES[69176][3][0]
        for index, args in ((-2, []), (-1, [1])):
            with self.subTest(index=index):
                calls = sites._script(ctx)
                before = calls[35][index]["args"]
                calls[35][index]["args"] = args
                with self.assertRaises(ValueError):
                    split._scene(ctx, calls, 3, target)
                self.assertIsNone(split.bind(ctx, base))
                calls[35][index]["args"] = before

    def test_missing_pops_or_modified_client_choices_close_every_stage(self):
        ctx, base = source(69918)
        with patch.object(split, "review_pops", return_value={}):
            self.assertIsNone(split.bind(ctx, base))
        calls = sites._script(ctx)
        calls[10][1]["args"][3]["select"]["then"] = 1
        with self.assertRaises(ValueError):
            split._palace(ctx, calls, deepcopy(base))
        self.assertIsNone(split.bind(ctx, base))

    def test_source_and_route_scope(self):
        ctx, base = source(69918)
        self.assertIsNone(split.bind(ctx, base[:-1]))
        self.assertIsNone(split.bind(dict(ctx, id=70784), base))
        self.assertIsNone(split.bind(ctx, split.bind(ctx, base)))
        self.assertFalse(split.matches(ctx, dict(seq=True)))
        self.assertFalse(split.matches(ctx, None))
        self.assertFalse(split.matches(ctx, base[4]))
        self.assertFalse(split.matches(ctx, split.bind(*source(69176))[3]))
        base[2]["sites"][0]["actor"] += 1
        self.assertIsNone(split.bind(ctx, base))


if __name__ == "__main__":
    unittest.main()
