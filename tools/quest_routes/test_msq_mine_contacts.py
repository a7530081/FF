"""Offline source checks for the TC lamp and whistle sequence."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from msq_batch import ROOT, context, unbound_content, read
from msq_mine_contacts import _LEVEL, _probe_route, probe_route, matches, _lamp
from msq_sites import make_offer, make_report
from msq_steps import make_steps


def source():
    ctx = context(ROOT, 68875)
    return ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)]


class Lamp(unittest.TestCase):
    def test_level_and_terrain(self):
        # Independent, read-only Level rows. No other sheet is opened.
        sys.path.insert(0, str(ROOT / "tools/store"))
        import exdio
        sheet = exdio.Exh("Level")
        ids = {7928423, 7928428, 7980324, 7928432}
        pages = {max(p for p, _ in sheet.pages if p <= row) for row in ids}
        rows = {row: [exdio.read_col(sheet, body, i) for i in range(len(sheet.cols))]
                for start in pages for row, _, _, _, body in exdio.load_page("Level", start, lang=0)[3]
                if row in ids}
        self.assertEqual(rows.keys(), ids)
        self.assertEqual(rows[7980324][:3], rows[7928423][:3])
        for row, values in rows.items():
            with self.subTest(row=row):
                self.assertEqual(tuple(values[4:]), _LEVEL[row][4:])
                for v, expected in zip(values[:4], _LEVEL[row][:4]):
                    self.assertAlmostEqual(v, expected, delta=.0001)
        actions = read(ROOT, "work/codex/lookups/05-event-actions.json")["declared_parameter_ids"]
        self.assertEqual([(v["row"]["Name"], v["row"]["CastTime"]) for v in actions if v["id"] == 30],
                         [("口哨", 2)])

    def test_lamp_precedes_the_whistle_and_landing(self):
        ctx, route = source()
        result = _probe_route(ctx, route)
        self.assertEqual(probe_route(ctx, route), result)
        self.assertEqual(route[2]["block"], "objective-unknown")
        self.assertEqual(route[0]["sites"][0]["scenes"], [0, 1])
        self.assertEqual(result[0]["sites"], [dict(route[0]["sites"][0], scenes=[0, 1, 2], clips=[2])])
        self.assertEqual(result[2], dict(seq=2, op="probe", block="", sites=[dict(
            kind="probe", actor=5010000, instance=7980324, territory=817, position=[580.95, 18.7803, -43.01],
            scenes=[12], clips=[], fade=False, probeItem=2002554, radius=15)]))
        self.assertEqual(result[3]["op"], "wait")
        self.assertEqual(result[3]["sites"], [dict(route[3]["sites"][0], scenes=[22, 23], clips=[23],
            eventAction=30, move=dict(territory=817, pop=7928432, position=[582.942, 18.384, -58.986],
                                      yaw=1.64506593))])
        self.assertFalse(unbound_content(ctx, result))
        self.assertFalse(any(v["block"] for v in result))
        for i in (1, 4, 5):
            self.assertEqual(route[i], result[i])
            self.assertFalse(matches(ctx, result[i]))
        for i in (0, 2, 3):
            self.assertTrue(matches(ctx, result[i]))
        for key, wrong in (("radius", 105), ("instance", 7928423), ("probeItem", 2002555), ("scenes", [23])):
            site = dict(result[2]["sites"][0], **{key: wrong})
            self.assertFalse(matches(ctx, dict(result[2], sites=[site])))

    def test_every_failure_stays_in_scene_twelve(self):
        ctx, route = source()
        ops = next(h["steps"] for h in ctx["raw"]["scenes"] if h["scene"] == 12)
        for i in (2, 4, 6, 8, 10):
            with self.subTest(index=i):
                original = ops[i]["condition"]
                ops[i]["condition"] = "ret#1 <= 105"
                self.assertIsNone(probe_route(ctx, route))
                with self.assertRaises(ValueError):
                    _lamp(ctx, ops)
                ops[i]["condition"] = original

    def test_post_search_count_field_is_preserved_but_disabled(self):
        ctx, route = source()
        ops = next(h["steps"] for h in ctx["raw"]["scenes"] if h["scene"] == 12)
        later = ctx["raw"]["hooks"]["GetEventItems"]["steps"][2]
        self.assertEqual(later["args"], [{"define": "ITEM0"}, {"expr": "p1:GetQuestUI8BH(p0:GetQuestId())"}, False])
        later["args"][-1] = True
        with self.assertRaises(ValueError):
            _lamp(ctx, ops)
        self.assertIsNone(probe_route(ctx, route))
        later["args"][-1] = False
        ctx["dispatch"]["eventItemVars"][2]["items"][0]["var"] = "UI8AL"
        with self.assertRaises(ValueError):
            _lamp(ctx, ops)

    def test_item_ownership_and_source_conflicts_fail_closed(self):
        for key in ("GetEventItems", "IsEventItemUsable", "IsAcceptEvent"):
            with self.subTest(hook=key):
                ctx, route = source()
                rows = ctx["raw"]["hooks"][key]["steps"]
                next(v for v in rows if "SEQ_2" in v.get("condition", ""))["args"] = []
                self.assertIsNone(probe_route(ctx, route))
        ctx, route = source()
        route[3]["sites"][0]["instance"] = 7980324
        self.assertIsNone(probe_route(ctx, route))
        self.assertIsNone(probe_route({"id": 69174}, []))
        self.assertFalse(matches({"id": 69174}, {}))


if __name__ == "__main__":
    unittest.main()
