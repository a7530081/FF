"""Offline proof and fail-closed cases for the four surveys in 69929."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_spring_hunt as spring
from msq_sites import make_offer, make_report
from msq_steps import make_steps


class SpringHunt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx = batch.context(batch.ROOT, 69929)
        cls.before = [make_offer(cls.ctx), *make_steps(cls.ctx), make_report(cls.ctx)]
        cls.after = spring.bind(cls.ctx, cls.before)

    def test_complete_path_changes_only_the_sixth_objective(self):
        self.assertEqual(self.before[6]["block"], "kill")
        self.assertEqual(self.after[:6]+self.after[7:], self.before[:6]+self.before[7:])
        self.assertFalse(batch.unbound_content(self.ctx, self.after))
        self.assertIsNone(spring.bind(self.ctx, self.after))
        self.assertTrue(spring.matches(self.ctx, self.after[6]))
        self.assertFalse(spring.matches(self.ctx, self.after[5]))

    def test_four_distinct_locations_with_one_empty_search(self):
        stage = self.after[6]
        self.assertEqual(stage["huntGroupCounter"], "UI8AH")
        self.assertEqual([(t["instance"], t["scenes"], t["eventAction"], t.get("searchOnly"), t.get("searchCounter"))
                          for t in stage["triggers"]], [
            (8951220, [28, 29], 50, True, "UI8AL"), (8951218, [30, 31], 50, None, None),
            (8951219, [36, 37], 50, None, None), (8951221, [42, 43], 50, None, None)])

    def test_only_two_real_soldier_levels_take_the_item(self):
        saiga, first, second = self.after[6]["sites"]
        self.assertEqual((saiga["actor"], saiga["instance"], saiga["enemy"]["counter"]), (14078, 8952541, "UI8BH"))
        self.assertNotIn("subdueItem", saiga["enemy"])
        for site, actor, level, point, flag in ((first, 14079, 8952539, 8951219, "UI8BL"),
                                               (second, 14080, 8952540, 8951221, "UI8CH")):
            e = site["enemy"]
            self.assertEqual((site["actor"], site["instance"], e["range"], e["human"], e["model"]),
                             (actor, level, point, True, 0))
            self.assertEqual((e["counter"], e["subdueItem"], e["subdueCounter"]), ("", 2003231, flag))

    def test_wrong_field_item_and_early_credit_rejected(self):
        for change in (dict(subdueItem=2003230), dict(subdueCounter="UI8CH"), dict(counter="UI8BL"), dict(human=1)):
            stage = deepcopy(self.after[6])
            stage["sites"][1]["enemy"].update(change)
            self.assertFalse(spring.matches(self.ctx, stage))
        for hook, index in (("GetEventItems", 1), ("IsEventItemUsable", 1), ("IsEventItemUsable", 3)):
            raw = deepcopy(self.ctx["raw"])
            raw["hooks"][hook]["steps"][index]["args"] = [True]
            self.assertIsNone(spring.bind(dict(self.ctx, raw=raw), self.before))


if __name__ == "__main__":
    unittest.main()
