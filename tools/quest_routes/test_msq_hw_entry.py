"""Check the two TC gateway transfers offline, including refusal branches."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_hw_entry as gateway
import msq_sites as sites
from msq_steps import make_steps


def source(q):
    ctx = batch.context(batch.ROOT, q)
    return ctx, [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)]


class HeavenswardEntry(unittest.TestCase):
    def test_gateway_pairs(self):
        for q, seq, actor, instance, origin, ask, zone, pop, point, yaw, movie in (
                (67116, 2, 1012309, 5851901, 155, 5, 418, 5851918, [-1.15, 1.328, 93.702], -2.48711657, 8),
                (67119, 1, 1012331, 5857233, 418, 2, 397, 5856605, [475.0, 225.002, 798.0], -3.14159257, 4)):
            with self.subTest(q=q):
                ctx, base = source(q)
                original = deepcopy(base)
                route = gateway.bind(ctx, base)
                self.assertEqual(original, base)
                self.assertEqual(route[:1] + route[seq+2:], base[:1] + base[seq+2:])
                self.assertFalse(any(v["block"] for v in route) or batch.unbound_content(ctx, route))
                self.assertEqual([v["seq"] for v in route if gateway.matches(ctx, v)], list(range(1, seq+2)))
                script = Counter(sites._script(ctx).keys())
                for stage in route[1:seq+2]:
                    batch.validate_stage(ctx["definition"]["steps"][stage["seq"]], stage, script, verified_contact=stage)
                if q == 67116:
                    first, = route[1]["sites"]
                    self.assertEqual((first["actor"], first["instance"], first["scenes"]), (1012308, 5851848, [2]))
                    self.assertNotIn("move", first)
                guard, = route[seq]["sites"]
                self.assertEqual((guard["actor"], guard["instance"], guard["territory"], guard["scenes"], guard["prompt"]),
                                 (actor, instance, origin, [ask], "direct"))
                self.assertEqual(guard["move"], dict(territory=zone, pop=pop, position=point, yaw=yaw))
                self.assertEqual(route[seq+1], dict(seq=seq+1, op="arrival", block="", sites=[
                    dict(kind="arrival", actor=5020000, instance=pop, territory=zone, position=point,
                         scenes=[movie], clips=[movie], fade=False)]))

    def test_reject_source_hint_retry_scene_and_mixed_gateways(self):
        ctx, base = source(67116)
        route = gateway.bind(ctx, base)
        for seq, key, altered in ((2, "scenes", [9]), (2, "prompt", "choice"), (3, "instance", 5852700),
                                  (3, "territory", 155), (3, "clips", [4]), (3, "fade", 0)):
            with self.subTest(key=key):
                stage = deepcopy(route[seq])
                stage["sites"][0][key] = altered
                self.assertFalse(gateway.matches(ctx, stage))
        route[2]["sites"][0]["move"]["pop"] = 5856605
        self.assertFalse(gateway.matches(ctx, route[2]))
        self.assertIsNone(gateway.bind(ctx, route))
        self.assertIsNone(gateway.bind(ctx, base[:-1]))
        self.assertIsNone(gateway.bind(dict(ctx, id=67119), base))
        self.assertIsNone(gateway.bind(dict(ctx, id=67138), base))

    def test_missing_marker_or_unreviewed_terrain(self):
        ctx, base = source(67119)
        rows = gateway.review_pops(ctx, 5856605)
        for key in ("pin", "terrain"):
            altered = deepcopy(rows)
            altered[5856605][key] = ()
            with self.subTest(key=key), patch.object(gateway, "review_pops", return_value=altered):
                self.assertIsNone(gateway.bind(ctx, base))
        with patch.object(gateway, "review_pops", side_effect=FileNotFoundError):
            self.assertIsNone(gateway.bind(ctx, base))

    def test_confirmation_and_both_movies_required(self):
        ctx, base = source(67116)
        entry = gateway._ENTRIES[67116]
        script = sites._script(ctx)
        script[5][-2]["condition"] = "ret#4 == true"
        with self.assertRaises(ValueError):
            gateway._talk(ctx, 2, entry.talks[-1], True)
        self.assertIsNone(gateway.bind(ctx, base))
        ctx, base = source(67116)
        sites._script(ctx)[8][-3]["cutsceneIds"] = [791]
        with self.assertRaises(ValueError):
            gateway._arrival(ctx, entry, 3)
        self.assertIsNone(gateway.bind(ctx, base))


if __name__ == "__main__":
    unittest.main()
