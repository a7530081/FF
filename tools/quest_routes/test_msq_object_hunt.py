"""Read-only TC route compiler checks. No host, saves or game process."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_object_hunt as hunt
import msq_sites
import msq_steps

# (object, layout, native pair, death counter, enemy base and layout)
_GROUPS = {
    67120: ((2005403, 5856575, [4, 5], "UI8BL", [(4376, 5856610), (4376, 5856611)]),
            (2005404, 5856576, [10, 11], "UI8AL", [(4376, 5856612), (4376, 5856613), (4376, 5856614)]),
            (2005405, 5856577, [18, 19], "UI8BH", [(4376, 5856615), (4376, 5856616)])),
    67195: ((2005532, 5860200, [5, 6], "UI8AL", [(4375, 5860146), (4375, 5860149), (4375, 5860150)]),),
    67771: ((2006869, 6200208, [8, 9], "UI8BH", [(5538, 6185517), (5537, 6185518), (5538, 6185519)]),
            (2006870, 6200209, [21, 22], "UI8AL", [(5539, 6200474), (5539, 6200475)])),
}


def sample(q):
    ctx = batch.context(batch.ROOT, q)
    rows = ctx["definition"]["steps"]
    step, = (r for r in rows if r["type"] == "kill")
    return ctx, step, rows[step["seq"] + 1]["seq"]


def stages(ctx):
    return [msq_sites.make_offer(ctx), *msq_steps.make_steps(ctx), msq_sites.make_report(ctx)]


class ObjectHunt(unittest.TestCase):
    def test_compile_reviewed_quests(self):
        for q, zone, name_id, name, model in ((67120, 397, 3893, "冰柱元精", 382),
                                             (67195, 399, 3908, "陷阱智蛙", 1075),
                                             (67771, 397, 4712, "幽狼", 161)):
            with self.subTest(q=q):
                ctx, step, following = sample(q)
                old = stages(ctx)
                before = deepcopy(old)
                result = hunt.bind(ctx, old)
                self.assertEqual(old, before)
                self.assertEqual(result, batch.compile_row(ctx, batch.providers())["steps"])
                self.assertFalse(any(s["block"] for s in result))
                self.assertFalse(batch.unbound_content(ctx, result))
                stage = result[step["seq"]]
                self.assertEqual(stage, hunt.resolve(ctx, step, following))
                self.assertTrue(hunt.matches(ctx, stage))
                self.assertEqual(stage["op"], "kill")
                if q == 67195:
                    self.assertNotIn("huntGroupCounter", stage)
                else:
                    self.assertEqual(stage["huntGroupCounter"], "UI8AH")
                self.assertEqual(len(stage["sites"]), sum(len(v[-1]) for v in _GROUPS[q]))
                for site, group in zip(stage["triggers"], _GROUPS[q], strict=True):
                    actor, layout, pair, counter, members = group
                    self.assertEqual(site, dict(kind="eobj", actor=actor, instance=layout,
                                                territory=zone, position=site["position"],
                                                scenes=pair, clips=[], fade=False))
                    enemies = [v for v in stage["sites"] if v["enemy"]["range"] == layout]
                    self.assertEqual([(v["actor"], v["instance"]) for v in enemies], members)
                    for enemy in enemies:
                        data = enemy["enemy"]
                        self.assertEqual((enemy["kind"], enemy["territory"], enemy["scenes"],
                                          enemy["clips"], enemy["fade"]), ("enemy", zone, [], [], False))
                        self.assertEqual((data["counter"], data["scene"], data["center"], data["radius"],
                                          data["wave"]), (counter, pair[-1], site["position"], 6.0, 1))
                        self.assertEqual((data["nameId"], data["name"], data["model"]), (name_id, name, model))
                if q == 67120:
                    self.assertEqual(result[1]["op"], "talk")
                    self.assertEqual(result[1]["sites"], [dict(kind="npc", actor=1011236, instance=5787491,
                        territory=397, position=[446.0059, 217.9446, 764.0649], scenes=[2], clips=[], fade=False)])
                if q == 67195:
                    report, = result[-1]["sites"]
                    self.assertEqual((report["scenes"], report["clips"], report["fade"]), ([15, 16], [16], False))
                    self.assertEqual(report["move"], dict(territory=463, pop=5860263,
                        position=[19.541, 38.436, 9.769], yaw=-0.0306817))
                if q == 67771:
                    self.assertEqual(len(step["kills"]), 3)
                    self.assertEqual(stage["sites"][1]["enemy"]["scale"], 1.7999999523162842)
                    self.assertEqual(stage["sites"][-1]["position"], [440.78, 165.04, 331.358])
                    self.assertEqual([t["position"] for t in stage["triggers"]],
                                     [[334.8059, 186.1346, 442.2343], [439.9939, 165.4578, 344.7775]])

    def test_stale_input_and_incomplete_report(self):
        for q, groups in _GROUPS.items():
            with self.subTest(q=q):
                ctx, step, following = sample(q)
                old = stages(ctx)
                bad = deepcopy(old)
                bad[-1] = batch.blocked(255, "missing")
                self.assertIsNone(hunt.bind(ctx, bad))
                self.assertIsNone(hunt.resolve(ctx, step, 0))
                self.assertIsNone(hunt.resolve(ctx, deepcopy(step), following))
                scene = ctx["raw"]["scenes"][groups[0][2][-1]]
                item = ctx["story"]["text"]["journal"][3] if q == 67195 else (
                    ctx["story"]["text"]["todo"][step["todos"][0]["index"]])
                for obj, field, value in ((scene["steps"][0], "condition", ""),
                                          (item, "rawHex", ""), (step["todos"][0], "qty", 1),
                                          (ctx["raw"]["defines"]["ENEMY0"], "value", 0),
                                          (ctx["story"]["enemies"][-1], "layoutInstanceId", 0)):
                    with patch.dict(obj, {field: value}):
                        self.assertIsNone(hunt.bind(ctx, old), field)
                proof = hunt._evidence(ctx)
                proof["groups"][0]["enemies"][0][4] += 1
                with patch.object(hunt, "_evidence", return_value=proof):
                    self.assertIsNone(hunt.bind(ctx, old))

    def test_reject_modified_trigger_or_enemy(self):
        for q in _GROUPS:
            with self.subTest(q=q):
                args = sample(q)
                stage = hunt.resolve(*args)
                ctx = args[0]
                obj, enemy = stage["triggers"][0], stage["sites"][0]["enemy"]
                for target, field, value in ((stage, "huntGroupCounter", "UI8AL"),
                                             (stage, "sites", stage["sites"][:-1]),
                                             (obj, "scenes", obj["scenes"][-1:]),
                                             (obj, "eventAction", 1), (obj, "instance", 0),
                                             (enemy, "range", 0), (enemy, "wave", True),
                                             (enemy, "counter", ""), (enemy, "nameId", 1)):
                    with patch.dict(target, {field: value}):
                        self.assertFalse(hunt.matches(ctx, stage), field)

    def test_missing_ross_and_wrong_cave(self):
        ctx, _, _ = sample(67120)
        old = stages(ctx)
        with patch.object(hunt.area, "resolve", return_value=None):
            self.assertIsNone(hunt.bind(ctx, old))
        ctx, _, _ = sample(67195)
        old = stages(ctx)
        with patch.object(hunt.landing, "review_pops", return_value={}):
            self.assertIsNone(hunt.bind(ctx, old))
        old[-1]["sites"][0]["move"] = {"territory": 399}
        self.assertIsNone(hunt.bind(ctx, old))

    def test_reject_marker_drift(self):
        ctx, step, following = sample(67771)
        read = batch.read

        def changed(root, path, *args):
            data = read(root, path, *args)
            if str(path).endswith("scene/markers.json"):
                obj, = (v for v in data["markers"]["eventObjects"] if v["InstanceId"] == 6200209)
                obj["position"][0] += .001
            return data

        with patch.object(batch, "read", side_effect=changed):
            self.assertIsNone(hunt.resolve(ctx, step, following))


if __name__ == "__main__":
    unittest.main()
