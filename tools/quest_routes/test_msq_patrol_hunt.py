"""Focused offline checks. No game process, listener, character or save is used."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_patrol_hunt as patrol
from msq_sites import make_offer, make_report
from msq_steps import make_steps


def source(q):
    ctx = batch.context(batch.ROOT, q)
    return ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)]


class PatrolHunt(unittest.TestCase):
    def reviewed(self, q):
        ctx, route = source(q)
        before = deepcopy(route)
        result = patrol.bind(ctx, route)
        self.assertIsNotNone(result)
        self.assertEqual(route, before)
        self.assertEqual(result[:-2], route[:-2])
        self.assertEqual(result[-2]["op"], "kill")
        self.assertFalse(any(v["block"] for v in result))
        self.assertFalse(batch.unbound_content(ctx, result))
        self.assertIsNone(patrol.bind(ctx, result))
        self.assertTrue(patrol.matches(ctx, result[-2]))
        self.assertEqual(patrol.matches(ctx, result[-1]), q == 67123)
        for site in result[-2]["sites"]:
            e = site["enemy"]
            self.assertEqual((e["wave"], e["counter"], e["radius"]), (1, "UI8AL", 6))
            self.assertEqual(e.get("human", False), e["model"] == 0)
        return ctx, result

    def test_patrol_range_three_independent_deaths_then_rescue(self):
        _, route = self.reviewed(67123)
        hunt = route[4]
        self.assertNotIn("triggers", hunt)
        self.assertEqual([(v["actor"], v["instance"]) for v in hunt["sites"]],
                         [(4377, 5856587), (4378, 5856588), (4379, 5856589)])
        for v in hunt["sites"]:
            e = v["enemy"]
            self.assertEqual((e["nameId"], e["range"], e["scene"]), (3894, 5856600, 6))
            self.assertEqual(e["center"], [81.828, 117.198, 152.303])
        report, = route[-1]["sites"]
        self.assertEqual((report["actor"], report["eventAction"], report["scenes"], report["rewardScene"]),
                         (1012340, 26, [13, 14], 14))
        self.assertTrue(report["fade"])
        self.assertNotIn("move", report)
        self.assertFalse(report["clips"])

    def test_lookout_requires_real_object_and_both_distinct_enemies(self):
        _, route = self.reviewed(67987)
        hunt = route[3]
        t, = hunt["triggers"]
        self.assertEqual((t["actor"], t["instance"], t["eventAction"], t["scenes"]),
                         (2008157, 6845021, 50, [6, 7]))
        self.assertEqual([(s["actor"], s["instance"], s["enemy"]["nameId"], s["enemy"]["model"])
                          for s in hunt["sites"]], [(7553, 7021907, 2234, 0), (7554, 7005734, 6736, 1669)])
        for v in hunt["sites"]:
            e = v["enemy"]
            self.assertEqual((e["range"], e["scene"], e["center"]), (6845021, 7, t["position"]))
        self.assertEqual(route[-1], source(67987)[1][-1])

    def test_changed_sources_remain_blocked(self):
        for q in (67123, 67987):
            ctx, route = source(q)
            copy = deepcopy(ctx)
            copy["raw"]["scenes"][6]["steps"].clear()
            self.assertIsNone(patrol.bind(copy, route))
            route[-1]["sites"][0]["scenes"] = [13]
            self.assertIsNone(patrol.bind(ctx, route))
            with patch.object(patrol, "_bindings", return_value={}):
                self.assertIsNone(patrol.bind(*source(q)))

    def test_reject_edited_trigger_identity_death_count_and_reward(self):
        for q in (67123, 67987):
            ctx, route = source(q)
            result = patrol.bind(ctx, route)
            for key, bad in (("model", 1), ("human", 1), ("wave", 2), ("radius", 204), ("nameId", 5577)):
                forged = deepcopy(result[-2])
                forged["sites"][0]["enemy"][key] = bad
                self.assertFalse(patrol.matches(ctx, forged))
            forged = deepcopy(result[-2])
            forged["sites"].pop()
            self.assertFalse(patrol.matches(ctx, forged))
            timed = deepcopy(result[-1 if q == 67123 else -2])
            timed.get("triggers", timed["sites"])[0].pop("eventAction")
            self.assertFalse(patrol.matches(ctx, timed))

    @unittest.skipUnless((batch.ROOT.parent / "素材提取/named_tables/exd/Level.exh").is_file(),
                         "Optional local TC sheet export unavailable")
    def test_tc_layout_names_timing_and_all_four_human_appearances(self):
        import ambient_expansion as a

        a.check_headers()
        bases = a.tc.read(a.EXD, "BNpcBase", rows={4377, 4378, 4379, 7553, 7554, 8036})
        models = a.appearances(bases)
        known = a.load(a.DATA / "bnpc-models.json")["bases"]
        for actor, reference in ((4377, 4377), (4378, 4378), (4379, 4377), (7553, 7221)):
            self.assertEqual(models[actor], known[str(reference)])
        self.assertEqual(models[7553], models[8036])
        self.assertEqual([k for k in bases[7553] if bases[7553][k] != bases[8036][k]], ["Column11"])
        rows = a.tc.read(a.EXD, "Level", rows={5856600, 5856587, 5856588, 5856589, 6845021, 7021907, 7005734})
        names = a.tc.read(a.EXD, "BNpcName", rows={2234, 5577, 3894, 6736}, want={"Column0"})
        self.assertEqual(names[2234]["Column0"], names[5577]["Column0"])
        actions = a.tc.read(a.EXD, "EventAction", rows={26, 50})
        self.assertEqual([(actions[v]["Column0"], actions[v]["Column2"]) for v in (26, 50)],
                         [("救助", 2), ("張望", 5)])
        for q in (67123, 67987):
            hunt = patrol.bind(*source(q))[-2]
            for site in hunt["sites"]:
                e, base = site["enemy"], site["actor"]
                row, trigger = rows[site["instance"]], rows[e["range"]]
                self.assertEqual((row["Column5"], row["Column6"], row["Column9"]), (9, base, site["territory"]))
                self.assertAlmostEqual(row["Column3"], e["yaw"], delta=0.0001)
                self.assertEqual((models[base]["modelChara"], names[e["nameId"]]["Column0"]),
                                 (e["model"], e["name"]))
                self.assertEqual([trigger[f"Column{i}"] for i in (5, 6, 8, 9)],
                                 [49, 5000000, 67123, 397] if q == 67123 else [45, 2008157, 0, 612])
                if q == 67123:
                    self.assertEqual(e["radius"], trigger["Column4"])
                for i in range(3):
                    self.assertAlmostEqual(site["position"][i], row[f"Column{i}"], delta=0.001)
                    self.assertAlmostEqual(e["center"][i], trigger[f"Column{i}"], delta=0.001)


if __name__ == "__main__":
    unittest.main()
