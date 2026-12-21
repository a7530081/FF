"""Read-only checks for natural field kills and their report scenes."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_sites as sites
import msq_steps as steps
import msq_wild as wild


def sample(q):
    ctx = batch.context(batch.ROOT, q)
    return ctx, [sites.make_offer(ctx), *steps.make_steps(ctx), sites.make_report(ctx)]


class WildEvidence(unittest.TestCase):
    def test_exact_groups_and_reports(self):
        for q, zone, targets, scenes, trade in (
            (67144, 397, [(3988, 3479, 51, 2, "UI8BH", 2001584, "UI8BH")], [7, 8, 9], [2001584]),
            (67148, 398, [(4467, 3570, 52, 3, "UI8BH", 2001580, "UI8BH")], [6, 7], [2001580]),
            (68019, 613, [(6638, 5735, 62, 1, "UI8BH", 2002094, "UI8BH")], [16, 17], [2002094]),
            (68037, 622, [(6626, 5776, 65, 2, "UI8BH", 2002204, "UI8BH")], [2, 3, 4], [2002204]),
            (68490, 620, [(7447, 5700, 60, 1, "UI8BL", 2002391, "UI8BH"),
                          (7450, 5703, 60, 1, "UI8CH", 2002392, "UI8BL")], [3, 4], [2002391, 2002392]),
            (68850, 816, [(10255, 8578, 73, 2, "UI8BH", 2002537, "UI8BH")], [13], None),
            (69150, 815, [(10347, 8561, 76, 3, "UI8BH", 2002560, "UI8BH")], [14, 15, 16], [2002560]),
            (69184, 818, [(10316, 8631, 79, 3, "UI8AL", 0, "")], [28], None),
        ):
            with self.subTest(q=q):
                ctx, stages = sample(q)
                intro = wild.resolve_intro(ctx, stages)
                if q in (67148, 69150):
                    self.assertIsNone(wild.resolve(ctx, stages))
                    self.assertEqual(intro["op"], "talk" if q == 67148 else "wait")
                    self.assertEqual(intro["sites"][0]["scenes"], [4] if q == 67148 else [4, 5])
                    self.assertEqual(intro["sites"][0].get("eventAction"), None if q == 67148 else 53)
                    stages[1] = intro
                else:
                    self.assertIsNone(intro)
                hunt, report = wild.resolve(ctx, stages)
                objectives = [dict(baseId=b, nameId=n, zone=zone, levels=[lvl], quantity=qty,
                                   counter=var, item=item, reportCounter=held)
                              for b, n, lvl, qty, var, item, held in targets]
                self.assertEqual(hunt, dict(seq=stages[-2]["seq"], op="wild", block="", sites=[],
                                            objectives=objectives))
                site, = report["sites"]
                self.assertEqual((report["seq"], report["op"], report["block"]), (255, "complete", ""))
                self.assertEqual(site["scenes"], scenes)
                self.assertEqual(site["clips"], {67144: [8], 68037: [4]}.get(q, []))
                self.assertEqual(site["fade"], q in (68019, 68850, 69150, 69184))
                self.assertEqual(site.get("tradeItems"), trade)
                self.assertFalse({"eventItem", "heldFrom"} & site.keys())
                if trade is None:
                    self.assertEqual(report, stages[-1])
                else:
                    self.assertEqual(stages[-1], batch.blocked(255, "site-report-handover"))

    def test_sb_placeholder_requires_one_completely_empty_level(self):
        for q, zone in ((68019, 613), (68037, 622)):
            ctx, stages = sample(q)
            step = ctx["definition"]["steps"][-2]
            placement = step["kills"][0]["placement"]
            row, = placement["levelRows"]
            listener = ctx["story"]["objectives"]["sequences"][-2]["listeners"][0]
            for target, bad in (
                (placement, {"levelRows": []}),
                (placement, {"levelRows": [row, row]}),
                (placement, {"instances": 2}),
                (row, {"levelRow": step["areaRows"][0]["levelRow"]}),
                (row, {"territoryId": zone}),
                (row, {"levelType": 9}),
                (row, {"levelObject": listener["id"]}),
                (listener, {"layoutInstanceId": step["kills"][0]["names"][0]["bnpcNameId"]}),
            ):
                with self.subTest(q=q, change=bad), patch.dict(target, bad):
                    self.assertIsNone(wild.resolve(ctx, stages))
                    # Exercise the structural guard independently of the source digest.
                    with self.assertRaises(ValueError):
                        wild._objectives(ctx, step, zone)

    def test_sb_checkbox_and_counted_drop_are_not_interchangeable(self):
        for q, zone, idx in ((68019, 613, 2), (68037, 622, 0)):
            ctx, stages = sample(q)
            step = ctx["definition"]["steps"][-2]
            hooks = ctx["raw"]["hooks"]
            held, report, _ = hooks["GetEventItems"]["steps"]
            other = [{"define": "ITEM0"}, wild._counter("UI8BL"), False]
            for target, bad in (
                (held, {"args": other}),
                (report, {"args": other}),
                (step["counters"][0], {"max": 1 if q == 68019 else None}),
                (step["counters"][0], {"var": "UI8BH" if q == 68019 else None}),
                (hooks["GetTodoArgs"]["steps"][idx + 1],
                 {"args": [wild._counter("UI8BH"), 1] if q == 68019 else [0, 0]}),
                (step["todos"][0]["textMacros"][1], {"id": 2002204 if q == 68019 else 2002094}),
            ):
                with self.subTest(q=q, change=bad), patch.dict(target, bad):
                    self.assertIsNone(wild.resolve(ctx, stages))
                    with self.assertRaises(ValueError):
                        wild._objectives(ctx, step, zone)

    def test_cirina_trade_keeps_middle_dialogue_and_final_film(self):
        ctx, stages = sample(68037)
        hunt, report = wild.resolve(ctx, stages)
        self.assertEqual(report["sites"][0]["actor"], 1020281)
        script = {s["scene"]: s["steps"] for s in ctx["raw"]["scenes"]}
        movie, = (v for v in script[4] if v["method"] == "PlayCutScene")
        for scenes in ([2, 4], [3, 4]):
            with self.subTest(scenes=scenes), self.assertRaises(ValueError):
                wild._report(ctx, stages[-1], scenes, hunt["objectives"])
        with patch.dict(movie, cutsceneIds=[1413]):
            self.assertIsNone(wild.resolve(ctx, stages))
            with self.assertRaises(ValueError):
                wild._report(ctx, stages[-1], [2, 3, 4], hunt["objectives"])

    def test_invalid_item_trade_or_counter_keeps_both_steps_closed(self):
        ctx, stages = sample(68490)
        hooks = ctx["raw"]["hooks"]
        step = ctx["definition"]["steps"][-2]
        for row, key, bad in (
            (step["kills"][1], "bnpcBaseId", 7447),
            (step["todos"][0], "qty", 2),
            (step["areaRows"][0], "territoryId", 621),
            (hooks["GetEventItems"]["steps"][1], "args", hooks["GetEventItems"]["steps"][0]["args"]),
            (hooks["getNpcTradeItemInfo"]["steps"][0], "args", []),
            (stages[-1], "block", "reward"),
        ):
            with self.subTest(key=key), patch.dict(row, {key: bad}):
                self.assertIsNone(wild.resolve(ctx, stages))

    def test_field_evidence_must_match_before_credit(self):
        ctx, stages = sample(68850)
        listener = ctx["definition"]["steps"][-2]["kills"][0]
        with patch.dict(listener, listenerConditionValues=[]):
            self.assertIsNone(wild.resolve(ctx, stages))
        index = batch.read(batch.ROOT, "data/original-client/ambient-expansion.json")
        with patch.dict(index["zones"], {"816": []}), patch.object(batch, "read", return_value=index):
            self.assertIsNone(wild.resolve(ctx, stages))
        with patch.object(Path, "read_bytes", return_value=b"{}"):
            self.assertIsNone(wild.resolve(ctx, stages))
        with patch.dict(stages[-1]["sites"][0], tradeItems=[2002537]):
            self.assertIsNone(wild.resolve(ctx, stages))

    def test_investigation_cannot_be_skipped_or_replaced_with_talk(self):
        ctx, stages = sample(69150)
        with patch.dict(ctx["raw"]["defines"]["EVENTACTION0"], value=72):
            self.assertIsNone(wild.resolve_intro(ctx, stages))
        stages[1] = wild.resolve_intro(ctx, stages)
        with patch.dict(stages[1], op="talk"):
            self.assertIsNone(wild.resolve(ctx, stages))
        with patch.dict(stages[1]["sites"][0], scenes=[5]):
            self.assertIsNone(wild.resolve(ctx, stages))


if __name__ == "__main__":
    unittest.main()
