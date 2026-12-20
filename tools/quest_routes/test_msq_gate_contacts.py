"""Two local TC routes only. No client, host, character or network."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_gate_contacts as gates
import msq_sites as sites
from msq_steps import make_steps


def source(quest):
    ctx = batch.context(batch.ROOT, quest)
    return ctx, [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)]


class GateContacts(unittest.TestCase):
    def test_compiler_and_stage_contract(self):
        for quest in (68502, 70274):
            with self.subTest(quest=quest):
                ctx, base = source(quest)
                before = deepcopy(base)
                route = gates.bind(ctx, base)
                self.assertIsNotNone(route)
                self.assertEqual(base, before)
                self.assertIsNone(gates.bind(ctx, route))
                self.assertFalse(any(s["block"] for s in route) or batch.unbound_content(ctx, route))
                self.assertEqual([a["seq"] for a, b in zip(route, base, strict=True) if a != b], [1, 3, 4])
                self.assertEqual([s["seq"] for s in route if gates.matches(ctx, s)], [1, 3, 4])
                row = batch.compile_row(ctx, batch.providers())
                self.assertEqual(row["steps"], route)
                self.assertFalse(row["rewards"]["block"])
                self.assertEqual(route[-1]["op"], "complete")
                base[1] = route[1]
                self.assertIsNone(gates.bind(ctx, base))

    def test_prompts_landings_and_existing_destination(self):
        for quest, entrance, dest, after in (
            (68502, (621, 1024113, 7074683, [4], "direct", False, 7080999), (738, 1024114, 7080992), (621, 7074693)),
            (70274, (958, 1045435, 9843645, [7], "normal", True, 9906221), (1160, 1045769, 9995091), (1160, 10034471)),
        ):
            with self.subTest(quest=quest):
                ctx, base = source(quest)
                route = gates.bind(ctx, base)
                first, = route[1]["sites"]
                second, = route[2]["sites"]
                move = route[4]["sites"][0]["move"]
                self.assertEqual((first["territory"], first["actor"], first["instance"], first["scenes"],
                                  first["prompt"], first["fade"], first["move"]["pop"]), entrance)
                self.assertEqual((first["move"]["territory"], second["actor"], second["instance"]), dest)
                self.assertEqual(second["territory"], dest[0])
                self.assertEqual((move["territory"], move["pop"]), after)
                if quest == 70274:
                    self.assertEqual((route[5]["sites"][0]["territory"], route[5]["sites"][0]["clips"]), (958, [42]))

    def test_only_first_speeches_and_progress_objects_count(self):
        for quest, counter, targets in (
            (68502, "UI8AH", [(2009058, 7080997, [12, 13], 54, "UI8BH"),
                              (1024118, 7080996, [14], None, "UI8AL")]),
            (70274, "", [(2013350, 9878032, [20, 21], 7, "UI8BH"), (2013351, 9878033, [22, 23], 54, "UI8BH"),
                         (1045492, 9878054, [24], None, "UI8AL"), (1045493, 9878055, [26], None, "UI8AL")]),
        ):
            with self.subTest(quest=quest):
                ctx, base = source(quest)
                stage = gates.bind(ctx, base)[3]
                self.assertEqual((stage["op"], stage["counter"]), ("mixed", counter))
                self.assertEqual([(v["actor"], v["instance"], v["scenes"], v.get("eventAction"), v["flag"])
                                  for v in stage["sites"]], targets)
                self.assertFalse(any(v["clips"] or v["fade"] or "move" in v for v in stage["sites"]))
                script = Counter(v["scene"] for v in ctx["raw"]["scenes"])
                with self.assertRaises(ValueError):
                    batch.validate_stage(ctx["definition"]["steps"][3], stage, script)

    def test_no_substitution_of_prompt_contact_or_landing(self):
        for quest, changes in (
            (68502, [(1, 0, dict(scenes=[6])), (1, 0, dict(prompt="normal")), (3, 0, dict(instance=7081707)),
                     (3, 0, dict(actor=2009059)), (3, 1, dict(scenes=[15])), (3, 1, dict(actor=1024113))]),
            (70274, [(1, 0, dict(fade=1)), (3, 0, dict(eventAction=54)), (3, 1, dict(flag="UI8AL")),
                     (3, 2, dict(scenes=[26])), (3, 3, dict(scenes=[27]))]),
        ):
            ctx, base = source(quest)
            route = gates.bind(ctx, base)
            for seq, index, attrs in changes + [(4, 0, dict(move=route[1]["sites"][0]["move"]))]:
                with self.subTest(quest=quest, seq=seq, attrs=attrs):
                    stage = deepcopy(route[seq])
                    stage["sites"][index].update(attrs)
                    self.assertFalse(gates.matches(ctx, stage))
            self.assertFalse(gates.matches(ctx, dict(route[1], seq=True)))
            self.assertFalse(gates.matches(ctx, dict(route[3], sites=route[3]["sites"][:-1])))

    def test_gate_refuses_a_changed_cancellation(self):
        for quest, n in ((68502, 4), (70274, 7)):
            ctx, base = source(quest)
            calls = sites._script(ctx)
            cancel, = (v for v in calls[n] if v["method"] == "CancelEventScene")
            cancel["condition"] = "true"
            with self.assertRaises(ValueError):
                gates._gate(ctx, calls, list(base))
            self.assertIsNone(gates.bind(ctx, base))

    def test_guard_counter_and_missing_marker_fail_closed(self):
        for quest in (68502, 70274):
            ctx, base = source(quest)
            with patch.object(gates, "review_pops", return_value={}):
                self.assertIsNone(gates.bind(ctx, base))
            checks = ctx["raw"]["hooks"]["IsAnnounce"]["steps"]
            op, = (v for v in checks if "== SEQ_3 and p3 == EOBJECT0 and " in v.get("condition", ""))
            op["condition"] = op["condition"].replace("UI8BH", "UI8AL")
            with self.assertRaises(ValueError):
                gates._contacts(ctx, sites._script(ctx))
            self.assertIsNone(gates.bind(ctx, base))

    def test_unrelated_route_and_partial_inputs_stay_closed(self):
        ctx, base = source(68864)
        self.assertIsNone(gates.bind(ctx, base))
        self.assertFalse(gates.matches(ctx, base[1]))
        ctx, base = source(68502)
        self.assertIsNone(gates.bind(ctx, base[:-1]))
        self.assertIsNone(gates.bind(dict(ctx, id=68502.0), base))
        self.assertIsNone(gates.bind(dict(ctx, root=ctx["root"].parent), base))
        self.assertFalse(gates.matches(ctx, None))

    def test_moved_machine_cannot_borrow_the_engineers_position(self):
        ctx, base = source(68502)
        table = gates.json.loads(sites._zone_file(ctx, 738)[0].read_bytes())
        obj, = (v for v in table["eobjs"] if v["eobjBaseId"] == 2009058)
        tech, = (v for v in table["npcs"] if v["enpcBaseId"] == 1020517)
        obj["position"] = tech["position"]
        with patch.object(gates, "json") as decoded:
            decoded.loads.return_value = table
            self.assertIsNone(gates.bind(ctx, base))


if __name__ == "__main__":
    unittest.main()
