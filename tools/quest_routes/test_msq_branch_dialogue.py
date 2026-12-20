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

    def test_first_conversations_keep_native_actors_movies_and_landings(self):
        for q, original, expected, clips, move in (
                (70413, 10272021, [[0, 1], [8, 9], [10], [15]], [9], (1187, 10273297)),
                (68835, 7926169, [[0, 1], [3], [12], [15]], [], (819, 7926816)),
                (68504, 7074616, [[0, 1], [2], [3], [5], [7, 8]], [], None)):
            with self.subTest(q=q):
                c = batch.context(batch.ROOT, q)
                stages = batch.compile_row(c, batch.providers())["steps"]
                self.assertFalse(any(s["block"] for s in stages))
                self.assertEqual([s["seq"] for s in stages], [s["seq"] for s in c["definition"]["steps"]])
                self.assertEqual([s["sites"][0]["scenes"] for s in stages], expected)
                site, = stages[1]["sites"]
                self.assertEqual((site["instance"], site["clips"], site["fade"]),
                                 (original, clips, not clips))
                self.assertEqual(batch.unbound_content(c, stages), "")
                if move:
                    self.assertEqual((site["move"]["territory"], site["move"]["pop"]), move)
                    self.assertEqual(site["move"]["territory"], stages[2]["sites"][0]["territory"])
                else:
                    self.assertFalse(any("move" in s["sites"][0] for s in stages))
                    self.assertEqual(stages[-1]["sites"][0]["rewardScene"], 8)

    def test_first_conversations_reject_changed_scene_or_next_actor(self):
        for q, n, reason in ((70413, 9, "scene-branch"), (68835, 3, "scene-choice"),
                             (68504, 2, "scene-choice")):
            with self.subTest(q=q):
                c = context(q)
                before = deepcopy(c)
                step, following = c["definition"]["steps"][1:3]
                self.assertIsNotNone(branch.resolve(c, step, 2, reason))
                self.assertEqual(before, c)
                self.assertIsNone(branch.resolve(c, step, 3, reason))
                following["targetEnpc"][0]["levelRow"] += 1
                self.assertIsNone(branch.resolve(c, step, 2, reason))
                following["targetEnpc"][0]["levelRow"] -= 1
                calls = handler(c, n)["steps"]
                if q == 70413:
                    film, = (v for v in calls if v["method"] == "PlayCutScene")
                    film["condition"] = film["args"][2]["select"]["if"]
                else:
                    menu, = (v for v in calls if v["kind"] == "menu")
                    calls[-1]["args"] = [{"result": menu["id"]}]
                    self.assertFalse(branch._menu(c, handler(c, n), reason))
                self.assertIsNone(branch.resolve(c, step, 2, reason))

    def test_travel_requires_the_original_marker_and_speaker(self):
        for q, reason in ((70413, "scene-branch"), (68835, "scene-choice")):
            with self.subTest(q=q):
                c = context(q)
                step = c["definition"]["steps"][1]
                marker, = c["definition"]["zone"]["popRanges"]
                marker["levelRow"] += 1
                self.assertIsNone(branch.resolve(c, step, 2, reason))
                marker["levelRow"] -= 1
                if q == 68835:
                    actor, = (a for a in c["story"]["scriptActors"] if a["id"] == 1028961)
                    actor["placementCandidates"][0]["territoryId"] = 819
                else:
                    c["story"]["cutscenes"][0]["cutsceneId"] += 1
                self.assertIsNone(branch.resolve(c, step, 2, reason))

    def test_report_prelude_is_atomic(self):
        c = batch.context(batch.ROOT, 68504)
        sites, middle, _ = batch.providers()
        base = [sites.make_offer(c), *middle.make_steps(c), sites.make_report(c)]
        stages = middle.recover_single(c, base)
        before = deepcopy(stages)
        plan = branch.bind_report_intro(c, stages)
        self.assertEqual(plan[-1]["sites"][0]["scenes"], [7, 8])
        self.assertEqual(before, stages)
        self.assertIsNone(branch.bind_report_intro(c, stages[1:]))
        stages[-1]["sites"][0]["actor"] += 1
        self.assertIsNone(branch.bind_report_intro(c, stages))
        handler(c, 7)["steps"][-1]["args"] = [False]
        self.assertIsNone(branch.bind_report_intro(c, before))
        self.assertTrue(batch.compile_row(c, batch.providers())["steps"][1]["block"])

    def test_search_contact_acknowledges_both_films_before_travel(self):
        c = batch.context(batch.ROOT, 69902)
        stages = batch.compile_row(c, batch.providers())["steps"]
        self.assertFalse(any(s["block"] for s in stages))
        self.assertEqual([s["sites"][0]["scenes"] for s in stages], [[0, 1], [4], [7], [8]])
        site, = stages[2]["sites"]
        self.assertEqual((site["actor"], site["instance"], site["territory"], site["clips"]),
                         (1038744, 8912071, 956, [7]))
        self.assertEqual((site["move"]["territory"], site["move"]["pop"]), (962, 8912364))
        self.assertEqual(stages[-1]["sites"][0]["instance"], 8912334)
        self.assertEqual(batch.unbound_content(c, stages), "")

    def test_search_hint_and_a_partial_film_are_not_contacts(self):
        c = context(69902)
        step = c["definition"]["steps"][2]
        site = branch.resolve(c, step, 255, "special-objective")["sites"][0]
        self.assertNotEqual(site["position"], step["areaRows"][0]["position"])
        self.assertIsNone(branch.resolve(c, step, 3, "special-objective"))
        for data, key in ((step["targetEnpc"][0], "levelRow"), (step["areaRows"][0], "levelRow"),
                          (c["definition"]["zone"]["popRanges"][0], "levelRow"),
                          (c["story"]["cutscenes"][1], "cutsceneId")):
            data[key] += 1
            self.assertIsNone(branch.resolve(c, step, 255, "special-objective"))
            data[key] -= 1
        calls = handler(c, 7)["steps"]
        calls.pop(3)
        self.assertIsNone(branch.resolve(c, step, 255, "special-objective"))

    def test_initial_boat_and_two_reentries_keep_the_objectives(self):
        c = batch.context(batch.ROOT, 70070)
        stages = batch.compile_row(c, batch.providers())["steps"]
        self.assertFalse(any(s["block"] for s in stages))
        self.assertEqual([s["sites"][0]["scenes"] for s in stages], [[0, 1], [5], [10], [16]])
        boat, = stages[1]["sites"]
        self.assertEqual((boat["instance"], boat["prompt"], boat["clips"], boat["fade"]),
                         (9160609, "normal", [], True))
        self.assertEqual((boat["move"]["territory"], boat["move"]["pop"]), (1056, 9159691))
        for stage, n, target in zip(stages[2:], (14, 21), (9160642, 9162891), strict=True):
            site, = stage["sites"]
            self.assertEqual(site["instance"], target)
            self.assertEqual(site["clips"], site["scenes"])
            contact = stage["departure"]
            self.assertEqual(contact, dict({k: v for k, v in boat.items() if k != "prompt"}, scenes=[n]))
        self.assertEqual(stages[-1]["op"], "complete")
        self.assertEqual(batch.unbound_content(c, stages), "")

    def test_boat_requires_cancel_bound_companions_and_a_noncredit_return(self):
        c = context(70070)
        sites, middle, _ = batch.providers()
        base = [sites.make_offer(c), *middle.make_steps(c), sites.make_report(c)]
        steps = c["definition"]["steps"]
        stages = middle.recover_single(c, base)
        before = deepcopy(stages)
        self.assertIsNotNone(branch.bind_return(c, stages))
        self.assertEqual(stages, before)
        self.assertIsNone(branch.bind_return(c, stages[:-1]))
        helper, = (i for i in steps[2]["interactions"] if i["headScene"] == 14)
        helper["completesStep"] = True
        self.assertIsNone(branch.bind_return(c, stages))
        helper["completesStep"] = False
        for scene in (14, 21):
            calls = handler(c, scene)["steps"]
            saved = calls[-2]["args"]
            calls[-2]["args"] = []
            self.assertIsNone(branch.bind_return(c, stages))
            calls[-2]["args"] = saved
        companion, = (a for a in c["story"]["scriptActors"] if a["id"] == 1039628)
        point, = companion["placementCandidates"]
        point["levelId"] += 1
        self.assertIsNone(branch.resolve(c, steps[1], 2, "scene-choice"))
        point["levelId"] -= 1
        cancel, = (v for v in handler(c, 5)["steps"] if v["method"] == "CancelEventScene")
        cancel["condition"] = "ret#34 == true"
        self.assertIsNone(branch.resolve(c, steps[1], 2, "scene-choice"))

    def test_cancel_travel_and_unresolved_films_stay_closed(self):
        for q, seq, reason in ((65963, 1, "scene-choice"), (68817, 5, "scene-choice"),
                               (69911, 2, "scene-choice"), (67895, 3, "scene-action")):
            with self.subTest(q=q):
                c = context(q)
                steps = c["definition"]["steps"]
                self.assertIsNone(branch.resolve(c, steps[seq], steps[seq+1]["seq"], reason))


if __name__ == "__main__":
    unittest.main()
