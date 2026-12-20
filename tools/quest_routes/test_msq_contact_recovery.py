"""Exercise the reviewed HW scenes and reject incomplete replacements."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_contact_recovery as recovery
import msq_sites
import msq_steps


CASES = {
    67186: (1, 255, "scene-index", 1013183, [7], [7]),
    67697: (1, 2, "scene-index", 1011935, [5, 6], [6]),
    67895: (3, 255, "scene-action", 1018329, [22], [22]),
}


def recover(c):
    seq, nxt, why, *_ = CASES[c["id"]]
    return recovery.resolve(c, c["definition"]["steps"][seq], nxt, why)


class ContactTests(unittest.TestCase):
    def test_complete_scene_coverage_and_immutable_sources(self):
        for q, (seq, nxt, why, actor, scenes, clips) in CASES.items():
            with self.subTest(q=q):
                c = batch.context(batch.ROOT, q)
                keys = ("raw", "story", "definition", "dispatch")
                before = deepcopy([c[k] for k in keys])
                result = recover(c)
                self.assertEqual([c[k] for k in keys], before)
                site, = result["sites"]
                self.assertEqual((result["seq"], result["op"], result["block"]), (seq, "talk", ""))
                self.assertEqual((site["actor"], site["scenes"], site["clips"]), (actor, scenes, clips))
                steps = [msq_sites.make_offer(c), *msq_steps.make_steps(c), msq_sites.make_report(c)]
                self.assertEqual(steps[seq]["block"], why)
                self.assertEqual(steps[seq + 1]["seq"], nxt)
                steps[seq] = result
                self.assertFalse(any(v["block"] for v in steps))
                self.assertEqual(batch.unbound_content(c, steps), "")
                compiled = batch.compile_row(c, batch.providers())["steps"]
                if q == 67895:
                    gates = recovery.bind_gates(c, steps)
                    for index, scene in ((1, 9), (2, 18)):
                        self.assertNotIn("departure", steps[index])
                        contact = gates[index]["departure"]
                        self.assertEqual((contact["actor"], contact["scenes"]), (1000460, [scene]))
                        self.assertEqual((contact["move"]["territory"], contact["move"]["pop"]), (205, 6543809))
                    if "departure" in compiled[1]:
                        steps = gates
                self.assertEqual(compiled, steps)
                if q == 67186:
                    gate = result["departure"]
                    self.assertEqual((gate["actor"], gate["instance"], gate["scenes"], gate["clips"]),
                                     (1011223, 5820725, [8], []))
                    self.assertEqual((gate["move"]["territory"], gate["move"]["pop"]), (428, 5861351))
                    self.assertEqual((site["move"]["territory"], site["move"]["pop"]), (418, 5861401))
                    self.assertFalse(site["fade"] or gate["fade"])
                elif q == 67895:
                    self.assertEqual(steps[-1]["sites"][0]["scenes"], [36, 37])
                    self.assertEqual((site["move"]["territory"], site["move"]["pop"]), (351, 6544038))
                    self.assertTrue(site["fade"])
                else:
                    self.assertEqual(steps[2]["sites"][0]["scenes"], [7])
                    self.assertNotIn("move", site)
                    self.assertTrue(site["fade"])

    def test_corrupted_source_or_different_stage_cannot_reuse_review(self):
        for q, (seq, nxt, why, *_) in CASES.items():
            c = batch.context(batch.ROOT, q)
            step = c["definition"]["steps"][seq]
            self.assertIsNone(recovery.resolve(c, step, 1, why))
            self.assertIsNone(recovery.resolve(c, step, nxt, "scene-choice"))
            self.assertIsNone(recovery.resolve(c, deepcopy(step), nxt, why))
            for section in ("story", "definition", "raw", "dispatch"):
                with self.subTest(q=q, section=section):
                    changed = dict(c, **{section: deepcopy(c[section])})
                    src = changed[section]
                    if section == "story":
                        src["objectives"]["todos"][seq-1]["qty"] = 2
                    elif section == "definition":
                        src["steps"][seq]["tradeItems"] = [1]
                    elif section == "raw":
                        src["scenes"][CASES[q][4][0]]["steps"].insert(-1, dict(method="SetWork"))
                    else:
                        src["override"] = True
                    self.assertIsNone(recover(changed))

    def test_camera_credits_gate_or_movie_cannot_be_dropped(self):
        for q, n, method in ((67186, 8, "YesNo"), (67186, 7, "PlayCutScene"),
                             (67697, 5, "PlayLandscapeCamera"), (67697, 6, "PlayCutScene"),
                             (67895, 22, "PlayStaffRoll"), (67895, 22, "FadeOut"),
                             (67895, 37, "PlayCutScene")):
            with self.subTest(q=q, scene=n, method=method):
                c = batch.context(batch.ROOT, q)
                ops = c["raw"]["scenes"][n]["steps"]
                ops.remove(next(op for op in ops if op["method"] == method))
                self.assertIsNone(recover(c))

    def test_marker_drift_refuses_travel(self):
        for q, pop in ((67186, 5861351), (67186, 5861401), (67895, 6544038)):
            with self.subTest(q=q, pop=pop):
                c = batch.context(batch.ROOT, q)
                data = recovery.msq_landing.review_pops(c)
                point = data[pop]
                point["pin"] = (*point["pin"][:-1], 0)
                with patch.object(recovery.msq_landing, "review_pops", return_value=data):
                    self.assertIsNone(recover(c))

    def test_snipe_flight_and_unverified_warp_are_not_dialogue(self):
        for q, seq, why in ((68828, 2, "scene-gap"), (68866, 4, "scene-role"),
                            (69216, 2, "scene-role"), (69936, 5, "scene-unbound"),
                            (70285, 2, "scene-unbound")):
            with self.subTest(q=q):
                c = batch.context(batch.ROOT, q)
                steps = c["definition"]["steps"]
                self.assertIsNone(recovery.resolve(c, steps[seq], steps[seq+1]["seq"], why))


if __name__ == "__main__":
    unittest.main()
