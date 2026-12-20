"""Small offline checks for the three independent TC watches in 65959."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_fork_hunt as fork
import msq_sites as sites
from msq_steps import make_steps


def source():
    ctx = batch.context(batch.ROOT, 65959)
    return ctx, [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)]


class ForkHunt(unittest.TestCase):
    def test_three_casts_and_eleven_tc_placements(self):
        ctx, base = source()
        original = deepcopy(base)
        route = fork.bind(ctx, base)
        self.assertEqual(base, original)
        self.assertFalse(batch.unbound_content(ctx, route) or any(v["block"] for v in route))
        self.assertEqual([v["seq"] for v in route if fork.matches(ctx, v)], [4, 7, 10])
        self.assertEqual([a["seq"] for a, b in zip(route, base, strict=True) if a != b], [4, 7, 10])
        self.assertTrue(route[1]["sites"][0]["fade"])
        look = {23: (49, 2, 23), 130: (99, 2, 3342), 24: (104, 1, 24), 305: (265, 2, 236)}
        for seq, actor, row, placements, bases in (
                (4, 2005065, 5607524, [5607525, 5607526, 5607527], [23]*3),
                (7, 2005066, 5607529, [5607530, 5607531, 5607534], [130, 130, 24]),
                (10, 2005067, 5607536, [5607537, 5607538, 5607540, 5607541, 5607542], [305]*5)):
            with self.subTest(seq=seq):
                stage = route[seq]
                self.assertEqual(stage["op"], "kill")
                self.assertNotIn("huntGroupCounter", stage)
                obj, = stage["triggers"]
                anchor, = ctx["definition"]["steps"][seq]["targetEobj"]
                self.assertEqual(obj, dict(kind="eobj", actor=actor, instance=row, territory=153,
                                           position=anchor["position"], scenes=[], clips=[], fade=False, eventAction=56))
                self.assertEqual([s["instance"] for s in stage["sites"]], placements)
                self.assertEqual([s["actor"] for s in stage["sites"]], bases)
                for site in stage["sites"]:
                    enemy = site["enemy"]
                    self.assertEqual((enemy["model"], enemy["scale"], enemy["nameId"]), look[site["actor"]])
                    self.assertEqual((enemy["range"], enemy["center"]), (row, obj["position"]))
                    self.assertEqual((enemy["scene"], enemy["wave"], enemy["counter"]), (-1, 1, ""))

    def test_reject_fabricated_scene_wrong_trigger_or_kill(self):
        ctx, base = source()
        route = fork.bind(ctx, base)
        for key, value in (("eventAction", 50), ("instance", 5607524), ("scenes", [17, 18])):
            stage = deepcopy(route[7])
            stage["triggers"][0][key] = value
            self.assertFalse(fork.matches(ctx, stage))
        for key, value in (("scene", 18), ("counter", "UI8AL"), ("wave", 2), ("wave", True),
                           ("model", 104), ("nameId", 112), ("range", 5607536)):
            stage = deepcopy(route[7])
            stage["sites"][0]["enemy"][key] = value
            self.assertFalse(fork.matches(ctx, stage))
        stage = deepcopy(route[10])
        stage["sites"][-1] = stage["sites"][0]
        self.assertFalse(fork.matches(ctx, stage))

    def test_all_stations_and_talks_are_atomic(self):
        ctx, base = source()
        self.assertIsNone(fork.bind(dict(ctx, id=65958), base))
        self.assertIsNone(fork.bind(ctx, base[:-1]))
        altered = deepcopy(base)
        altered[8]["sites"][0]["scenes"] = [25]
        self.assertIsNone(fork.bind(ctx, altered))
        ctx["definition"]["trial"]["eventEnemies"][4]["eventEnemy"]["levelRow"] = 5607530
        self.assertIsNone(fork.bind(ctx, base))

    def test_cast_duration_owner_handler_and_missing_terrain(self):
        ctx, base = source()
        with patch.object(fork, "_terrain", side_effect=FileNotFoundError):
            self.assertIsNone(fork.bind(ctx, base))
        markers, action = fork._objects(ctx)
        with self.assertRaises(ValueError):
            fork._trigger(ctx, ctx["definition"]["steps"][4], ctx["story"]["objectives"]["todos"][3],
                          0, markers, dict(action, CastTime=1))
        ctx["raw"]["scenes"][7]["steps"][0]["condition"] = ""
        self.assertIsNone(fork.bind(ctx, base))


if __name__ == "__main__":
    unittest.main()
