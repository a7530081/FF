"""Focused checks for the intermediate MSQ compiler using supplied source rows."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

if __name__ == "__main__" or not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from msq_batch import context, ROOT
from msq_steps import make_steps


def _source(quest):
    data = context(ROOT, quest)
    # Keep mutations isolated from the compiler's caches. No item table is
    # needed for this compiler pass.
    return deepcopy({k: v for k, v in data.items() if k != "items"})


def _step(data, seq=1):
    return next(s for s in make_steps(data) if s["seq"] == seq)


def _event(data, seq=1):
    return next(s for s in data["dispatch"]["interactions"]
                if s["sequence"] == seq and s["completesStep"])


class IntermediateObjectives(unittest.TestCase):
    def assertClosed(self, step, reason=None):
        self.assertEqual((step["op"], step["sites"]), ("blocked", []))
        self.assertTrue(step["block"])
        if reason is not None:
            self.assertEqual(step["block"], reason)

    def test_exact_single_talk(self):
        result = make_steps(_source(70480))
        self.assertEqual(len(result), 1)
        step = result[0]
        self.assertEqual((step["seq"], step["op"], step["block"]), (1, "talk", ""))
        self.assertEqual(step["sites"], [
            dict(kind="npc", actor=1048134, instance=10415976, territory=1207,
                 position=[-2.936, -0.45, 2.186], scenes=[3], clips=[], fade=False)])

    def test_interaction_keeps_clip_and_exact_instance(self):
        ctx = _source(68028)
        step = _step(ctx)
        self.assertEqual(step["op"], "interact")
        self.assertEqual(step["sites"], [
            dict(kind="eobj", actor=2007834, instance=6790655, territory=614,
                 position=[487.074, 50.471, -115.011], scenes=[5], clips=[5], fade=False)])
        placement = ctx["definition"]["steps"][1]["targetEobj"][0]["levelRows"][0]
        placement["levelRow"] += 1
        self.assertClosed(_step(ctx), "placement-id")

    def test_no_implicit_skip_even_if_later_segment_is_supported(self):
        ctx = _source(65901)
        stages = make_steps(ctx)
        seqs = [s["seq"] for s in ctx["definition"]["steps"] if 0 < s["seq"] < 255]
        self.assertEqual([s["seq"] for s in stages], seqs)
        self.assertClosed(stages[0], "special-objective")
        self.assertClosed(stages[1], "deliver-item")
        self.assertEqual(stages[2]["op"], "talk")
        self.assertTrue(all(s["block"] for s in make_steps(_source(66726))))

    def test_original_guards_remain(self):
        for quest, seq, reason in [
            (67116, 1, "journey-required"), (67116, 3, "journey-required"),
            (67119, 2, "journey-required"), (65965, 1, "oath-object"),
            (68054, 2, "scene-movement"), (70454, 2, "scene-movement"),
            (70413, 1, "scene-branch"), (66897, 1, "instance-entry"),
            (67131, 3, "quest-battle"), (67123, 4, "kill"),
            (66992, 2, "mixed-targets"), (70909, 1, "scene-choice"),
            (67884, 3, "qualification-equip"), (68032, 5, "qualification-equip"),
            (68840, 2, "qualification-mount"), (68840, 3, "qualification-mount"),
            (69910, 6, "qualification-mount"), (70837, 4, "qualification-status"),
        ]:
            with self.subTest(quest=quest, seq=seq):
                self.assertClosed(_step(_source(quest), seq), reason)

    def test_order_alignment_alone_is_insufficient(self):
        ctx = _source(67133)
        self.assertEqual(_event(ctx)["confidence"], "order-dp")
        self.assertEqual(_step(ctx)["op"], "talk")
        for mode in ("conflict", "missing", "wrong-branch", "multiple"):
            with self.subTest(mode=mode):
                data = deepcopy(ctx)
                if mode == "conflict":
                    data["dispatch"]["e28"]["crossCheck"]["orderConsistent"] = False
                elif mode == "missing":
                    data["raw"]["hooks"].pop("IsAcceptEvent")
                elif mode == "wrong-branch":
                    data["raw"]["hooks"]["IsAcceptEvent"]["steps"][1]["condition"] += " and extra"
                else:
                    data["dispatch"]["interactions"].append(deepcopy(_event(data)))
                self.assertClosed(_step(data))

    def test_cross_table_mismatches_and_extra_actions_close_the_step(self):
        ctx = _source(70480)
        for mode in ("position", "actor", "ambiguous", "trigger", "next", "trade", "battle",
                     "extra", "script", "reused", "reply", "quantity", "scene"):
            with self.subTest(mode=mode):
                data = deepcopy(ctx)
                definition = data["definition"]["steps"][1]
                event = _event(data)
                target = definition["targetEnpc"][0]
                if mode == "position":
                    target["position"][1] += 1
                elif mode == "actor":
                    data["raw"]["defines"][event["actor"]["define"]]["value"] += 1
                elif mode == "ambiguous":
                    definition["targetEnpc"].append(deepcopy(target))
                elif mode == "trigger":
                    event["trigger"] = "kill"
                elif mode == "next":
                    event["nextSequenceOnComplete"] = 2
                elif mode == "trade":
                    event["handsOverItems"] = True
                elif mode == "battle":
                    event["startsQuestBattle"] = 53
                elif mode == "extra":
                    definition["eventActionId"] = 5
                elif mode == "script":
                    s = next(v for v in data["raw"]["scenes"] if v["scene"] == 3)
                    s["steps"][-1]["args"] = [1]
                elif mode == "reused":
                    data["dispatch"]["interactions"].append(dict(
                        sequence=255, scenes=deepcopy(event["scenes"])))
                elif mode == "reply":
                    event["scenes"][0]["returns"][0]["cond"] = "choice"
                elif mode == "quantity":
                    definition["todos"][0]["qty"] = 2
                elif mode == "scene":
                    event["playPlan"][0]["scene"] += 1
                self.assertClosed(_step(data))

    def test_invalid_identity_and_duplicate_sequence_are_rejected(self):
        data = _source(70480)
        data["raw"]["questId"] += 1
        with self.assertRaisesRegex(ValueError, "source-id"):
            make_steps(data)
        data = _source(70480)
        rows = data["definition"]["steps"]
        rows.insert(1, deepcopy(rows[1]))
        with self.assertRaisesRegex(ValueError, "invalid-steps"):
            make_steps(data)


if __name__ == "__main__":
    unittest.main()
