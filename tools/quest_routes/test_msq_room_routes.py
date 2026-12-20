"""Focused TC data checks. No connection, server or character data is needed."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_landing as land
import msq_room_routes as rooms


def sample(q):
    sites, steps, _ = batch.providers()
    ctx = batch.context(batch.ROOT, q)
    ctx.pop("items")
    return ctx, [sites.make_offer(ctx), *steps.make_steps(ctx), sites.make_report(ctx)]


class RoomRouteTests(unittest.TestCase):
    def route(self, q):
        ctx, stages = sample(q)
        original = deepcopy((ctx, stages))
        route = rooms.bind(ctx, stages)
        self.assertIsNotNone(route)
        self.assertEqual((ctx, stages), original)
        self.assertEqual(route[:-2], stages[:-2])
        self.assertEqual([s["seq"] for s in route], [s["seq"] for s in stages])
        self.assertFalse(any(s["block"] for s in route))
        self.assertFalse(batch.unbound_content(ctx, route))
        self.assertIsNone(rooms.bind(ctx, route))
        self.assertEqual(route[-1]["op"], "complete")
        visit, report = (s["sites"][0] for s in route[-2:])
        self.assertTrue(visit["fade"] and report["fade"])
        self.assertNotIn("rewardScene", visit)
        self.assertEqual(report["rewardScene"], report["scenes"][-1])
        for key in ("actor", "instance", "kind", "position", "territory"):
            self.assertEqual(report[key], stages[-1]["sites"][0][key])
        for site in (visit, report):
            marker = land.review_pops(ctx, site["move"]["pop"])[site["move"]["pop"]]
            zone, pop, _, position, yaw = marker["pin"]
            self.assertEqual(site["move"], dict(territory=zone, pop=pop, position=list(position), yaw=yaw))
        return ctx, route, visit, report

    def test_reception_wait_has_no_synthetic_warp_or_second_dialogue(self):
        ctx, stages = sample(67777)
        route = rooms.bind(ctx, stages)
        self.assertEqual(stages[1], batch.blocked(1, "wait-at-location"))
        self.assertEqual([route[0], *route[2:]], [stages[0], *stages[2:]])
        self.assertEqual(route[1], dict(seq=1, op="wait", block="", sites=[
            dict(kind="eobj", actor=2006864, instance=6188047, territory=395,
                 position=[-2.781, 0.015, 0.108], scenes=[3], clips=[3], fade=False, eventAction=12)]))
        self.assertEqual(route[2]["sites"][0]["scenes"], [4])
        self.assertEqual(route[-1]["sites"][0]["scenes"], [5, 6])
        self.assertEqual(route[-1]["sites"][0]["clips"], [6])
        self.assertFalse(batch.unbound_content(ctx, route))
        self.assertIsNone(rooms.bind(ctx, route))
        for change in ("action", "todo", "clip", "end"):
            with self.subTest(change=change):
                altered, before = deepcopy((ctx, stages))
                if change == "action":
                    altered["raw"]["defines"]["EVENT_ACTION_WAITING2_MIDDLE"]["value"] = 13
                elif change == "todo":
                    altered["story"]["objectives"]["todos"][0]["levels"] = [6185332]
                elif change == "clip":
                    altered["raw"]["scenes"][3]["steps"][1]["cutsceneIds"] = [1155]
                else:
                    before[-1] = batch.blocked(255, "reward-emote")
                self.assertIsNone(rooms.bind(altered, before))

    def test_audience_has_separate_gate_native_menu_and_final_reward(self):
        ctx, stages = sample(67177)
        before = deepcopy(stages)
        route = rooms.bind(ctx, stages)
        self.assertEqual(stages, before)
        self.assertEqual(route[0], before[0])
        self.assertEqual([s["op"] for s in route], ["accept", "complete"])
        gate, report = route[-1]["departure"], route[-1]["sites"][0]
        self.assertEqual((gate["actor"], gate["instance"], gate["territory"], gate["scenes"]),
                         (1011223, 5820725, 418, [9]))
        self.assertEqual((gate["move"]["territory"], gate["move"]["pop"]), (428, 5821838))
        self.assertNotIn("rewardScene", gate)
        self.assertEqual((report["actor"], report["instance"], report["territory"]), (1013183, 5861241, 428))
        self.assertEqual((report["scenes"], report["clips"], report["rewardScene"]), ([3, 4, 5], [3], 5))
        self.assertEqual((report["move"]["territory"], report["move"]["pop"]), (418, 5861401))
        self.assertNotIn("prompt", report)
        scenes = ctx["raw"]["scenes"]
        self.assertEqual([v["cutsceneIds"] for v in scenes[3]["steps"] if v["method"] == "PlayCutScene"],
                         [[858], [859], [861], [862]])
        self.assertEqual([v["args"] for v in scenes[4]["steps"] if v["method"] == "return"], [[]])
        self.assertEqual([v["args"] for v in scenes[9]["steps"] if v["method"] == "return"], [[{"result": 4}], []])
        self.assertFalse(batch.unbound_content(ctx, route))
        self.assertIsNone(rooms.bind(ctx, route))
        for scene, i, key, value in ((9, 5, "args", []), (3, 5, "cutsceneIds", [860]),
                                     (4, 47, "method", "YesNo"), (4, 78, "condition", None),
                                     (4, 154, "args", [1]), (5, 3, "condition", None)):
            with self.subTest(scene=scene, call=i):
                altered = deepcopy(ctx)
                altered["raw"]["scenes"][scene]["steps"][i][key] = value
                self.assertIsNone(rooms.bind(altered, stages))

    def test_compiler_keeps_all_four_complete_routes(self):
        adapters = batch.providers()
        for q in (67177, 67777, 67887, 70134):
            with self.subTest(q=q):
                ctx, stages = sample(q)
                row = batch.compile_row(batch.context(batch.ROOT, q), adapters)
                self.assertFalse(row["rewards"]["block"])
                self.assertTrue(all(not s["block"] for s in row["steps"]))
                self.assertEqual(row["steps"], rooms.bind(ctx, stages))

    def test_wait_then_lucia(self):
        ctx, route, visit, report = self.route(67887)
        self.assertEqual([s["op"] for s in route], ["accept", "wait", "complete"])
        self.assertEqual((visit["kind"], visit["actor"], visit["instance"], visit["territory"]),
                         ("eobj", 2007563, 6584852, 156))
        self.assertEqual((visit["eventAction"], visit["scenes"], visit["clips"]), (12, [3, 4], [4]))
        self.assertEqual((visit["move"]["territory"], visit["move"]["pop"]), (351, 6526732))
        self.assertEqual((report["actor"], report["instance"], report["scenes"], report["clips"]),
                         (1013167, 5860710, [6, 7], []))
        self.assertEqual((report["move"]["territory"], report["move"]["pop"]), (418, 6728836))
        self.assertNotIn("prompt", visit)
        self.assertNotIn("prompt", report)
        self.assertEqual(ctx["story"]["cutscenes"][0]["cutsceneId"], 1297)

    def test_two_separate_normal_prompts_and_two_movies(self):
        ctx, route, visit, report = self.route(70134)
        self.assertEqual([s["op"] for s in route], ["accept", "talk", "talk", "complete"])
        self.assertEqual(route[1]["sites"][0]["scenes"], [5])
        self.assertEqual((visit["actor"], visit["instance"], visit["territory"]), (1043846, 9331758, 1077))
        self.assertEqual((visit["scenes"], visit["clips"]), ([10, 11, 12], [12]))
        self.assertEqual((visit["move"]["territory"], visit["move"]["pop"]), (963, 9441908))
        self.assertEqual((report["actor"], report["instance"], report["territory"]), (1043847, 9332113, 963))
        self.assertEqual((report["scenes"], report["clips"]), ([17, 18, 19], [18]))
        self.assertEqual((report["move"]["territory"], report["move"]["pop"]), (1078, 9332328))
        for site, movie in ((visit, 2900), (report, 2901)):
            self.assertEqual(site["prompt"], "normal")
            calls = ctx["raw"]["scenes"][site["scenes"][0]]["steps"]
            ask, = (v for v in calls if v["method"] == "YesNo")
            cancel, = (v for v in calls if v["method"] == "CancelEventScene")
            self.assertEqual(cancel["condition"], f"not (ret#{ask['id']} == true)")
            self.assertEqual([v["args"] for v in calls if v["method"] == "return"], [[]])
            film = ctx["raw"]["scenes"][site["clips"][0]]["steps"]
            self.assertEqual([v["cutsceneIds"] for v in film if v["method"] == "PlayCutScene"], [[movie]])

    def test_partial_or_already_changed_stages_never_bind(self):
        for q in (67887, 70134):
            ctx, original = sample(q)
            for change in ("offer", "missing", "reason", "extra", "receiver", "reward", "double"):
                with self.subTest(q=q, change=change):
                    stages = deepcopy(original)
                    if change == "offer":
                        stages[0]["sites"][0]["actor"] += 1
                    elif change == "missing":
                        stages.pop(-2)
                    elif change == "reason":
                        stages[-2]["block"] = "scene-choice"
                    elif change == "extra":
                        stages[-2]["sites"].append(stages[0]["sites"][0])
                    elif change == "receiver":
                        stages[-1]["sites"][0]["instance"] += 1
                    elif change == "reward":
                        stages[-1] = batch.blocked(255, "reward-emote")
                    else:
                        stages.append(stages[-1])
                    before = deepcopy(stages)
                    self.assertIsNone(rooms.bind(ctx, stages))
                    self.assertEqual(stages, before)
        self.assertIsNone(rooms.bind({"id": 67888}, []))
        self.assertIsNone(rooms.bind({}, []))

    def test_changed_tc_evidence_stays_closed(self):
        for q in (67887, 70134):
            src, stages = sample(q)
            for change in ("lines", "action", "zone", "listener", "dispatch", "clip", "lane", "reward"):
                with self.subTest(q=q, change=change):
                    ctx = deepcopy(src)
                    if change == "lines":
                        ctx["story"]["text"]["dialogue"].clear()
                    elif change == "action":
                        ctx["raw"]["defines"]["EVENTACTION0" if q == 67887 else "ACTOR6"]["value"] += 1
                    elif change == "zone":
                        ctx["definition"]["zone"]["popRanges"].reverse()
                    elif change == "listener":
                        ctx["story"]["objectives"]["sequences"][-2]["listeners"][0]["role"] = "present"
                    elif change == "dispatch":
                        ctx["dispatch"]["override"] = True
                    elif change == "clip":
                        ctx["story"]["cutscenes"][0]["cutsceneId"] += 1
                    elif change == "lane":
                        ctx["lane"] = "hw-1"
                    else:
                        ctx["definition"]["steps"][-1]["type"] = "talk"
                    self.assertIsNone(rooms.bind(ctx, stages))

    def test_missing_or_inverted_cancel_is_rejected_for_each_question(self):
        src, stages = sample(70134)
        for n in (10, 17):
            for change in ("remove", "invert", "flag"):
                with self.subTest(scene=n, change=change):
                    ctx = deepcopy(src)
                    calls = ctx["raw"]["scenes"][n]["steps"]
                    cancel, = (v for v in calls if v["method"] == "CancelEventScene")
                    if change == "remove":
                        calls.remove(cancel)
                    elif change == "invert":
                        cancel["condition"] = cancel["condition"][5:-1]
                    else:
                        calls[-1]["args"] = [1]
                    self.assertIsNone(rooms.bind(ctx, stages))

    def test_mismatched_terrain_or_next_issuer_closes_the_whole_pair(self):
        original_read = batch.read
        for q in (67887, 70134):
            ctx, stages = sample(q)
            for i in (0, 1):
                with self.subTest(q=q, changed_marker=i):
                    records = land.review_pops(ctx)
                    point = list(records.values())[i]
                    point["pin"] = (*point["pin"][:-1], point["pin"][-1] + 0.1)
                    with patch.object(land, "review_pops", return_value=records):
                        self.assertIsNone(rooms.bind(ctx, stages))

            def changed_issuer(root, relative, *args):
                data = original_read(root, relative, *args)
                if relative == batch.STORY / f"msq/quests/{q+1}.json":
                    data["issuer"]["placement"]["territoryId"] += 1
                return data

            with self.subTest(q=q, changed_issuer=True), patch.object(batch, "read", side_effect=changed_issuer):
                self.assertIsNone(rooms.bind(ctx, stages))


if __name__ == "__main__":
    unittest.main()
