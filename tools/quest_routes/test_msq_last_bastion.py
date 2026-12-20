"""Offline provenance and negative cases for TC 69924. No host or game is started."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_last_bastion as bastion
from msq_sites import make_offer, make_report
from msq_steps import make_steps


class LastBastion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ctx = batch.context(batch.ROOT, 69924)
        cls.ctx = ctx
        cls.source = [make_offer(ctx), *make_steps(ctx), make_report(ctx)]

    def test_three_separate_ranges_with_two_deaths_each_and_no_event_item(self):
        before = deepcopy(self.source)
        route = bastion.bind(self.ctx, self.source)
        self.assertIsNotNone(route)
        self.assertEqual(self.source, before)
        self.assertIsNone(bastion.bind(self.ctx, route))
        self.assertFalse(batch.unbound_content(self.ctx, route))
        self.assertFalse(any(s["block"] for s in route))
        for stage in route:
            self.assertEqual(bastion.matches(self.ctx, stage), stage["seq"] in (1, 3, 6, 255))
        for seq, trigger, scene, placements in (
            (1, 8950763, 4, [(14084, 8950766), (14083, 8950767)]),
            (3, 8950774, 16, [(14082, 8950777), (14082, 8950778)]),
            (6, 8950789, 33, [(14081, 8950791), (14081, 8950792)]),
        ):
            hunt = route[seq]
            self.assertEqual(hunt["op"], "kill")
            self.assertNotIn("triggers", hunt)
            self.assertEqual([(v["actor"], v["instance"]) for v in hunt["sites"]], placements)
            self.assertEqual(route[seq+1], self.source[seq+1])
            for site in hunt["sites"]:
                e = site["enemy"]
                self.assertEqual((e["range"], e["scene"], e["wave"], e["counter"]), (trigger, scene, 1, ""))
                self.assertLess(e["radius"], 6)
                self.assertNotIn("subdueItem", e)
                self.assertEqual(e["model"], 548 if seq == 6 else 0)
                self.assertEqual("human" in e, seq != 6)
                self.assertEqual((e["nameId"], e["name"]), (10984, "被控制的帝國兵"))

    def test_report_movie_separate_from_alphinaud_and_reward(self):
        route = bastion.bind(self.ctx, self.source)
        self.assertEqual(route[10], self.source[10])
        self.assertEqual(route[10]["sites"][0]["scenes"], [53])
        final, = route[-1]["sites"]
        self.assertEqual((final["actor"], final["scenes"], final["clips"], final["rewardScene"]),
                         (1039892, [57, 58], [57], 58))
        self.assertEqual((final["move"]["territory"], final["move"]["pop"]), (958, 9036098))
        self.assertFalse(bastion.matches(self.ctx, self.source[-1]))
        final["rewardScene"] = 57
        self.assertFalse(bastion.matches(self.ctx, route[-1]))

    def test_duplicate_level_and_false_cross_credits_refused(self):
        route = bastion.bind(self.ctx, self.source)
        for seq in (3, 6):
            for bad in (route[seq]["sites"][0], route[1]["sites"][0]):
                forged = deepcopy(route[seq])
                forged["sites"][1] = deepcopy(bad)
                self.assertFalse(bastion.matches(self.ctx, forged))
        for field, replacement in (("radius", 102), ("range", 8950768), ("wave", 2),
                                   ("nameId", 10826), ("subdueItem", 2003231)):
            forged = deepcopy(route[1])
            forged["sites"][0]["enemy"][field] = replacement
            self.assertFalse(bastion.matches(self.ctx, forged))

    def test_missing_instance_or_report_proof_keeps_entire_route_closed(self):
        records = deepcopy(bastion._bindings(batch.ROOT)["69924"])
        del records["enemies"]["ENEMY3"]
        with patch.object(bastion, "_bindings", return_value={"69924": records}):
            self.assertIsNone(bastion.bind(self.ctx, self.source))
        with patch.object(bastion, "review_pops", return_value={}):
            self.assertIsNone(bastion.bind(self.ctx, self.source))
        raw = deepcopy(self.ctx["raw"])
        raw["scenes"][57]["steps"][1]["cutsceneIds"] = [2632]
        self.assertIsNone(bastion.bind(dict(self.ctx, raw=raw), self.source))
        changed = deepcopy(self.source)
        changed[7]["sites"][0]["actor"] = 1038761
        self.assertIsNone(bastion.bind(self.ctx, changed))

    @unittest.skipUnless((batch.ROOT.parent / "素材提取/named_tables/exd/Level.exh").is_file(),
                         "Optional local TC sheet export unavailable")
    def test_tc_native_ranges_placements_identity_and_return(self):
        import ambient_expansion as a

        a.check_headers()
        route = bastion.bind(self.ctx, self.source)
        sites = [e for n in (1, 3, 6) for e in route[n]["sites"]]
        ids = {s["instance"] for s in sites} | {s["enemy"]["range"] for s in sites} | {9036098}
        self.assertEqual(len(ids), 10)
        levels = a.tc.read(a.EXD, "Level", rows=ids)
        bases = a.tc.read(a.EXD, "BNpcBase", rows={s["actor"] for s in sites})
        models = a.appearances(bases)
        for site in sites:
            base, enemy = site["actor"], site["enemy"]
            trigger, placed = levels[enemy["range"]], levels[site["instance"]]
            self.assertEqual([trigger[f"Column{i}"] for i in (5, 6, 8, 9)], [49, 5000000, 69924, 958])
            self.assertAlmostEqual(trigger["Column4"], enemy["radius"], delta=0.000001)
            self.assertEqual([placed[f"Column{i}"] for i in (5, 6, 9)], [9, base, 958])
            self.assertEqual((models[base]["modelType"], models[base]["modelChara"]), (1, enemy["model"]))
            self.assertEqual(len(models[base]["customize26"]), 26)
            for i in range(3):
                self.assertAlmostEqual(enemy["center"][i], trigger[f"Column{i}"], delta=0.00001)
                self.assertAlmostEqual(site["position"][i], placed[f"Column{i}"], delta=0.001)
        pin = route[-1]["sites"][0]["move"]
        self.assertEqual(levels[pin["pop"]]["Column5"], 40)
        for i in range(3):
            self.assertAlmostEqual(pin["position"][i], levels[pin["pop"]][f"Column{i}"], delta=0.001)


if __name__ == "__main__":
    unittest.main()
