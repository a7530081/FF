"""Only 68840 and its local source records. No client or host."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_amaro_loan as amaro
import msq_batch as batch
import msq_sites as sites
from msq_steps import make_steps


class AmaroLoan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ctx = cls.ctx = batch.context(batch.ROOT, 68840)
        cls.base = [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)]

    def test_compiler_requires_the_independent_loan_check(self):
        providers = batch.providers()
        row = batch.compile_row(self.ctx, providers)
        self.assertEqual(row["steps"], amaro.bind(self.ctx, self.base))
        self.assertFalse(row["rewards"]["block"])
        with patch.object(amaro, "loan", return_value=None):
            with self.assertRaisesRegex(ValueError, "unverified riding zone"):
                batch.compile_row(self.ctx, providers)

    def test_only_the_two_event_cylinders_replace_closed_stages(self):
        before = deepcopy(self.base)
        route = amaro.bind(self.ctx, self.base)
        self.assertEqual(self.base, before)
        self.assertEqual([s["seq"] for s, b in zip(route, before, strict=True) if s != b], [2, 3])
        self.assertEqual([s["seq"] for s in route if amaro.matches(self.ctx, s)], [2, 3])
        self.assertFalse(batch.unbound_content(self.ctx, route))
        self.assertEqual([s["op"] for s in route], ["accept", "talk", "arrival", "arrival", "talk", "complete"])
        self.assertEqual([s["sites"][0]["scenes"] for s in route], [[0, 1], [2], [4], [11], [22], [28]])
        self.assertNotIn("move", route[0]["sites"][0])
        for seq, key, pos, radius, height, scene in (
            (2, 7943934, [-163.4014, 7.447375, -84.8719], 7.284936, 2.206862, 4),
            (3, 7943955, [-621.7007, 58.40327, -151.4481], 6.215533, 2.449314, 11),
        ):
            self.assertEqual(before[seq], batch.blocked(seq, "qualification-mount"))
            self.assertEqual(route[seq]["sites"], [dict(kind="arrival", actor=5000000, instance=key,
                             territory=813, position=pos, radius=radius, halfHeight=height,
                             scenes=[scene], clips=[], fade=False)])

    def test_reloans_stay_optional_and_change_lender_at_the_tower(self):
        route = amaro.bind(self.ctx, self.base)
        contract = amaro.loan(self.ctx, route)
        self.assertEqual(contract, amaro.loan(self.ctx, self.base))
        self.assertEqual(contract["mount"], 198)
        self.assertEqual(contract["dismount"], 11)
        self.assertEqual(contract["borrow"], route[1]["sites"][0])
        self.assertEqual(contract["reloan"], {
            2: dict(kind="npc", actor=1028945, instance=7921382, territory=813,
                    position=[588.581, 9.167, 342.758], scenes=[5], clips=[], fade=False),
            3: dict(kind="npc", actor=1028946, instance=7921384, territory=813,
                    position=[-165.09, 5.762, -80.53], scenes=[12], clips=[], fade=False),
        })
        self.assertFalse(any("mount" in s or "reloan" in s for s in route))

    def test_partial_or_substituted_route_fails_closed(self):
        route = amaro.bind(self.ctx, self.base)
        self.assertIsNone(amaro.bind(self.ctx, route))
        self.assertIsNone(amaro.loan(self.ctx, route[:-1]))
        self.assertIsNone(amaro.loan(self.ctx, [*route[:3], *self.base[3:]]))
        for seq, change in ((2, dict(radius=103)), (3, dict(halfHeight=2)),
                            (2, dict(instance=7943940)), (3, dict(scenes=[12])),
                            (2, dict(fade=0)), (3, dict(actor=2010712)), (3, dict(scenes=(11,)))):
            with self.subTest(seq=seq, change=change):
                invalid = deepcopy(route)
                invalid[seq]["sites"][0].update(change)
                self.assertFalse(amaro.matches(self.ctx, invalid[seq]))
                self.assertIsNone(amaro.loan(self.ctx, invalid))

    def test_changed_mount_guards_binding_or_dismount_fail_closed(self):
        for key, change in (
            (("defines", "MOUNT0"), dict(value=199)),
            (("hooks", "IsQualified", "steps", 0), dict(args=[True])),
            (("hooks", "IsAnnounce", "steps", 13), dict(args=[False])),
            (("scenes", 4, "steps", 0), dict(args=[{"define": "BIND_ACTOR1"}])),
            (("scenes", 11, "steps", 8), dict(condition="true")),
        ):
            with self.subTest(key=key):
                raw = deepcopy(self.ctx["raw"])
                row = raw
                for field in key:
                    row = row[field]
                row.update(change)
                ctx = dict(self.ctx, raw=raw)
                self.assertIsNone(amaro.bind(ctx, self.base))
                self.assertIsNone(amaro.loan(ctx, self.base))
                # The semantic guards must also reject a bad source independently of its digest.
                with patch.object(amaro, "_digest", return_value=amaro._SOURCE):
                    self.assertIsNone(amaro.bind(ctx, self.base))

    def test_incorrect_or_missing_terrain_and_foreign_context_stay_closed(self):
        markers = [row for row in amaro._markers(self.ctx) if row["InstanceId"] in (7943934, 7943955)]
        for invalid in (markers[:1], markers + markers[:1], [dict(markers[0], layer="other"), markers[1]]):
            with patch.object(amaro, "_markers", return_value=invalid):
                self.assertIsNone(amaro.bind(self.ctx, self.base))
        for ctx in (dict(self.ctx, id=68839), dict(self.ctx, id=68840.0),
                    dict(self.ctx, root=batch.ROOT.parent), dict(self.ctx, lane="shb-2")):
            self.assertIsNone(amaro.bind(ctx, self.base))
            self.assertIsNone(amaro.loan(ctx, self.base))


if __name__ == "__main__":
    unittest.main()
