"""Offline regression tests for the TC 67130 contact and crystal search."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_seek_contacts as seek
import msq_sites as sites
from msq_steps import make_steps


class SeekContacts(unittest.TestCase):
    def setUp(self):
        self.ctx = batch.context(batch.ROOT, 67130)
        self.base = [sites.make_offer(self.ctx), *make_steps(self.ctx), sites.make_report(self.ctx)]

    def test_complete_route(self):
        original = deepcopy(self.base)
        route = seek.bind(self.ctx, self.base)
        self.assertEqual(self.base, original)
        self.assertIsNotNone(route)
        self.assertFalse(any(v["block"] for v in route) or batch.unbound_content(self.ctx, route))
        self.assertEqual([v["seq"] for v, old in zip(route, self.base, strict=True) if v != old], [2, 4, 255])
        self.assertEqual([v["seq"] for v in route if seek.matches(self.ctx, v)], [2, 4, 255])
        self.assertEqual([v["op"] for v in route], ["accept", "talk", "talk", "talk", "wait", "complete"])
        menu, crystal, trade = (route[i]["sites"][0] for i in (2, 4, -1))
        for site in (menu, crystal, trade):
            self.assertEqual(site["territory"], 401)
            self.assertFalse(site["fade"] or site["clips"] or "move" in site)
        self.assertEqual((menu["actor"], menu["instance"], menu["scenes"], menu["prompt"]),
                         (1012354, 5857463, [6], "normal"))
        self.assertEqual((crystal["actor"], crystal["instance"], crystal["scenes"], crystal["eventAction"]),
                         (2005412, 5857545, [12, 13], 55))
        self.assertEqual((trade["actor"], trade["instance"], trade["scenes"], trade["rewardScene"]),
                         (1012364, 5857542, [28, 29], 29))
        self.assertEqual((trade["eventItem"], trade["heldFrom"]), (2001574, 255))

    def test_reject_other_crystals_and_wrong_timer(self):
        route = seek.bind(self.ctx, self.base)
        for actor, instance, scene in ((2005413, 5857553, 17), (2005414, 5857719, 19),
                                       (2005415, 5857721, 21), (2005416, 5857722, 23),
                                       (2005417, 5857723, 25), (2005492, 5857953, 27)):
            with self.subTest(actor=actor):
                stage = deepcopy(route[4])
                stage["sites"][0].update(actor=actor, instance=instance, scenes=[scene-1, scene], eventAction=54)
                self.assertFalse(seek.matches(self.ctx, stage))
        for change in (dict(eventAction=54), dict(scenes=[13]), dict(instance=5857553), dict(fade=0)):
            stage = deepcopy(route[4])
            stage["sites"][0].update(change)
            self.assertFalse(seek.matches(self.ctx, stage))

    def test_cancel_path_and_trade_required(self):
        route = seek.bind(self.ctx, self.base)
        for i, change in ((2, dict(prompt="flag")), (-1, dict(heldFrom=4)), (-1, dict(scenes=[29]))):
            stage = deepcopy(route[i])
            stage["sites"][0].update(change)
            self.assertFalse(seek.matches(self.ctx, stage))
        for n, method in ((6, "CancelEventScene"), (28, "NpcTrade"), (29, "CancelNpcTrade")):
            ctx = dict(self.ctx, raw=deepcopy(self.ctx["raw"]))
            op = next(v for v in sites._script(ctx)[n] if v["method"] == method)
            op["condition"] = "ret#5 == 2"
            self.assertIsNone(seek.bind(ctx, self.base))

    def test_reject_stale_source_or_partial_rebind(self):
        route = seek.bind(self.ctx, self.base)
        self.assertIsNone(seek.bind(dict(self.ctx, id=67131), self.base))
        self.assertIsNone(seek.bind(self.ctx, route))
        partial = self.base.copy()
        partial[2] = route[2]
        self.assertIsNone(seek.bind(self.ctx, partial))
        ctx = dict(self.ctx, story=deepcopy(self.ctx["story"]))
        ctx["story"]["questParams"][7]["value"] = 54
        self.assertIsNone(seek.bind(ctx, self.base))
        self.assertFalse(seek.matches(ctx, route[4]))


if __name__ == "__main__":
    unittest.main()
