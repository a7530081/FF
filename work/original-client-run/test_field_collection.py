"""Server reply and active-slot guards for ambient mission items."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import msq_runtime as rt


class CollectionMirrorTest(unittest.TestCase):
    def test_report(self):
        plans = SimpleNamespace(scenes_new=True, quests={})
        with patch.dict('os.environ', dict.fromkeys(rt.GATES, '1')):
            rt.apply(plans)
            stages = plans.msq_runtime.stages
            contacts = stages[67150, 1]
            self.assertEqual([s['instance'] for s in contacts['sites']], [5802613, 5802616, 5802668])
            for q, seq, item in [(67150, 4, 2001579), (68847, 2, 2002573), (70461, 4, 2003508)]:
                delivery = stages[q, seq]
                self.assertEqual(rt._interaction(delivery)['tradeItems'], [dict(eventItemId=item)])
                self.assertEqual(rt._progress(delivery, dict(vars=[0, 16, 0, 0, 0, 0], batchHeld=1)), ())
                self.assertIsNone(rt._progress(delivery, dict(vars=[0]*6)))
            paired = rt._interaction(stages[68844, 255])
            self.assertEqual(paired['tradeItems'], [dict(eventItemId=2002535, count=2)])
            self.assertEqual([v['scene'] for v in paired['playPlan']], [11, 12])
            stage = stages[69957, 255]
            plan = rt._interaction(stage)
            self.assertEqual(plan['tradeItems'], [dict(eventItemId=2003233, count=2)])
            self.assertEqual([v['scene'] for v in plan['playPlan']], [13, 14, 15])
            self.assertEqual(plan['playPlan'][1]['when']['value'], 1)
            self.assertIsNone(rt._progress(stage, dict(vars=[0, 16, 0, 0, 0, 0])))
            self.assertEqual(rt._progress(stage, dict(vars=[0, 32, 0, 0, 0, 0])), ())

    def test_ambient(self):
        batch = object.__new__(rt.MsqRuntime)
        batch.routes = {68847: {}, 67150: {}, 69957: {}}
        with patch.object(rt, 'enabled', return_value=True):
            for q, seq, zone, tool, nxt in ((68847, 1, 816, 2002572, 2),
                                            (67150, 3, 398, 0, 4),
                                            (69957, 2, 961, 2003232, 255)):
                active = dict(seq=seq, slot=2, vars=[0, 0, 16, 0, 0, 0])
                flow = SimpleNamespace(table=SimpleNamespace(territory=zone),
                                       mirror=SimpleNamespace(active={q: active}))
                if tool:
                    self.assertEqual(batch.subdue(flow, tool, 'field.1'),
                                     dict(type='quest-subdue', target='field.1', subdueItem=tool))
                    self.assertIsNone(batch.subdue(flow, tool+1, 'field.1'))
                qty = 2 if q == 69957 else 1
                final = dict(quest=q, slot=2, seq=nxt, vars=[0, qty << 4, 0, 0, 0, 0],
                             counters={'UI8BH': qty})
                def accept(entry, item=tool):
                    return batch.matches_reply(flow, dict(type='quest-update', collection=item, entry=entry))
                if q == 69957:
                    first = dict(quest=q, slot=2, seq=2, vars=[16, 0, 17, 0, 0, 0],
                                 counters={'UI8AH': 1, 'UI8CH': 1, 'UI8CL': 1})
                    self.assertFalse(accept(final))
                    self.assertTrue(accept(first))
                    active.update(first)
                    self.assertFalse(accept(first))
                self.assertTrue(accept(final))
                self.assertFalse(accept(final, tool+1))
                self.assertFalse(accept(dict(final, slot=1)))
                self.assertFalse(accept(dict(final, counters={})))
                flow.table.territory += 1
                self.assertFalse(accept(final))


if __name__ == '__main__':
    unittest.main()
