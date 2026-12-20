"""Sequence-level checks for the keystone, Kienkan and conference contacts."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_sequence_contacts as contacts
import msq_sites
import msq_steps


def sample():
    ctx = batch.context(batch.ROOT, 68684)
    stages = [msq_sites.make_offer(ctx), *msq_steps.make_steps(ctx), msq_sites.make_report(ctx)]
    return ctx, stages


class SequenceContacts(unittest.TestCase):
    def test_complete_route_preserves_native_actions_and_both_guards(self):
        ctx, stages = sample()
        self.assertEqual(stages[3], batch.blocked(3, "scene-unbound"))
        records = [ctx[key] for key in ("story", "definition", "raw", "dispatch")]
        before = deepcopy([records, stages])
        result = contacts.bind_sequence(ctx, stages)
        self.assertEqual(before, [records, stages])
        row = batch.compile_row(ctx, batch.providers())
        self.assertEqual(row["steps"], result)
        self.assertEqual((row["rewards"]["block"], row["rewards"]["gil"]), ("", 2490))
        self.assertEqual([v["sites"][0]["scenes"] for v in result],
                         [[0, 1], [3, 4], [6], [8], [16], [24, 25], [30]])
        self.assertEqual([n for v in result for n in v["sites"][0]["clips"]], [4, 25])
        self.assertEqual([v["seq"] for v in result], [0, 1, 2, 3, 4, 5, 255])
        self.assertFalse(batch.unbound_content(ctx, result))
        for i in (0, 2, 4, 6):
            self.assertEqual(stages[i], result[i])
        gate = result[3]["departure"]
        room, = result[3]["sites"]
        self.assertEqual((gate["actor"], gate["territory"], gate["instance"], gate["scenes"]),
                         (1024974, 759, 7226675, [15]))
        self.assertEqual(gate["move"], dict(territory=744, pop=7226900,
                                             position=[-0.156, 0.0, 16.242], yaw=3.14159265))
        self.assertFalse(gate["fade"])
        self.assertTrue(room["fade"])
        self.assertEqual((room["actor"], room["territory"]), (1026469, 744))
        self.assertNotIn("move", room)
        meeting, = result[5]["sites"]
        self.assertEqual((meeting["actor"], meeting["prompt"], meeting["clips"]), (1024065, "normal", [25]))
        self.assertEqual(meeting["move"], dict(territory=621, pop=7587642,
                                                position=[774.625, 80.0, 441.017], yaw=-2.79324919))
        script = Counter(z["scene"] for z in ctx["raw"]["scenes"])
        played = []
        for step, stage in zip(ctx["definition"]["steps"], result, strict=True):
            batch.validate_stage(step, stage, script)
            if "departure" in stage:
                played.extend(stage["departure"]["scenes"])
            played.extend(stage["sites"][0]["scenes"])
        self.assertEqual(len(played), len(set(played)))
        for handler in ctx["raw"]["scenes"]:
            if any(v["kind"] not in msq_steps._PRESENTATION or v["method"] == "PlayCutScene"
                   for v in handler["steps"]):
                self.assertIn(handler["scene"], played)

    def test_requires_the_original_gap_and_unchanged_neighbors(self):
        ctx, original = sample()
        for fault in ("reason", "reward", "order", "extra", "earlier", "next", "gate", "second-gap"):
            with self.subTest(fault=fault):
                steps = deepcopy(original)
                if fault == "reason":
                    steps[3]["block"] = "scene-gap"
                elif fault == "reward":
                    steps[-1]["sites"][0]["instance"] += 1
                elif fault == "order":
                    steps[1], steps[3] = steps[3], steps[1]
                elif fault == "extra":
                    steps[5]["sites"][0]["scenes"].insert(0, 24)
                elif fault == "earlier":
                    steps[1]["sites"][0]["scenes"].append(4)
                elif fault == "next":
                    steps[4]["sites"][0]["actor"] += 1
                elif fault == "gate":
                    steps[3]["departure"] = steps[2]["sites"][0]
                else:
                    steps[2] = batch.blocked(2, "scene-unbound")
                self.assertIsNone(contacts.bind_sequence(ctx, steps))
        self.assertIsNone(contacts.bind_sequence(ctx, contacts.bind_sequence(ctx, original)))

    def test_missing_film_cancel_reply_or_gate_text_is_closed(self):
        ctx, stages = sample()
        for n, method in ((3, "Talk"), (4, "PlayCutScene"), (8, "FadeOut"), (15, "YesNo"),
                          (15, "return"), (24, "SystemTalk"), (24, "CancelEventScene"),
                          (25, "PlayCutScene"), (30, "QuestCompleted")):
            with self.subTest(scene=n, method=method):
                altered = dict(ctx, raw=deepcopy(ctx["raw"]))
                ops = altered["raw"]["scenes"][n]["steps"]
                ops.remove(next(v for v in ops if v["method"] == method))
                self.assertIsNone(contacts.bind_sequence(altered, stages))

    def test_listener_dispatch_and_item_conflicts_are_closed(self):
        ctx, stages = sample()
        for fault in ("extra-objective", "listener", "guard", "assignment", "ambient", "movie", "battle"):
            with self.subTest(fault=fault):
                c = dict(ctx)
                for key in ("raw", "definition", "story", "dispatch"):
                    c[key] = deepcopy(ctx[key])
                if fault == "extra-objective":
                    c["definition"]["steps"][3]["tradeItems"] = [1]
                elif fault == "listener":
                    c["story"]["objectives"]["sequences"][3]["listeners"][-1]["role"] = "target"
                elif fault == "guard":
                    c["raw"]["scenes"][24]["steps"][-2]["condition"] = "ret#8 == true"
                elif fault == "assignment":
                    next(v for v in c["dispatch"]["interactions"] if v["headScene"] == 24)["completesStep"] = True
                elif fault == "ambient":
                    c["raw"]["scenes"][14]["steps"].insert(0, dict(method="SetWork"))
                elif fault == "movie":
                    c["raw"]["scenes"][25]["steps"][3]["cutsceneIds"] = [1817]
                else:
                    c["story"]["content"]["questBattles"] = [1]
                self.assertIsNone(contacts.bind_sequence(c, stages))

    def test_marker_layer_and_facing_must_match(self):
        ctx, stages = sample()
        points = contacts.land.review_pops(ctx)
        for pop in (7226900, 7587642):
            for index in (2, 4):
                with self.subTest(pop=pop, index=index):
                    data = deepcopy(points)
                    pin = list(data[pop]["pin"])
                    pin[index] = "OTHER" if index == 2 else 0
                    data[pop]["pin"] = tuple(pin)
                    with patch.object(contacts.land, "review_pops", return_value=data):
                        self.assertIsNone(contacts.bind_sequence(ctx, stages))

    def test_other_native_objectives_cannot_be_treated_as_a_contact(self):
        for q, scene, method in ((68828, 5, "Snipe"), (67142, 5, "YesNoQuestBattle"), (68874, 8, "Inventory")):
            with self.subTest(q=q):
                ctx = batch.context(batch.ROOT, q)
                self.assertIn(method, [op["method"] for op in ctx["raw"]["scenes"][scene]["steps"]])
                stages = [msq_sites.make_offer(ctx), *msq_steps.make_steps(ctx), msq_sites.make_report(ctx)]
                self.assertIsNone(contacts.bind_sequence(ctx, stages))


if __name__ == "__main__":
    unittest.main()
