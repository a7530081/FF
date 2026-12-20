"""Offline checks for the TC wounded-soldier and fire-spore action sequences."""

from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_rescue_wait as rescue
from msq_batch import ROOT, context, unbound_content
from msq_sites import make_offer, make_report
from msq_steps import make_steps


def source(q):
    ctx = context(ROOT, q)
    return ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)]


class RescueWait(unittest.TestCase):
    def test_initial_treatment_and_counter_only(self):
        for q, seq, zone, action, actors, instances, pairs in (
            (68074, 2, 620, 35, [1020623, 1023834, 1023835], [6858773, 7021967, 7021968],
             [[12, 13], [15, 16], [18, 19]]),
            (69143, 1, 813, 72, [1030312, 1030313, 1030314], [7934336, 7934337, 7934338],
             [[5, 6], [8, 9], [11, 12]]),
        ):
            with self.subTest(q=q):
                ctx, route = source(q)
                before = deepcopy(route)
                stage = rescue.resolve(ctx, route)
                self.assertEqual((stage["op"], stage["seq"], stage["counter"]), ("wait", seq, "UI8AL"))
                self.assertTrue(rescue.matches(ctx, stage))
                self.assertIsNone(rescue.followup(ctx, route))
                self.assertEqual(route, before)
                self.assertEqual(rescue.bind(ctx, route), [*route[:seq], stage, *route[seq+1:]])
                self.assertFalse(unbound_content(ctx, rescue.bind(ctx, route)))
                self.assertEqual([(s["actor"], s["instance"], s["scenes"]) for s in stage["sites"]],
                                 list(zip(actors, instances, pairs)))
                self.assertTrue(all(s["kind"] == "npc" and s["eventAction"] == action and s["territory"] == zone
                                    and "flag" not in s and not s["fade"] and not s["clips"] for s in stage["sites"]))

    def test_spore_flags_and_last_object_are_distinct(self):
        ctx, route = source(68851)
        before = deepcopy(route)
        first, last = rescue.resolve(ctx, route), rescue.followup(ctx, route)
        self.assertEqual(route, before)
        self.assertEqual(rescue.bind(ctx, route), [route[0], first, route[2], last, *route[4:]])
        self.assertEqual((first["seq"], first["counter"], first["op"]), (1, "UI8AH", "wait"))
        self.assertEqual([(s["actor"], s["instance"], s["scenes"], s["flag"], s["eventAction"])
                          for s in first["sites"]], [(2009830, 7929791, [2, 3], "UI8BL", 3),
                                                     (2009831, 7929792, [4, 5], "UI8AL", 3),
                                                     (2009832, 7929794, [6, 7], "UI8BH", 3)])
        self.assertEqual(last, dict(seq=3, op="wait", block="", sites=[
            dict(route[3]["sites"][0], scenes=[10, 11], eventAction=1)]))
        self.assertEqual(last["sites"][0]["actor"], 2009833)
        self.assertTrue(all(s["kind"] == "eobj" and s["territory"] == 816
                            for s in first["sites"] + last["sites"]))
        self.assertTrue(rescue.matches(ctx, first) and rescue.matches(ctx, last))
        self.assertFalse(rescue.matches(ctx, route[3]))
        self.assertFalse(rescue.matches(ctx, dict(last, sites=[dict(last["sites"][0], eventAction=True)])))

    def test_reject_repeats_wrong_actions_flags_and_shortcuts(self):
        for q, edits in (
            (68074, [dict(scenes=[13, 14]), dict(scenes=[12, 31]), dict(eventAction=72), dict(flag="UI8BL")]),
            (69143, [dict(scenes=[5, 7]), dict(instance=7934337), dict(actor=1030313), dict(eventAction=35)]),
            (68851, [dict(scenes=[2, 4]), dict(flag="UI8AL"), dict(eventAction=1), dict(kind="npc")]),
        ):
            ctx, route = source(q)
            stage = rescue.resolve(ctx, route)
            for edit in edits:
                with self.subTest(q=q, edit=edit):
                    bad = deepcopy(stage)
                    bad["sites"][0].update(edit)
                    self.assertFalse(rescue.matches(ctx, bad))
            for change in (dict(sites=stage["sites"][:-1]), dict(sites=stage["sites"][::-1]),
                           dict(seq=3), dict(counter="UI8BH")):
                self.assertFalse(rescue.matches(ctx, dict(stage, **change)))

    def test_refuse_partial_replacement_on_source_drift(self):
        for q, edit in ((68074, "witness"), (69143, "announce"), (69143, "counter"),
                        (68851, "action"), (68851, "empty"), (68851, "tail"), (68851, "handoff")):
            with self.subTest(q=q, edit=edit):
                ctx, route = source(q)
                raw = ctx["raw"]
                calls = {s["scene"]: s["steps"] for s in raw["scenes"]}
                if edit == "witness":
                    calls[33].clear()
                elif edit == "announce":
                    raw["hooks"]["IsAnnounce"]["steps"].clear()
                elif edit == "counter":
                    ctx["definition"]["steps"][1]["counters"][0]["max"] = 2
                elif edit == "action":
                    raw["defines"]["EVENTACTION1"]["value"] = 3
                elif edit == "empty":
                    calls[4][0]["args"] = [1]
                elif edit == "tail":
                    calls[11].clear()
                else:
                    route[3]["sites"][0]["instance"] += 1
                before = deepcopy(route)
                self.assertIsNone(rescue.bind(ctx, route))
                self.assertIsNone(rescue.resolve(ctx, route))
                self.assertIsNone(rescue.followup(ctx, route))
                self.assertEqual(route, before)

    def test_layout_evidence_is_required_even_with_unchanged_script(self):
        for q, zone, key, instance in ((68074, 620, "npcs", 7021968), (69143, 813, "npcs", 7934336),
                                       (68851, 816, "eobjs", 7929795)):
            with self.subTest(q=q):
                ctx, route = source(q)
                table = json.loads(rescue._zone_file(ctx, zone)[0].read_bytes())
                row, = (v for v in table[key] if v["instanceId"] == instance)
                row["layer"] = "wrong-layer"
                path = Mock()
                path.read_bytes.return_value = json.dumps(table).encode()
                with patch.object(rescue, "_zone_file", return_value=(path,)):
                    self.assertIsNone(rescue.bind(ctx, route))

    def test_out_of_scope(self):
        self.assertIsNone(rescue.resolve({"id": 68821}, []))
        self.assertFalse(rescue.matches({"id": 68821}, {"op": "wait"}))


if __name__ == "__main__":
    unittest.main()
