"""Offline TC 68022 location, event, inventory and report evidence."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_lamp_probe as lamp
import msq_sites as sites
import msq_steps as steps


def source():
    ctx = batch.context(batch.ROOT, 68022)
    route = [sites.make_offer(ctx), *steps.make_steps(ctx), sites.make_report(ctx)]
    return ctx, route


class UnderwaterLamp(unittest.TestCase):
    def test_only_three_original_blocks_replaced(self):
        ctx, route = source()
        before = deepcopy(route)
        projected = lamp._route(ctx, route)
        self.assertEqual(lamp.bind(ctx, route), projected)
        self.assertEqual(route, before)
        self.assertEqual(projected[:2], before[:2])
        self.assertEqual([s["block"] for s in before[2:]],
                         ["objective-unknown", "scene-role", "site-report-handover"])
        self.assertFalse(batch.unbound_content(ctx, projected))
        self.assertEqual([(s["seq"], s["op"]) for s in projected],
                         [(0, "accept"), (1, "talk"), (2, "probe"), (3, "wait"), (255, "complete")])
        probe, pickup, report = [s["sites"][0] for s in projected[2:]]
        self.assertEqual(probe, dict(kind="probe", actor=5010000, instance=6980248,
                                     territory=613, position=[-220.657, -192.474, 221.541],
                                     scenes=[7], clips=[], fade=False, probeItem=2002243, radius=9))
        self.assertEqual(pickup, dict(kind="eobj", actor=2007920, instance=6830082,
                                      territory=613, position=probe["position"], scenes=[13, 14],
                                      clips=[], fade=False, eventAction=2))
        self.assertEqual(report, dict(projected[1]["sites"][0], scenes=[19, 20],
                                      rewardScene=20, eventItem=2002095, heldFrom=255))

    def test_catalog_wires_reviewed_steps(self):
        ctx, route = source()
        self.assertIn(lamp.bind, steps.REVIEWED_BINDERS)
        row = batch.compile_row(ctx, batch.providers())
        self.assertEqual(row["steps"], lamp._route(ctx, route))
        self.assertEqual((row["previous"], row["rewards"]["gil"]), ([68021], 737))
        ctx["raw"]["defines"]["LOC_MARKER_01"]["value"] = 6830083
        self.assertIsNone(lamp.bind(ctx, route))

    def test_lamp_rejects_changed_range_or_cancellation(self):
        ctx, route = source()
        calls = sites._script(ctx)[7]
        for i in (2, 4, 6, 8, 10):
            with self.subTest(i=i):
                old = calls[i]["condition"]
                calls[i]["condition"] = "ret#1 <= 203"
                with self.assertRaises(ValueError):
                    lamp._probe(ctx, calls)
                calls[i]["condition"] = old
        ctx["definition"]["steps"][2]["areaRows"][0]["levelRow"] = 6980248
        self.assertIsNone(lamp.bind(ctx, route))

    def test_counter_alias_and_unusable_tool(self):
        ctx, route = source()
        active = ctx["raw"]["hooks"]["IsEventItemUsable"]["steps"][0]
        active["condition"] = active["condition"].replace("ITEM0", "ITEM1")
        with self.assertRaises(ValueError):
            lamp._items(ctx)
        self.assertIsNone(lamp.bind(ctx, route))
        for n in (3, 4):
            ctx, route = source()
            ctx["raw"]["hooks"]["GetEventItems"]["steps"][n]["args"][4]["expr"] = "p1:GetQuestUI8BH(p0:GetQuestId())"
            with self.assertRaises(ValueError):
                lamp._items(ctx)
            self.assertIsNone(lamp.bind(ctx, route))

    def test_no_unverified_pickup(self):
        ctx, route = source()
        ctx["dispatch"]["unusedScenes"] = []
        with self.assertRaises(ValueError):
            lamp._pickup(ctx, sites._script(ctx))
        self.assertIsNone(lamp.bind(ctx, route))
        ctx, route = source()
        with patch.object(lamp.batch, "read", return_value={"declared_parameter_ids": []}):
            self.assertIsNone(lamp.bind(ctx, route))
        with patch.object(lamp.sites, "_zone_file", side_effect=FileNotFoundError()):
            self.assertIsNone(lamp.bind(ctx, route))

    def test_only_stone_payment_and_confirmed_reply(self):
        for token, replacement in (("ITEM1", "ITEM0"), ("2=1", "2=2")):
            ctx, route = source()
            value = ctx["raw"]["hooks"]["getNpcTradeItemInfo"]["steps"][0]["args"][0]
            value["expr"] = value["expr"].replace(token, replacement)
            with self.assertRaises(ValueError):
                lamp._report(ctx, sites._script(ctx))
            self.assertIsNone(lamp.bind(ctx, route))
        ctx, route = source()
        calls = sites._script(ctx)
        calls[19][-2]["condition"] = "ret#13 == 0"
        with self.assertRaises(ValueError):
            lamp._report(ctx, calls)
        ctx["story"]["questParams"][0]["value"] += 1
        self.assertIsNone(lamp.bind(ctx, route))

    def test_isolated_and_atomic(self):
        ctx, route = source()
        self.assertIsNone(lamp.bind({"id": 68875}, route))
        self.assertIsNone(lamp.bind(dict(ctx, lane="sb-1"), route))
        self.assertIsNone(lamp.bind(dict(ctx, raw={}), route))
        route[1]["sites"][0]["actor"] += 1
        self.assertIsNone(lamp.bind(ctx, route))

    @unittest.skipUnless((batch.ROOT.parent / "素材提取/named_tables/exd/Level.exh").is_file(),
                         "optional local TC sheets absent")
    def test_native_rows_and_action_assignment_evidence(self):
        sys.path.insert(0, str(batch.ROOT / "tools/store"))
        try:
            import exdio
        finally:
            sys.path.pop(0)

        def rows(sheet, ids):
            sh = exdio.Exh(sheet)
            pages = {max(p for p, _ in sh.pages if p <= i) for i in ids}
            return {i: [exdio.read_col(sh, b, k) for k in range(len(sh.cols))]
                    for p in pages for i, _, _, _, b in exdio.load_page(sheet, p, lang=8)[3] if i in ids}

        levels = rows("Level", (6980248, 6830082, 6830083))
        self.assertEqual(levels[6980248][:3], levels[6830082][:3])
        self.assertEqual([round(x, 3) for x in levels[6980248][:3]], lamp._POINT)
        self.assertEqual(levels[6980248][4:], [1, 5, 0, 371, 0, 613])
        self.assertEqual(levels[6830082][4:], [1, 45, 2007920, 371, 0, 613])
        self.assertEqual(levels[6830083][4:], [203, 51, 0, 371, 0, 613])
        tools = rows("EventItem", (2002243, 2002095, 2002554))
        self.assertEqual([(tools[k][11], tools[k][14]) for k in (2002243, 2002095, 2002554)],
                         [(3140, 68022), (0, 68022), (3140, 68875)])
        self.assertEqual(rows("EventAction", [2])[2], ["實行", 61103, 2, 80, 81, 82])
        # Identical listener structure to 68875. This supports the model
        # but does not verify the client-side order of the two empty handlers.
        quests = rows("Quest", (68022, 68875))
        for qid, col, obj, territory in ((68022, 6, 2007920, 613), (68875, 10, 2009892, 817)):
            def signature(j):
                return [quests[qid][offset + j] for offset in (150, 214, 278, 342, 406, 470)]
            self.assertEqual(signature(col), [2, 1, 5010000, 8, 2, territory])
            self.assertEqual(signature(11 if qid == 68022 else 19), [3, 2, obj, 1, 0, 0])


if __name__ == "__main__":
    unittest.main()
