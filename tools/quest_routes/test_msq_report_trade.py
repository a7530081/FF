"""Offline source and rejection checks for single-item FINISH trades."""
from pathlib import Path
import copy
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_report_trade as trade
import msq_rewards as pay
import msq_sites as sites
import msq_steps as middle


def source(q):
    c = batch.context(batch.ROOT, q)
    return c, [sites.make_offer(c), *middle.make_steps(c), sites.make_report(c)]


def call(ctx, scene, method):
    return next(v for v in sites._script(ctx)[scene] if v["method"] == method)


class ReportTradeTests(unittest.TestCase):
    def test_receipts_preserve_collection_and_reward(self):
        for q, receiver, item, held, first, clips in (
            (68174, 1023638, 2002334, 255, 5, []),
            (68491, 1020848, 2002393, 255, 10, []),
            (68833, 1029001, 2002452, 6, 34, []),
            (68855, 1027690, 2002578, 255, 15, [16]),
        ):
            with self.subTest(q=q):
                ctx, stages = source(q)
                before = copy.deepcopy(stages)
                bound = trade.bind(ctx, stages)
                self.assertIsNotNone(bound)
                self.assertEqual(stages, before)
                self.assertFalse(any(s["block"] for s in bound))
                self.assertEqual(batch.unbound_content(ctx, bound), "")
                self.assertEqual(batch.compile_row(ctx, (sites, middle, pay))["steps"], bound)
                self.assertEqual((bound[-1]["seq"], bound[-1]["op"]), (255, "complete"))
                site, = bound[-1]["sites"]
                self.assertEqual((site["actor"], site["eventItem"], site["heldFrom"]), (receiver, item, held))
                self.assertEqual((site["scenes"], site["rewardScene"], site["clips"], site["fade"]),
                                 ([first, first+1], first+1, clips, False))
                if q == 68833:
                    self.assertEqual(bound[6]["sites"][0]["scenes"], [29, 30])
                    self.assertEqual(bound[6]["sites"][0]["clips"], [30])
                    self.assertEqual(bound[7]["sites"][0]["scenes"], [33])
                else:
                    obj, = bound[-2]["sites"]
                    expected = {68174: (2008813, 6958437, [3]), 68491: (2008680, 7018278, [5]),
                                68855: (2009837, 7929745, [9])}
                    self.assertEqual((obj["actor"], obj["instance"], obj["scenes"]), expected[q])

    def test_amulet_needs_its_own_search_area_and_only_the_receiver_walks(self):
        for key, value in (("actor", "player"), ("condition", None), ("method", "LoadMovePosition")):
            with self.subTest(changed=key):
                ctx, stages = source(68174)
                call(ctx, 6, "WalkOut")[key] = value
                self.assertIsNone(trade.bind(ctx, stages))
        ctx, stages = source(68174)
        ctx["story"]["objectives"]["todos"][0]["levelDetails"][0]["radius"] = 1
        ctx["definition"]["steps"][1]["areaRows"][0]["radius"] = 1
        self.assertIsNone(trade.bind(ctx, stages))
        ctx, stages = source(68174)
        call(ctx, 3, "return")["args"] = [1]
        self.assertIsNone(trade.bind(ctx, stages))

    def test_trade_requires_exact_success_and_separate_cancel(self):
        for scene, method, key, value in (
            (34, "NpcTrade", "args", [trade._MODE, None, None, True]),
            (34, "SetNpcTradeItem", "args", [trade._LOOP, {"expr": "unpack(ret#0)"}]),
            (34, "return", "condition", "ret#12"),
            (34, "return", "args", [1]),
            (35, "QuestReward", "args", [{"param": 1}, {"param": 2}]),
            (35, "QuestCompleted", "condition", None),
            (35, "CancelNpcTrade", "condition", "ret#11"),
            (35, "return", "args", [{"result": 11}, {"expr": "ret#11[0]"}]),
            (16, "PlayCutScene", "cutsceneIds", [1972]),
            (16, "Wait", "method", "LoadMovePosition"),
            (10, "CancelActionTimeline", "condition", None),
        ):
            with self.subTest(scene=scene, method=method, key=key):
                ctx, stages = source(68833 if scene >= 34 else 68855 if scene == 16 else 68491)
                call(ctx, scene, method)[key] = value
                self.assertIsNone(trade.bind(ctx, stages))
        ctx, stages = source(68855)
        sites._script(ctx)[15][-1]["args"] = [1]
        self.assertIsNone(trade.bind(ctx, stages))

    def test_item_amount_owner_and_window_are_independent(self):
        for key, text, replacement in (
            ("getNpcTradeItemInfo", "2=1,", "2=2,"),
            ("getNpcTradeItemInfo", "p3 == ACTOR0", "p3 == ACTOR1"),
            ("GetNpcTradeItems", "SEQ_FINISH", "SEQ_2"),
            ("GetEventItems", "UI8BH", "UI8AL"),
            ("IsAcceptEvent", "p3 == ACTOR0", "p3 == ACTOR1"),
            ("IsAnnounce", "p3 == ACTOR0", "p3 == ACTOR1"),
        ):
            with self.subTest(key=key, change=text):
                ctx, stages = source(68855)
                op = next(v for v in ctx["raw"]["hooks"][key]["steps"] if "SEQ_FINISH" in v.get("condition", ""))
                if text in op["condition"]:
                    op["condition"] = op["condition"].replace(text, replacement)
                else:
                    arg = op["args"][0 if key == "getNpcTradeItemInfo" else 1]
                    arg["expr"] = arg["expr"].replace(text, replacement)
                self.assertIsNone(trade.bind(ctx, stages))
        ctx, stages = source(68833)
        ctx["definition"]["items"]["eventItemVars"].pop(1)
        self.assertIsNone(trade.bind(ctx, stages))

    def test_unrelated_gap_trade_ownership_or_mismatched_gate_stays_closed(self):
        ctx, stages = source(68833)
        stages[2] = batch.blocked(2, "scene-choice")
        self.assertIsNone(trade.bind(ctx, stages))
        ctx, stages = source(68833)
        for source_row in (ctx["dispatch"]["interactions"], ctx["definition"]["steps"][-1]["interactions"]):
            next(v for v in source_row if v["headScene"] == 34)["playPlan"][1]["when"]["value"] = 0
        self.assertIsNone(trade.bind(ctx, stages))
        ctx, stages = source(68855)
        ctx["dispatch"]["interactions"][0]["playPlan"].append(dict(scene=15))
        self.assertIsNone(trade.bind(ctx, stages))
        ctx, stages = source(68855)
        ctx["dispatch"]["unusedScenes"].pop()
        self.assertIsNone(trade.bind(ctx, stages))
        ctx, stages = source(70475)
        self.assertIsNone(trade.bind(ctx, stages))

    def test_pickups_cannot_reuse_a_decoy_or_skip_a_presentation(self):
        for q, n, method, key, value in (
            (68491, 5, "return", "args", [1]),
            (68491, 7, "return", "method", "Menu"),
            (68855, 8, "SystemTalk", "textKey", "other"),
            (68855, 9, "return", "args", [1]),
            (68855, 10, "SystemTalk", "condition", "other"),
            (68833, 30, "PlayCutScene", "cutsceneIds", [1996]),
            (68833, 30, "return", "args", [1]),
        ):
            with self.subTest(q=q, n=n):
                ctx, stages = source(q)
                call(ctx, n, method)[key] = value
                self.assertIsNone(trade.bind(ctx, stages))
        ctx, stages = source(68833)
        ctx["story"]["objectives"]["todos"][5]["targets"][0]["id"] += 1
        self.assertIsNone(trade.bind(ctx, stages))


if __name__ == "__main__":
    unittest.main()
