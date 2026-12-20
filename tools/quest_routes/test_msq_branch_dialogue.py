"""Focused positive and refusal cases for reviewed local dialogue."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_branch_dialogue as branch

CASES = ((70425, 3, 4, "scene-choice", 15, 10279155),
         (70477, 2, 3, "scene-choice", 6, 10414135),
         (69994, 1, 2, "scene-branch", 6, 8960267),
         (70841, 2, 3, "scene-action", 10, 11687052))


def context(q):
    return {k: v for k, v in batch.context(batch.ROOT, q).items() if k != "items"}


def handler(c, n):
    return next(v for v in c["raw"]["scenes"] if v["scene"] == n)


class BranchDialogue(unittest.TestCase):
    def test_route_preserves_all_movie_acknowledgements(self):
        for q, seq, _, _, n, _ in CASES:
            with self.subTest(q=q):
                c = batch.context(batch.ROOT, q)
                row = batch.compile_row(c, batch.providers())
                stages = row["steps"]
                self.assertFalse(any(v["block"] for v in stages))
                self.assertEqual(stages[seq]["sites"][0]["scenes"], [n])
                self.assertEqual(stages[-1]["op"], "complete")
                self.assertEqual(batch.unbound_content(c, stages), "")
                if q == 70425:
                    self.assertEqual(stages[4]["sites"][0]["scenes"], [20, 21])
                    self.assertEqual(stages[4]["sites"][0]["clips"], [21])

    def test_keep_complete_original_handlers(self):
        for q, seq, nxt, reason, n, instance in CASES:
            with self.subTest(q=q):
                c = context(q)
                before = deepcopy(c)
                step = c["definition"]["steps"][seq]
                result = branch.resolve(c, step, nxt, reason)
                self.assertEqual(c, before)
                site, = result["sites"]
                self.assertEqual((result["op"], site["instance"], site["scenes"],
                                  site["clips"], site["fade"]),
                                 ("interact" if q == 70841 else "talk", instance, [n], [], True))
                self.assertIsNone(branch.resolve(c, step, nxt + 1, reason))
                self.assertIsNone(branch.resolve(c, step, nxt, "other"))
                next(v for v in step["interactions"] if v["completesStep"])["needsFadeOrZoneMove"] = True
                self.assertIsNone(branch.resolve(c, step, nxt, reason))

    def test_terminal_or_changed_choice_is_not_cosmetic(self):
        for q, seq, nxt, reason, n, _ in CASES:
            with self.subTest(q=q):
                c = context(q)
                h = handler(c, n)
                calls = h["steps"]
                step = c["definition"]["steps"][seq]
                calls[-1]["args"] = [{"result": 1}]
                self.assertFalse(branch._menu(c, h, reason))
                self.assertIsNone(branch.resolve(c, step, nxt, reason))
                calls[-1]["args"] = []
                if reason == "scene-action":
                    calls[96]["args"][1] = {"result": 0}
                elif reason == "scene-branch":
                    calls[3]["raw"]["dir"] = "backward"
                else:
                    next(v for v in calls if "ret#" in v.get("condition", ""))["kind"] = "scene_end"
                self.assertFalse(branch._menu(c, h, reason))
                self.assertIsNone(branch.resolve(c, step, nxt, reason))

    def test_guard_requires_one_bound_present_actor(self):
        c = context(70425)
        calls = handler(c, 20)["steps"]
        self.assertTrue(branch.guard_line(c, 20, calls[36]))
        self.assertFalse(branch.guard_line(c, 20, calls[17]))
        self.assertFalse(branch.guard_line(c, 22, calls[36]))
        calls[36]["speaker"] = "wrong"
        self.assertFalse(branch.guard_line(c, 20, calls[36]))
        del calls[36]["speaker"]
        c["raw"]["defines"]["BIND_ACTOR_GATE_00445"]["value"] += 1
        self.assertFalse(branch.guard_line(c, 20, calls[36]))

    def test_cancel_travel_and_unresolved_films_stay_closed(self):
        for q, seq, reason in ((65963, 1, "scene-choice"), (68817, 5, "scene-choice"),
                               (69911, 2, "scene-choice"), (70070, 1, "scene-choice"),
                               (68504, 1, "scene-choice"), (68835, 1, "scene-choice"),
                               (70413, 1, "scene-branch"), (67895, 3, "scene-action")):
            with self.subTest(q=q):
                c = context(q)
                steps = c["definition"]["steps"]
                self.assertIsNone(branch.resolve(c, steps[seq], steps[seq+1]["seq"], reason))


if __name__ == "__main__":
    unittest.main()
