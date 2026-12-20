"""Offline review of the two guard contacts and Hilda's letter, TC 67774."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_courier_film as courier


class Courier(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sites, steps, _ = batch.providers()
        cls.ctx = c = batch.context(batch.ROOT, 67774)
        c.pop("items")
        cls.route = [sites.make_offer(c), *steps.make_steps(c), sites.make_report(c)]

    def test_room_letter_film(self):
        initial = deepcopy((self.ctx, self.route))
        out = courier.bind(self.ctx, self.route)
        self.assertEqual(initial, (self.ctx, self.route))
        self.assertEqual([i for i, s in enumerate(out) if s != self.route[i]], [1, 4, 6])
        self.assertFalse(batch.unbound_content(self.ctx, out))
        self.assertIsNone(courier.bind(self.ctx, out))
        gate = out[1]["departure"]
        room, trade, movie = (out[i]["sites"][0] for i in (1, 4, 6))
        self.assertEqual((gate["scenes"], gate["move"]["pop"], gate["move"]["territory"]), ([5], 5821838, 428))
        self.assertEqual((room["scenes"], room["move"]["pop"], room["move"]["territory"]), ([4], 5827491, 418))
        self.assertEqual((trade["actor"], trade["eventItem"], trade["scenes"]), (1012251, 2001945, [18, 19]))
        self.assertEqual((movie["actor"], movie["scenes"], movie["clips"], movie["prompt"]),
                         (gate["actor"], [30, 31], [31], "normal"))
        self.assertNotIn("move", movie)
        script = Counter(v["scene"] for v in self.ctx["raw"]["scenes"])
        for i in (1, 4, 6):
            self.assertTrue(courier.matches(self.ctx, out[i]))
            self.assertFalse(courier.matches(self.ctx, self.route[i]))
            batch.validate_stage(self.ctx["definition"]["steps"][i], out[i], script, verified_contact=out[i])
        self.assertFalse(courier.matches(self.ctx, out[2]))
        out[1]["departure"]["move"]["pop"] += 1
        out[4]["sites"][0]["eventItem"] += 1
        out[6]["sites"][0]["clips"].clear()
        for i in (1, 4, 6):
            self.assertFalse(courier.matches(self.ctx, out[i]))

    def test_source_changes_reject_every_replacement(self):
        for n, index, field in ((5, -2, "args"), (18, -2, "condition"), (19, 0, "args"),
                                (30, -2, "condition"), (31, 1, "cutsceneIds")):
            with self.subTest(scene=n):
                c = deepcopy(self.ctx)
                c["raw"]["scenes"][n]["steps"][index][field] = None
                self.assertIsNone(courier.bind(c, self.route))
        c = deepcopy(self.ctx)
        c["definition"]["zone"]["popRanges"][1]["levelRow"] += 1
        self.assertIsNone(courier.bind(c, self.route))
        stages = deepcopy(self.route)
        stages[3]["sites"][0]["scenes"] = [12]
        self.assertIsNone(courier.bind(self.ctx, stages))


if __name__ == "__main__":
    unittest.main()
