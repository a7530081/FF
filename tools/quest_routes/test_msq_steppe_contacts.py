"""Local, static checks for the steppe and the Ruby Sea routes."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
from msq_sites import make_offer, make_report
import msq_steppe_contacts as provider
from msq_steps import make_steps


class SteppeContacts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contexts, cls.original, cls.routes = {}, {}, {}
        for q in (68036, 68046, 68048, 68609):
            ctx = cls.contexts[q] = batch.context(batch.ROOT, q)
            route = cls.original[q] = [make_offer(ctx), *make_steps(ctx), make_report(ctx)]
            cls.routes[q] = provider.bind(ctx, deepcopy(route))

    def test_complete_route_replay(self):
        for q in (68036, 68048, 68609):
            with self.subTest(quest=q):
                ctx, original, route = self.contexts[q], self.original[q], self.routes[q]
                before = deepcopy(original)
                self.assertIsNotNone(route)
                self.assertEqual(provider.bind(ctx, original), route)
                self.assertEqual(original, before)
                self.assertFalse(any(stage["block"] for stage in route))
                self.assertFalse(batch.unbound_content(ctx, route))
                for old, stage in zip(original, route, strict=True):
                    changed = stage["seq"] in (1, 2, 3) or stage["seq"] == 255 and q == 68609
                    self.assertEqual(old != stage, changed)
                    self.assertEqual(provider.matches(ctx, stage), changed)

    def test_visits_use_first_dialogue_and_independent_layouts(self):
        for q, seq, expected in (
            (68036, 1, [(1019355, 6665361, [4]), (1019353, 6665085, [6]), (1019349, 6665075, [8])]),
            (68048, 3, [(1019321, 6841542, [9]), (1019320, 6841541, [11]), (1019322, 6841543, [13])]),
        ):
            stage = self.routes[q][seq]
            self.assertEqual((stage["op"], stage["counter"]), ("talk", "UI8AL"))
            self.assertEqual([(t["actor"], t["instance"], t["scenes"]) for t in stage["sites"]], expected)
            for change in (dict(scenes=[expected[0][2][0]+1]), dict(instance=expected[1][1])):
                altered = deepcopy(stage)
                altered["sites"][0].update(change)
                self.assertFalse(provider.matches(self.contexts[q], altered))

    def test_mol_answer_does_not_credit_decoys(self):
        talk, say, report = self.routes[68036][2:]
        self.assertEqual(talk["sites"][0]["scenes"], [13])
        site, = say["sites"]
        self.assertEqual((say["op"], site["actor"], site["instance"]), ("say", 1020281, 6829581))
        self.assertEqual((site["sayHint"], site["scenes"], site["sayText"], site["sayMode"],
                          site["sayBit"], site["sayRadius"]), (21, [22], "你是模兒族的嗎", "include", 1, 1))
        self.assertEqual(site["instance"], report["sites"][0]["instance"])
        for changes in (dict(actor=1019360, scenes=[25], sayBit=2), dict(actor=1019376, scenes=[28], sayBit=3),
                        dict(sayText="模兒族"), dict(sayRadius=204), dict(scenes=[21])):
            self.assertFalse(provider.matches(self.contexts[68036], dict(say, sites=[dict(site, **changes)])))

    def test_sadu_film_and_gosetsu(self):
        ctx, route = self.contexts[68048], self.routes[68048]
        self.assertEqual(batch.unbound_content(ctx, self.original[68048]), "unbound-clip")
        sadu, gosetsu = (v["sites"][0] for v in route[1:3])
        self.assertEqual((sadu["actor"], sadu["instance"], sadu["scenes"], sadu["clips"]),
                         (1021611, 6865969, [4], [4]))
        self.assertEqual((gosetsu["actor"], gosetsu["instance"], gosetsu["scenes"]), (1021613, 6865970, [8]))
        self.assertFalse(provider.matches(ctx, dict(route[1], sites=[dict(sadu, clips=[], scenes=[6])])))

    def test_ship_inspections_and_gate(self):
        route, ctx = self.routes[68609], self.contexts[68609]
        first, ship, last, report = route[1:]
        self.assertEqual([(v["sites"][0]["scenes"], v["sites"][0]["fade"]) for v in (first, last)],
                         [([6], True), ([19], True)])
        self.assertEqual((ship["op"], ship["counter"]), ("wait", "UI8AL"))
        self.assertEqual([(s["actor"], s["instance"], s["eventAction"], s["scenes"]) for s in ship["sites"]],
                         [(2009420, 7276308, 3, [7, 8]), (2009469, 7344522, 1, [9, 10])])
        gate = report["departure"]
        self.assertEqual((gate["actor"], gate["instance"], gate["territory"], gate["scenes"], gate["fade"]),
                         (1024974, 7226675, 759, [37], False))
        self.assertEqual(gate["move"], dict(territory=744, pop=7226900, position=[-.156, 0., 16.242], yaw=3.14159265))
        self.assertEqual(report["sites"], self.original[68609][-1]["sites"])
        for changes in (dict(instance=7247173), dict(eventAction=1), dict(scenes=[9, 10])):
            altered = deepcopy(ship)
            altered["sites"][0].update(changes)
            self.assertFalse(provider.matches(ctx, altered))
        self.assertFalse(provider.matches(ctx, dict(report, departure=dict(gate, actor=1025354, scenes=[5]))))

    def test_incomplete_action_mapping_and_source_drift_stay_closed(self):
        self.assertIsNone(self.routes[68046])
        self.assertFalse(provider.matches(self.contexts[68046], self.original[68046][2]))
        for q in (68036, 68048, 68609):
            ctx, original = self.contexts[q], self.original[q]
            changed = deepcopy(original)
            changed[0]["sites"][0]["scenes"] = [1]
            self.assertIsNone(provider.bind(ctx, changed))
            self.assertIsNone(provider.bind(ctx, original[:-1]))
            script = deepcopy(ctx["raw"])
            script["scenes"][4]["steps"] = []
            self.assertIsNone(provider.bind(dict(ctx, raw=script), original))
            self.assertFalse(provider.matches(ctx, dict(self.routes[q][1], seq=True)))


if __name__ == "__main__":
    unittest.main()
