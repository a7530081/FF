"""Focused transit proofs. Only synthetic journal entries and local TC assets."""
from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_sites as sites
import msq_steps as steps
import msq_transit_contacts as transit


def fixture(qid):
    ctx = batch.context(batch.ROOT, qid)
    return ctx, [sites.make_offer(ctx), *steps.make_steps(ctx), sites.make_report(ctx)]


class TransitContacts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = spec_from_file_location("transit_runtime", batch.ROOT / "work/original-client-run/msq_runtime.py")
        cls.rt = module_from_spec(spec)
        spec.loader.exec_module(cls.rt)

    def test_compiler_keeps_gates_recovery_and_all_arrival_films(self):
        adapters = batch.providers()
        others = tuple(b for b in steps.REVIEWED_BINDERS if b is not transit.bind)
        with patch.object(steps, "REVIEWED_BINDERS", (*others, transit.bind)):
            for qid, seq, actor, zone, pop, marker, movie, retry in (
                (67126, 2, 1012353, 401, 5858677, 5858677, 6, 7),
                (70433, 2, 1047509, 1189, 10306941, 10306978, 10, 11),
                (69183, 4, 1030333, 818, 7954162, 10810334, 24, 30),
                (69318, 2, 1033888, 351, 8401635, 8370947, 12, 13),
            ):
                with self.subTest(qid=qid):
                    ctx, original = fixture(qid)
                    snapshot = deepcopy((ctx, original))
                    route = transit.bind(ctx, original)
                    self.assertEqual(snapshot, (ctx, original))
                    self.assertIsNotNone(route)
                    row = batch.compile_row(ctx, adapters)
                    self.rt._validate_row(row)
                    self.assertEqual(row["steps"], route)
                    self.assertEqual({k: row[k] for k in batch.criteria(ctx)}, batch.criteria(ctx))
                    self.assertEqual(row["rewards"], adapters[2].make_rewards(ctx))
                    self.assertFalse(batch.unbound_content(ctx, route))
                    start = route[seq-1]["sites"][0]
                    entry, gate = route[seq]["sites"][0], route[seq]["departure"]
                    self.assertEqual((entry["actor"], entry["instance"], entry["territory"]), (5020000, marker, zone))
                    self.assertEqual((gate["actor"], gate["scenes"], gate["move"]["pop"]), (actor, [retry], pop))
                    self.assertEqual(gate["move"], start["move"])
                    self.assertEqual((entry["scenes"], entry["clips"], entry["fade"]), ([movie], [movie], False))

                    # Only an eligible traveller in the destination territory can enter.
                    active = {qid: dict(slot=0, seq=seq, vars=[0]*6)}
                    mirror = SimpleNamespace(active=active, job_id=19, level=row["level"], completed=set(row["previous"]))
                    flow = SimpleNamespace(mirror=mirror, scene_docs=True, table=SimpleNamespace(territory=zone))
                    runtime = self.rt.MsqRuntime({qid: row})
                    with patch.dict(self.rt.os.environ, {k: "1" for k in self.rt.GATES}):
                        self.assertEqual(runtime._arrival_candidate(flow), (qid, route[seq]))
                        self.assertIsNone(runtime._arrival_candidate(flow, within=True))
                        flow.table.territory = gate["territory"]
                        self.assertIsNone(runtime._arrival_candidate(flow))
                        flow.table.territory = zone
                        mirror.level -= 1
                        self.assertIsNone(runtime._arrival_candidate(flow))
                        mirror.level += 1
                        mirror.completed.clear()
                        self.assertIsNone(runtime._arrival_candidate(flow))

    def test_airship_prompt_balloon_menu_and_ocular_are_distinct(self):
        airship = transit.bind(*fixture(67126))
        balloon = transit.bind(*fixture(70433))
        ocular = transit.bind(*fixture(69318))
        self.assertEqual(airship[1]["sites"][0]["prompt"], "direct")
        self.assertEqual(airship[2]["sites"][0]["position"], airship[1]["sites"][0]["move"]["position"])
        self.assertEqual(balloon[1]["sites"][0]["scenes"], [3, 4])
        self.assertNotIn("prompt", balloon[1]["sites"][0])
        clerk, target = ocular[1]["departure"], ocular[1]["sites"][0]
        self.assertEqual((clerk["actor"], clerk["scenes"], clerk["move"]["territory"]), (1030533, [10], 844))
        self.assertEqual((target["scenes"], target["prompt"], target["move"]["territory"]), ([3], "normal", 351))
        self.assertEqual(ocular[-1]["sites"][0]["scenes"], [23])

    def test_bystanders_do_not_credit_either_rock_or_transit(self):
        ctx, stages = fixture(69183)
        route = transit.bind(ctx, stages)
        self.assertEqual((route[2]["counter"], route[2]["op"]), ("UI8AH", "wait"))
        self.assertEqual([(v["instance"], v["flag"], v["scenes"], v["eventAction"]) for v in route[2]["sites"]],
                         [(7950474, "UI8BH", [8, 9], 2), (7950477, "UI8AL", [10, 11], 2)])
        self.assertTrue(transit.matches(ctx, route[4]))
        missing = deepcopy(route[4])
        del missing["departure"]
        with self.assertRaises(ValueError):
            self.rt._validate_stage(69183, missing)
        for n in range(25, 30):
            altered = deepcopy(route[4])
            altered["departure"]["scenes"] = [n]
            self.assertFalse(transit.matches(ctx, altered))
            with self.assertRaises(ValueError):
                self.rt._validate_stage(69183, altered)

    def test_false_landings_targets_and_changed_sources_are_rejected(self):
        for qid in (67126, 70433, 69183, 69318):
            with self.subTest(qid=qid):
                ctx, original = fixture(qid)
                seq = 4 if qid == 69183 else 2
                route = transit.bind(ctx, original)
                wrong = deepcopy(route[seq])
                wrong["departure"]["actor"] += 1
                self.assertFalse(transit.matches(ctx, wrong))
                wrong = deepcopy(route[seq-1])
                wrong["sites"][0]["move"]["position"][0] += 1.0
                self.assertFalse(transit.matches(ctx, wrong))
                pins = transit.review_pops(ctx)
                entry = list(pins.values())[-1]
                entry["pin"] = (*entry["pin"][:-1], 0.0)
                with patch.object(transit, "review_pops", return_value=pins):
                    self.assertIsNone(transit.bind(ctx, original))
                altered = deepcopy(ctx)
                altered["raw"]["hooks"]["IsAcceptEvent"]["steps"].pop()
                self.assertIsNone(transit.bind(altered, original))
                self.assertIsNone(transit.bind(ctx, original[:-1]))

    def test_ocular_gate_cannot_return_to_another_territory(self):
        ctx, original = fixture(69318)
        stage = transit.bind(ctx, original)[1]
        self.assertTrue(transit.matches(ctx, stage))
        missing = deepcopy(stage)
        del missing["departure"]
        with self.assertRaises(ValueError):
            self.rt._validate_stage(69318, missing)
        for field, value in (("pop", 8011414), ("territory", 819)):
            wrong = deepcopy(stage)
            wrong["sites"][0]["move"][field] = value
            self.assertFalse(transit.matches(ctx, wrong))
            with self.assertRaises(ValueError):
                self.rt._validate_stage(69318, wrong)


if __name__ == "__main__":
    unittest.main()
