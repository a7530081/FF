"""Exercise the local TC quest catalogs without a client, server or character."""
from copy import deepcopy
import math
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_location_visits as locations
from msq_sites import make_offer, make_report
from msq_steps import make_steps


def source(q):
    ctx = batch.context(batch.ROOT, q)
    return ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)]


class LocationVisits(unittest.TestCase):
    def test_complete_route_and_exact_stage_identity(self):
        for q, changed in ((69145, {1, 3, 6}), (69984, {1, 4, 5, 6}),
                           (70396, {1, 3, 4, 6}), (70426, {2, 5, 6})):
            with self.subTest(q=q):
                ctx, original = source(q)
                before = deepcopy(original)
                result = locations.bind(ctx, original)
                self.assertIsNotNone(result)
                self.assertEqual(original, before)
                self.assertIsNone(locations.bind(ctx, result))
                self.assertFalse(batch.unbound_content(ctx, result))
                for row, prior, stage in zip(ctx["definition"]["steps"], original, result, strict=True):
                    self.assertEqual(row["seq"], stage["seq"])
                    self.assertFalse(stage["block"])
                    self.assertEqual(prior != stage, row["seq"] in changed)
                    self.assertIs(locations.matches(ctx, stage), row["seq"] in changed)

    def test_wait_objects_and_wrong_actions(self):
        for q, seq, expected in ((69145, 3, (819, 2009903, 7931485, [13], 12)),
                                 (69984, 1, (956, 2012226, 8957090, [3, 4], 13)),
                                 (70396, 1, (987, 2013592, 10312637, [2, 3], 12)),
                                 (70426, 2, (1187, 2013635, 10279291, [18], 12))):
            with self.subTest(q=q):
                ctx, original = source(q)
                wait = locations.bind(ctx, original)[seq]
                site, = wait["sites"]
                self.assertEqual((wait["op"], site["kind"]), ("wait", "eobj"))
                self.assertEqual((site["territory"], site["actor"], site["instance"],
                                  site["scenes"], site["eventAction"]), expected)
                for error in ({"instance": site["instance"] + 1}, {"eventAction": 11},
                              {"eventAction": float(expected[-1])}, {"scenes": [999]}):
                    self.assertFalse(locations.matches(ctx, dict(wait, sites=[dict(site, **error)])))

    def test_bridge_is_a_separate_gate_and_arrival(self):
        ctx, route = source(69145)
        result = locations.bind(ctx, route)
        meeting, = result[1]["sites"]
        self.assertEqual((meeting["scenes"], meeting["clips"]), ([3, 4], [4]))
        gate, arrival = result[6]["departure"], result[6]["sites"][0]
        self.assertEqual((gate["actor"], gate["instance"], gate["territory"], gate["scenes"]),
                         (1028305, 7944371, 813, [30]))
        self.assertEqual(gate["move"], dict(territory=815, pop=7931496,
                                           position=[-561.315, 38.125, -666.994], yaw=1.96333498))
        self.assertEqual((arrival["actor"], arrival["instance"], arrival["territory"], arrival["clips"]),
                         (5020000, 7931497, 815, [29]))
        self.assertNotEqual(gate["move"]["position"], arrival["position"])
        self.assertFalse(locations.matches(ctx, dict(result[6], departure=dict(gate, scenes=[29]))))
        self.assertFalse(locations.matches(ctx, dict(result[6], sites=[dict(arrival, clips=[])])))
        with patch.object(locations.landing, "review_pops", return_value={}):
            self.assertIsNone(locations.bind(ctx, route))
            self.assertFalse(locations.matches(ctx, result[1]))

    def test_race_camera_and_cancel_move_are_not_warps(self):
        ctx, route = source(70426)
        result = locations.bind(ctx, route)
        self.assertEqual(result[1], route[1])
        for seq, actor, instance, scene in ((5, 1046839, 10279302, 32), (6, 1046844, 10279360, 38)):
            site, = result[seq]["sites"]
            self.assertEqual((site["actor"], site["instance"], site["scenes"]), (actor, instance, [scene]))
            self.assertNotIn("move", site)
            self.assertFalse(locations.matches(ctx, dict(result[seq], sites=[dict(site, actor=1046849)])))
        raw = deepcopy(ctx["raw"])
        handler = next(h for h in raw["scenes"] if h["scene"] == 32)
        next(v for v in handler["steps"] if v["method"] == "jmp")["raw"]["target"] += 1
        self.assertIsNone(locations.bind(dict(ctx, raw=raw), route))

    def test_harbor_and_elevator_confirmations(self):
        ctx, route = source(69984)
        result = locations.bind(ctx, route)
        wait, lift, guide = [result[i]["sites"][0] for i in (1, 4, 5)]
        self.assertEqual((wait["prompt"], wait["clips"], wait["move"]["pop"]), ("normal", [4], 8957115))
        self.assertEqual((lift["prompt"], lift["scenes"], lift["move"]["pop"]), ("normal", [17], 8957094))
        self.assertEqual((guide["actor"], guide["scenes"]), (1040468, [18]))
        self.assertFalse(locations.matches(ctx, dict(result[1], sites=[dict(wait, prompt="direct")])))
        self.assertFalse(locations.matches(ctx, dict(result[4], sites=[dict(lift, move=wait["move"])])))
        raw = deepcopy(ctx["raw"])
        movie = next(row for row in raw["scenes"] if row["scene"] == 4)
        movie["steps"][4]["args"][2]["expr"] = "0"
        self.assertIsNone(locations.bind(dict(ctx, raw=raw), route))

    def test_facility_uses_scene_cylinder_not_todo_hint(self):
        ctx, route = source(69984)
        stage = locations.bind(ctx, route)[6]
        site, = stage["sites"]
        self.assertEqual(stage["op"], "arrival")
        self.assertEqual((site["actor"], site["instance"], site["radius"], site["halfHeight"]),
                         (5000000, 8957095, 145, 25))
        self.assertEqual(site["position"], [-277.927, -201.6335, 301.7741])
        self.assertEqual((site["scenes"], site["clips"], site["fade"], site["move"]["pop"]),
                         ([20], [], True, 9063822))
        # The previous NPC is outside the volume. The landing is inside
        # it, near the next NPC. This also catches radius vs diameter errors.
        def inside(point):
            dx, dy, dz = [x-y for x, y in zip(point, site["position"], strict=True)]
            return math.hypot(dx, dz) <= site["radius"] and abs(dy) <= site["halfHeight"]

        projected = locations.bind(ctx, route)
        self.assertFalse(inside(projected[5]["sites"][0]["position"]))
        self.assertTrue(inside(site["move"]["position"]))
        self.assertLess(math.dist(projected[-1]["sites"][0]["position"], site["move"]["position"]), 4)
        hint = ctx["definition"]["steps"][6]["areaRows"][0]
        for error in ({"instance": hint["levelRow"]}, {"position": hint["position"]}, {"radius": 100},
                      {"clips": [20]}, {"fade": False}, {"halfHeight": 24}):
            self.assertFalse(locations.matches(ctx, dict(stage, sites=[dict(site, **error)])))

    def test_boarding_and_disembarking_are_distinct(self):
        ctx, route = source(70396)
        result = locations.bind(ctx, route)
        self.assertEqual(result[1]["sites"][0]["move"]["pop"], 10340549)
        for seq, expected in ((3, (1046493, 962, 7, 10339996, 1206, 10339984, 6)),
                              (6, (1046502, 1206, 37, 10312565, 1185, 10312696, 35))):
            stage = result[seq]
            gate, arrival = stage["departure"], stage["sites"][0]
            self.assertEqual((gate["actor"], gate["territory"], gate["scenes"][0], gate["move"]["pop"],
                              arrival["territory"], arrival["instance"], arrival["clips"][0]), expected)
            self.assertEqual(gate["move"]["territory"], arrival["territory"])
            self.assertNotEqual(gate["move"]["position"], arrival["position"])
            self.assertFalse(locations.matches(ctx, dict(stage, departure=dict(gate, scenes=[36]))))
            self.assertFalse(locations.matches(ctx, dict(stage, departure=dict(gate, actor=1046492))))
        self.assertFalse(locations.matches(ctx, dict(result[3], departure=result[6]["departure"])))

    def test_five_initial_speeches_exclude_repeats_and_reboarding(self):
        ctx, route = source(70396)
        stage = locations.bind(ctx, route)[4]
        self.assertEqual(stage["counter"], "UI8AL")
        self.assertEqual([(s["actor"], s["scenes"]) for s in stage["sites"]],
                         [(1047584, [8]), (1046495, [10]), (1046496, [12]), (1046497, [14]), (1046498, [16])])
        self.assertEqual({s["territory"] for s in stage["sites"]}, {1206})
        for error in ({"actor": 1046492}, {"scenes": [9]}, {"scenes": [33]}):
            bad = [dict(stage["sites"][0], **error), *stage["sites"][1:]]
            self.assertFalse(locations.matches(ctx, dict(stage, sites=bad)))
        self.assertFalse(locations.matches(ctx, dict(stage, sites=stage["sites"][:-1])))

    def test_shore_reentry_is_evidence_only(self):
        ctx, route = source(70396)
        calls = locations.sites._script(ctx)
        shore = locations._shore(ctx, calls)
        self.assertEqual((shore["actor"], shore["instance"], shore["territory"]), (1046492, 10312219, 962))
        self.assertEqual(shore["position"], [138.444, -16.147, 221.393])
        self.assertEqual(calls[23], calls[34])
        self.assertEqual(calls[36], calls[37])
        result = locations.bind(ctx, route)
        gates = [stage["departure"] for stage in result if "departure" in stage]
        self.assertEqual([g["move"]["pop"] for g in gates], [10339996, 10312565])
        self.assertNotIn(shore["actor"], [g["actor"] for g in gates])
        self.assertNotIn(10833701, [g["move"]["pop"] for g in gates])
        # A shore action cannot satisfy the disembarking requirement.
        self.assertFalse(locations.matches(ctx, dict(result[6], departure=shore)))

    def test_altered_sources_and_partial_routes_remain_closed(self):
        ctx, route = source(69145)
        for key in ("raw", "story", "definition", "dispatch"):
            self.assertIsNone(locations.bind(dict(ctx, **{key: dict(ctx[key], changed=True)}), route))
        changed = deepcopy(route)
        changed[2]["sites"][0]["position"][0] += .01
        self.assertIsNone(locations.bind(ctx, changed))
        self.assertIsNone(locations.bind(ctx, route[:-1]))
        self.assertIsNone(locations.bind(dict(ctx, id=70426), route))
        self.assertIsNone(locations.bind(dict(ctx, id=69145.0), route))
        self.assertFalse(locations.matches(ctx, {"seq": True}))
        self.assertFalse(locations.matches(ctx, {"seq": 254}))
        self.assertFalse(locations.matches(ctx, {}))


if __name__ == "__main__":
    unittest.main()
