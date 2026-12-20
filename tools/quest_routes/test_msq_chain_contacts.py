"""Regression and counterexamples for the six complete dialogue chains."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_chain_contacts as chains
import msq_sites as sites
import msq_steps as steps


_PLANS = {
    67139: ([[0, 1], [4, 5], [8, 9], [12, 13]], [4, 9, 13], [2]),
    67187: ([[0, 1], [3], [5, 6, 7], [11]], [3, 6], []),
    67188: ([[0, 1], [3, 4], [8], [12, 13], [15]], [4, 13], []),
    67692: ([[0, 1], [2, 3], [6], [13], [20]], [3], [1]),
    67889: ([[0, 1], [4, 5], [6], [7]], [5], []),
    70494: ([[0, 1], [4, 5, 6], [9], [11], [17, 18], [24]], [11, 18], [1, 4]),
}
_MOVES = {
    (67139, 2): (418, 5862870, [111.562, 24.389, -10.183], -0.3172502),
    (67188, 1): (133, 5861505, [-158.003, 4.0, -7.494], 2.82110881),
    (67188, 3): (132, 5862298, [39.104, -8.0, 99.832], -2.04577232),
    (67692, 0): (419, 5827750, [14.334, 16.01, -7.501], -1.57045102),
    (67692, 1): (418, 5827491, [111.128, 24.383, -8.102], -0.20859304),
    (67889, 1): (133, 6530874, [-160.749, 4.0, -10.616], 2.24467299),
    (70494, 1): (1192, 10406920, [-531.133, -10.0, -470.639], 0.5729895),
    (70494, 4): (1192, 10866546, [-501.127, 18.99, -836.814], -3.08440156),
}


def sample(q):
    c = batch.context(batch.ROOT, q)
    return c, [sites.make_offer(c), *steps.make_steps(c), sites.make_report(c)]


class ChainTests(unittest.TestCase):
    def test_complete_routes_preserve_source_and_cover_every_movie(self):
        for q, (expected, clips, prompts) in _PLANS.items():
            with self.subTest(q=q):
                c, source = sample(q)
                records = [c[k] for k in ("story", "definition", "raw", "dispatch")]
                before = deepcopy([source, records])
                self.assertGreater(sum(bool(v["block"]) for v in source), 1)
                result = chains.bind(c, source)
                self.assertEqual(before, [source, records])
                self.assertEqual([v["seq"] for v in source], [v["seq"] for v in result])
                self.assertFalse(any(v["block"] for v in result))
                self.assertFalse(batch.unbound_content(c, result))
                self.assertEqual([s["sites"][0]["scenes"] for s in result], expected)
                self.assertEqual([n for s in result for n in s["sites"][0]["clips"]], clips)
                self.assertEqual([v["seq"] for v in result if v["sites"][0].get("prompt") == "normal"], prompts)
                self.assertEqual(result[-1], source[-1])
                self.assertIsNone(chains.bind(c, result))
                for stage in result:
                    site, = stage["sites"]
                    key = q, stage["seq"]
                    if key in _MOVES:
                        z, p, pos, yaw = _MOVES[key]
                        self.assertEqual(site["move"], dict(territory=z, pop=p, position=pos, yaw=yaw))
                    else:
                        self.assertNotIn("move", site)
                    if key != (67188, 1):
                        self.assertNotIn("departure", stage)

    def test_lotus_entry_does_not_complete_the_objective(self):
        c, stages = sample(67188)
        visit = chains.bind(c, stages)[1]
        main, = visit["sites"]
        gate = visit["departure"]
        self.assertEqual((gate["actor"], gate["instance"], gate["territory"], gate["scenes"]),
                         (1000460, 3854439, 133, [5]))
        self.assertEqual(gate["move"], dict(territory=205, pop=3877982,
                                             position=[42.652, 5.816, 39.552], yaw=-2.3076874))
        self.assertFalse(gate["fade"] or gate["clips"])
        self.assertEqual((main["actor"], main["instance"], main["territory"]), (1003027, 3877984, 205))
        self.assertTrue(main["fade"])
        self.assertEqual(main["move"]["territory"], gate["territory"])

    def test_journal_and_interaction_guard_are_distinct(self):
        for hook, old, new in (("GetTodoArgs", "UI8AH", "UI8AL"), ("IsAcceptEvent", "UI8AL", "UI8AH")):
            with self.subTest(hook=hook):
                c, stages = sample(67139)
                ops = c["raw"]["hooks"][hook]["steps"]
                if hook == "GetTodoArgs":
                    value = next(v["args"][0] for v in ops if old in str(v["args"]))
                    value["expr"] = value["expr"].replace(old, new)
                else:
                    gate = next(v for v in ops if "p3 == ACTOR5" in v.get("condition", "") and v["args"] == [False])
                    gate["condition"] = gate["condition"].replace(old, new)
                self.assertIsNone(chains.bind(c, stages))

    def test_flight_uses_native_paths_and_dismount_before_landing(self):
        c, stages = sample(70494)
        trip = chains.bind(c, stages)
        path_file = "work/codex/cache/territories/x6f3/scene/markers.json"
        doc = batch.read(c["root"], path_file, 32 << 20)
        paths = {p["InstanceId"] for p in doc["markers"]["clientPaths"]
                 if p["type"] == "ClientPath" and p["layer"] == "QST_KinGmf113"}
        self.assertEqual(paths, {10404499, 10404501, 10404375, 10404498})
        flight = trip[1]["sites"][0]
        self.assertEqual((flight["actor"], flight["instance"], flight["territory"]), (1048004, 10401218, 1192))
        self.assertTrue(flight["fade"])
        self.assertFalse(flight["clips"])
        terminal = trip[4]["sites"][0]
        self.assertEqual(terminal["scenes"], [17, 18])
        self.assertIn("無法復原", next(v["text"] for v in c["raw"]["scenes"][17]["steps"]
                                 if v["method"] == "SystemTalk"))

    def test_no_partial_recovery_or_mutated_neighbor(self):
        for q in _PLANS:
            c, stages = sample(q)
            for fault in ("sibling", "reason", "offer", "flag", "reward", "duplicate"):
                with self.subTest(q=q, fault=fault):
                    rows = deepcopy(stages)
                    if fault == "sibling":
                        rows[1] = dict(seq=1, op="talk", block="", sites=rows[0]["sites"])
                    elif fault == "reason":
                        rows[1]["block"] = "scene-choice"
                    elif fault == "offer":
                        rows[0]["sites"][0]["actor"] += 1
                    elif fault == "flag":
                        site = rows[0]["sites"][0]
                        site["fade"] = int(site["fade"])
                    elif fault == "reward":
                        rows[-1]["sites"][0]["scenes"].append(999)
                    else:
                        rows.append(deepcopy(rows[-1]))
                    self.assertIsNone(chains.bind(c, rows))

    def test_reject_missing_or_changed_native_operation_per_quest(self):
        for q, scene, method in (
            (67139, 4, "PlayCutScene"), (67139, 8, "CancelEventScene"),
            (67187, 3, "PlayCutScene"), (67187, 5, "Talk"), (67187, 7, "Talk"),
            (67188, 5, "return"), (67188, 8, "Talk"), (67188, 13, "PlayCutScene"),
            (67692, 1, "FadeOut"), (67692, 2, "YesNo"), (67692, 3, "PlayCutScene"),
            (67889, 4, "Talk"), (67889, 5, "PlayCutScene"), (67889, 6, "Talk"),
            (70494, 4, "CancelEventScene"), (70494, 5, "SetFlying"), (70494, 5, "PathMove"),
            (70494, 6, "SetMount"), (70494, 17, "SystemTalk"), (70494, 18, "ContinueEventBGMUntilWarp"),
        ):
            with self.subTest(q=q, scene=scene, method=method):
                c, stages = sample(q)
                ops = c["raw"]["scenes"][scene]["steps"]
                ops.remove(next(v for v in ops if v["method"] == method))
                self.assertIsNone(chains.bind(c, stages))

    def test_source_conflicts_are_closed_for_each_route(self):
        for q in _PLANS:
            c, stages = sample(q)
            for key in ("story", "definition", "raw", "dispatch"):
                with self.subTest(q=q, key=key):
                    changed = dict(c, **{key: deepcopy(c[key])})
                    if key == "story":
                        changed[key]["objectives"]["todos"][0]["targets"][0]["id"] += 1
                    elif key == "definition":
                        changed[key]["steps"][1]["tradeItems"] = [1]
                    elif key == "raw":
                        changed[key]["hooks"]["IsAcceptEvent"]["steps"].pop(0)
                    else:
                        changed[key]["override"] = True
                    self.assertIsNone(chains.bind(changed, stages))

    def test_marker_drift_or_swapped_return_cannot_pass(self):
        for q in (67139, 67188, 67692, 67889, 70494):
            c, rows = sample(q)
            markers = chains.land.review_pops(c)
            for pop in markers:
                with self.subTest(q=q, pop=pop):
                    changed = deepcopy(markers)
                    changed[pop]["pin"] = (*changed[pop]["pin"][:-1], 0)
                    with patch.object(chains.land, "review_pops", return_value=changed):
                        self.assertIsNone(chains.bind(c, rows))


if __name__ == "__main__":
    unittest.main()
