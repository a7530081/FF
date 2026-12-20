"""Local field-hunt evidence checks. These never start a host or publish a route."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_hunt as hunt


def sample(q, seq):
    ctx = batch.context(batch.ROOT, q)
    rows = ctx["definition"]["steps"]
    return ctx, rows[seq], rows[seq+1]["seq"]


class HuntEvidence(unittest.TestCase):
    def test_layouts_and_ranges(self):
        for q, seq, area, scene, bases, levels, names in (
            (67157, 1, 5864420, 2, [4483,4483,5053], [5864425,5864426,5937954], [3903,3903,4027]),
            (67161, 1, 5858517, 5, [4487,4490], [5864455,5864456], [3904,3905]),
            (67161, 2, 5858515, 11, [4488,4491,4491], [5864459,5864460,5864461], [3904,3905,3905]),
            (67164, 1, 5859080, 3, [4481,4479], [5885228,5885229], [3906,3907]),
            (67164, 2, 5859083, 9, [4491,4491], [5885231,5885232], [3905,3905]),
            (67164, 3, 5859086, 15, [4479,4479,5054], [5885233,5885234,5937955], [3907,3907,4028]),
        ):
            with self.subTest(q=q, seq=seq):
                args = sample(q, seq)
                stage = hunt.resolve(*args)
                self.assertEqual(set(stage), {"seq", "op", "block", "sites"})
                self.assertEqual((stage["seq"], stage["op"], stage["block"]), (seq, "kill", ""))
                self.assertEqual([v["actor"] for v in stage["sites"]], bases)
                self.assertEqual([v["instance"] for v in stage["sites"]], levels)
                trigger, = args[1]["eventRanges"]
                self.assertEqual([v["enemy"]["nameId"] for v in stage["sites"]], names)
                for site, kill in zip(stage["sites"], args[1]["kills"], strict=True):
                    self.assertEqual((site["kind"], site["territory"], site["position"],
                                      site["scenes"], site["clips"], site["fade"]),
                                     ("enemy", 400, kill["position"], [], [], False))
                    enemy = site["enemy"]
                    self.assertEqual((enemy["range"], enemy["scene"], enemy["counter"]), (area, scene, ""))
                    self.assertEqual((enemy["center"], enemy["radius"]), (trigger["position"], trigger["radius"]))
                    self.assertEqual(enemy["wave"], 2 if site["instance"] in (5937954, 5937955) else 1)
                    self.assertGreater(enemy["model"], 0)
                    self.assertGreater(enemy["scale"], 0)
                    self.assertIsInstance(enemy["yaw"], float)
                    self.assertTrue(enemy["name"])

    def test_same_base_must_use_ordered_listener_and_own_counter(self):
        args = sample(67162, 2)
        ctx, step, _ = args
        stage = hunt.resolve(*args)
        self.assertEqual([v["todoIndex"] for v in step["kills"]], [1, 1])
        self.assertEqual([(s["instance"], s["enemy"]["range"], s["enemy"]["counter"],
                           s["enemy"]["scene"], s["enemy"]["nameId"]) for s in stage["sites"]],
                         [(5864462, 5862327, "UI8BH", 9, 4052), (5864463, 5862328, "UI8AL", 11, 4052)])
        seq = next(v for v in ctx["story"]["objectives"]["sequences"] if v["seq"] == 2)
        for obj, key, value in ((seq["listeners"][3], "layoutInstanceId", 5864462),
                                (step["todos"][1], "counter", "UI8BH"),
                                (step, "eventRanges", step["eventRanges"][::-1]),
                                (step, "kills", step["kills"][::-1])):
            with self.subTest(field=key), patch.dict(obj, {key: value}):
                self.assertIsNone(hunt.resolve(*args))

    def test_branch_or_geometry_change_blocks_the_hunt(self):
        args = sample(67157, 1)
        ctx, step, _ = args
        raw = ctx["raw"]
        hooks = raw["hooks"]
        log = raw["scenes"][2]["steps"][0]
        target = ctx["story"]["objectives"]["todos"][0]["targets"][1]
        for obj, key, value in (
            (hooks["IsAcceptEvent"], "steps", []), (hooks["IsAnnounce"], "steps", []),
            (hooks["GetTodoArgs"]["steps"][1], "args", [1, 3]), (hooks["GetConditionId"], "steps", []),
            (hooks, "IsQualified", {"steps": [dict(method="return", args=[False])]}),
            (step["eventRanges"][0], "levelType", 51), (step["eventRanges"][0], "radius", 99),
            (step["kills"][0], "bnpcBaseId", 5053), (step["kills"][1], "levelRow", 5864425),
            (step["kills"][0], "position", [0,0,0]), (step["kills"][0], "bnpcNameId", 4027),
            (target, "layoutInstanceId", 1), (raw["defines"]["ENEMY1"], "value", 5864425),
            (raw["defines"]["EVENTRANGE0"], "value", 1), (step, "special", True),
            (step["interactions"][0], "completesStep", True), (log, "condition", ""), (log, "args", []),
            (raw["scenes"][3]["steps"][0], "args", [1]), (raw["scenes"][4], "steps", [log]),
        ):
            with self.subTest(field=key), patch.dict(obj, {key: value}):
                self.assertIsNone(hunt.resolve(*args))
        with patch.dict(hunt._NAMES, {}, clear=True):
            self.assertIsNone(hunt.resolve(*args))
        self.assertIsNone(hunt.resolve(ctx, step, 2))

    def test_model_and_placement_require_the_independent_level_binding(self):
        args = sample(67161, 2)
        ctx = args[0]
        source = hunt._bindings(ctx["root"])["67161"]
        enemy = source["enemies"]["ENEMY2"]
        identity = enemy["identityEvidence"]
        for bad in (dict(levelRowType=51), dict(layoutInstanceId=5864460),
                    dict(identityEvidence=dict(identity, modelCharaId=0)),
                    dict(identityEvidence=dict(identity, scale=0)), dict(yaw=0)):
            changed = dict(source, enemies=dict(source["enemies"], ENEMY2=dict(enemy, **bad)))
            with self.subTest(field=list(bad)), patch.object(hunt, "_bindings", return_value={"67161": changed}):
                self.assertIsNone(hunt.resolve(*args))

    def test_report_requires_exact_film_and_receiver(self):
        import msq_sites
        import msq_steps
        for q, order in ((67162, [19, 20, 21]), (67164, [21, 22])):
            ctx = batch.context(batch.ROOT, q)
            stages = [msq_sites.make_offer(ctx), *msq_steps.make_steps(ctx), msq_sites.make_report(ctx)]
            self.assertEqual(batch.unbound_content(ctx, stages), 'unbound-clip')
            result = hunt.bind_report(ctx, stages)
            end, = result[-1]["sites"]
            self.assertEqual((end["scenes"], end["rewardScene"], end["clips"]), (order, order[-1], order[-2:-1]))
            self.assertFalse(batch.unbound_content(ctx, result))
            film = next(s for s in ctx["raw"]["scenes"] if s["scene"] == order[-2])
            with patch.dict(film, steps=[]):
                self.assertIsNone(hunt.bind_report(ctx, stages))
            with patch.dict(stages[-1]["sites"][0], actor=1012760):
                self.assertIsNone(hunt.bind_report(ctx, stages))

    def test_displaced_range_does_not_consume_unrelated_scenes(self):
        args = sample(67164, 3)
        ctx = args[0]
        scenes = ctx["raw"]["scenes"]
        for obj, key, value in ((ctx["dispatch"], "unusedScenes", []), (scenes[15], "steps", scenes[16]["steps"]),
                                (scenes[16], "steps", scenes[21]["steps"]), (scenes[17], "steps", scenes[15]["steps"])):
            with self.subTest(field=key), patch.dict(obj, {key: value}):
                self.assertIsNone(hunt.resolve(*args))


if __name__ == "__main__":
    unittest.main()
