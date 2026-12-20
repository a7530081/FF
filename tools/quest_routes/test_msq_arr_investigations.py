"""Local TC fixtures for four complete ARR investigation routes."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_arr_investigations as arr
import msq_batch as batch
import msq_sites as sites
from msq_steps import make_steps


def source(qid):
    ctx = batch.context(batch.ROOT, qid)
    return ctx, [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)]


class Investigations(unittest.TestCase):
    def test_whole_routes_preserve_all_other_steps(self):
        for qid, changed in ((65956, [1, 3]), (65960, [1, 2]), (65901, [1, 2]), (65962, [2, 3, 4, 255])):
            with self.subTest(qid=qid):
                ctx, base = source(qid)
                before = deepcopy(base)
                route = arr.bind(ctx, base)
                self.assertEqual(base, before)
                self.assertFalse(any(s["block"] for s in route) or batch.unbound_content(ctx, route))
                self.assertEqual([b["seq"] for a, b in zip(base, route, strict=True) if a != b], changed)
                self.assertEqual([s["seq"] for s in route if arr.matches(ctx, s)], changed)
                self.assertFalse(any(arr.matches(ctx, s) for s in base if s["block"]))

    def test_tataru_and_scientist_use_actual_placements(self):
        for qid, talk, wait, npc, obj in (
                (65956, 3, 1, (1010979, 5607484, 156, [6]), (2005060, 5607483, 41, [3], False)),
                (65960, 1, 2, (1010988, 5607545, 153, [2]), (2005068, 5607547, 56, [3, 4], True))):
            route = arr.bind(*source(qid))
            self.assertEqual((route[talk]["op"], route[wait]["op"]), ("talk", "wait"))
            who, = route[talk]["sites"]
            cast, = route[wait]["sites"]
            self.assertEqual((who["actor"], who["instance"], who["territory"], who["scenes"]), npc)
            self.assertEqual((cast["actor"], cast["instance"], cast["eventAction"], cast["scenes"], cast["fade"]), obj)

    def test_crate_and_bottle_trade_on_distinct_steps(self):
        crate = arr.bind(*source(65901))
        pick, = crate[1]["sites"]
        self.assertEqual((pick["actor"], pick["instance"], pick["eventAction"], pick["scenes"]),
                         (2005113, 5581649, 2, [5]))
        trade, = crate[2]["sites"]
        self.assertEqual((crate[2]["op"], trade["actor"], trade["eventItem"], trade["scenes"], trade["fade"]),
                         ("deliver", 1010850, 2001498, [9, 10], True))
        bottle = arr.bind(*source(65962))
        first, second, take, report = [s["sites"][0] for s in bottle[2:]]
        self.assertEqual(first["position"], second["position"])
        self.assertEqual([(s["instance"], s["eventAction"], s["scenes"]) for s in (first, second, take)],
                         [(5608173, 12, [8]), (5608174, 13, [12]), (5572886, 20, [16])])
        self.assertEqual(take["clips"], [16])
        self.assertNotIn("eventItem", take)
        self.assertEqual((bottle[-1]["op"], report["actor"], report["eventItem"], report["heldFrom"],
                          report["scenes"], report["rewardScene"]), ("complete", 1001353, 2001545, 255, [19, 20], 20))

    def test_wrong_owner_animation_order_or_receipt(self):
        for qid, index, changes in (
                (65956, 3, dict(instance=5607486, actor=1011612)),
                (65960, 2, dict(scenes=[4], fade=False, eventAction=41)),
                (65901, 2, dict(eventItem=2001545, scenes=[10], fade=False)),
                (65962, 3, dict(instance=5608173, eventAction=12)),
                (65962, 4, dict(clips=[], eventAction=1)),
                (65962, -1, dict(heldFrom=4, rewardScene=19, scenes=[20]))):
            ctx, base = source(qid)
            valid = arr.bind(ctx, base)[index]
            for key, value in changes.items():
                with self.subTest(qid=qid, key=key):
                    altered = deepcopy(valid)
                    altered["sites"][0][key] = value
                    self.assertFalse(arr.matches(ctx, altered))

    def test_all_steps_fail_closed_on_source_or_lookup_drift(self):
        ctx, base = source(65962)
        self.assertIsNone(arr.bind(ctx, base[:-1]))
        wrong = deepcopy(base)
        wrong[1]["sites"][0]["scenes"] = [8]
        self.assertIsNone(arr.bind(ctx, wrong))
        self.assertIsNone(arr.bind(dict(ctx, id=65963), base))
        read = batch.read

        def changed(root, path, *args, **kwargs):
            data = read(root, path, *args, **kwargs)
            if str(path).endswith("05-event-actions.json"):
                data = deepcopy(data)
                next(a for a in data["declared_parameter_ids"] if a["id"] == 13)["row"]["CastTime"] = 5
            return data

        with patch.object(batch, "read", side_effect=changed):
            self.assertIsNone(arr.bind(ctx, base))
        ctx["dispatch"]["interactions"][-1]["playPlan"][1]["when"]["value"] = 0
        self.assertIsNone(arr.bind(ctx, base))
        ctx, base = source(65901)
        ctx["raw"]["defines"]["ITEM0"]["value"] = 2001545
        self.assertIsNone(arr.bind(ctx, base))


if __name__ == "__main__":
    unittest.main()
