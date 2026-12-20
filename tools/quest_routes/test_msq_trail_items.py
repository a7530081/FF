"""68009 source review. No host, character, patching or batch regeneration."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_trail_items as trail


class TrailItems(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx = batch.context(batch.ROOT, 68009)

    def test_observe_only(self):
        before = {k: deepcopy(self.ctx[k]) for k in ("story", "definition", "raw", "dispatch")}
        row = trail.project(self.ctx)
        self.assertEqual(before, {k: self.ctx[k] for k in before})
        self.assertEqual((row["id"], row["territory"], row["item"]), (68009, 628, 2002099))
        self.assertEqual((row["offerScene"], row["dialogueRow"]), (1, 56))
        self.assertEqual(row["unresolved"], ["range-activation", "initial-quantity",
                                             "trade-consumption", "counter-reset"])
        self.assertFalse({"steps", "op", "rewards", "initialQuantity"}.intersection(row))
        self.assertFalse(hasattr(trail, "bind"))

    def test_use_and_review_are_distinct(self):
        use = trail.project(self.ctx)["use"]
        self.assertEqual([use[k] for k in ("seq", "listener", "picture", "lyse", "nearScene", "hintScene")],
                         [2, 5010000, 531, 7005898, 9, 10])
        self.assertEqual(use["previews"], {3: 18, 4: 23, 5: 35, 255: 41})
        self.assertEqual((use["rangeId"], use["scale"]), (7005899, [5, 5, 5]))
        self.assertIs(use["enabled"], False)
        self.assertNotEqual(use["center"], self.ctx["definition"]["steps"][2]["areaRows"][0]["position"])

    def test_counter_reuse_and_displaced_trades(self):
        row = trail.project(self.ctx)
        self.assertEqual(row["quantityFields"], {1: "UI8BH", 2: "UI8BH", 3: "UI8BH",
                                                4: "UI8BH", 5: "UI8CH", 255: "UI8BH"})
        self.assertEqual((row["counter"], row["maximum"]), ("UI8AH", 3))
        self.assertEqual([x["replyEvidence"] for x in row["trades"]],
                         ["dispatch"]*2 + ["order-and-speaker"]*3)
        keys = ("seq", "actor", "instance", "units", "trade", "reply", "dispatchHead", "flag")
        self.assertEqual([tuple(x[k] for k in keys) for x in row["trades"]], [
            (3, 1018982, 6654180, 1, 14, 15, 14, None),
            (4, 1019002, 6654205, 1, 20, 21, 20, None),
            (5, 1020469, 6843840, 1, 25, 26, 27, "UI8BL"),
            (5, 1020470, 6843841, 1, 28, 29, 30, "UI8AL"),
            (5, 1020471, 6843842, 1, 31, 32, 33, "UI8BH")])

    def test_missing_or_changed_sources_close_the_whole_projection(self):
        self.assertIsNone(trail.project(dict(self.ctx, id=68008)))
        for key, change in (
            ("raw", lambda x: x["hooks"]["GetEventItems"]["steps"][4]["args"].pop()),
            ("raw", lambda x: x["hooks"]["IsEventItemUsable"]["steps"][0].update(args=[1])),
            ("raw", lambda x: x["hooks"]["getNpcTradeItemInfo"]["steps"].pop(4)),
            ("raw", lambda x: x["hooks"]["IsAnnounce"]["steps"].pop(24)),
            ("raw", lambda x: next(s for s in x["scenes"] if s["scene"] == 25)["steps"][-2]
             .update(condition="ret#7 == 0")),
            ("story", lambda x: x["objectives"]["todos"][4].update(qty=2)),
            ("dispatch", lambda x: x["unusedScenes"].pop()),
            ("definition", lambda x: x["items"]["tradeScenes"].remove(31)),
        ):
            with self.subTest(source=key, change=change):
                part = deepcopy(self.ctx[key])
                change(part)
                self.assertIsNone(trail.project({**self.ctx, key: part}))

    def test_absent_or_duplicated_range_is_not_a_map_hint_fallback(self):
        read = batch.read

        def duplicate(root, relative, limit):
            table = read(root, relative, limit)
            if relative == trail._MARKERS:
                ranges = table["markers"]["eventRanges"]
                ranges.append(next(x for x in ranges if x["InstanceId"] == 7005899))
            return table

        with patch.object(batch, "read", side_effect=duplicate):
            self.assertIsNone(trail.project(self.ctx))
        with patch.object(batch, "read", side_effect=FileNotFoundError):
            self.assertIsNone(trail.project(self.ctx))


if __name__ == "__main__":
    unittest.main()
