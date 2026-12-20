"""Offline EnterTerritory tests using the event bridge and an in-memory journal."""
import os
from pathlib import Path
import struct
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_msq_runtime import answered, click, ev, rt, stage_flow
import bridge_front as front


PLAYER = 0x10000001
# Level rows and map markers in data/story/msq/quests/{quest}.json.
CASES = {67145: (398, 5856636, [870.273, -3.559, 352.255], 52),
         68027: (614, 6919817, [788.416, 99.161, -291.892], 63)}


def fixture(q=67145):
    zone, instance, pos, level = CASES[q]
    site = dict(kind='arrival', actor=5020000, instance=instance, territory=zone,
                position=pos, scenes=[4], clips=[4], fade=False)
    arrival = dict(seq=1, op='arrival', sites=[site], block='')
    rt._validate_stage(q, arrival)
    row = dict(id=q, name='fixture', level=level, previous=[q-1], checks=[], clears=[],
               steps=[arrival, dict(seq=2, op='blocked', sites=[], block='fixture')],
               rewards=dict(items=[], optional=[], gil=0, expFactor=0))
    plans = ev.QuestPlans(dict(quests=[rt._plan(row)]), scenes_new=True)
    plans.msq_runtime = rt.MsqRuntime({q: row})
    flow = stage_flow(plans, ev.NpcTable(dict(territory=zone, npcs=[])), q, 1)
    flow.player_id = PLAYER
    flow.attune_position = (0, 0, 0)  # This event does not use the marker's radius.
    return flow, site


class ArrivalTests(unittest.TestCase):
    def setUp(self):
        env = mock.patch.dict(os.environ, dict.fromkeys(rt.GATES, '1'), clear=True)
        env.start()
        self.addCleanup(env.stop)

    def test_fresh_sync_through_scene_and_journal_reply(self):
        for q, (zone, instance, _, level) in CASES.items():
            with self.subTest(q=q):
                flow, site = fixture(q)
                plan = flow.plans.step(q, 1)
                self.assertEqual((plan['listener'], plan['arrivalTerritory'], plan['levelRow']),
                                 (5020000, zone, instance))
                self.assertFalse(plan['targetEobj'] or plan['targetEnpc'])
                b = self.bridge(flow)
                state = dict(jobId=19, level=level, completed=[q-1], classBlocked=[],
                             active=[dict(quest=q, slot=1, seq=1, vars=[0]*6)])
                b.r_quest_state(state)
                b._events_apply.assert_called_once()
                start, = b._events_apply.call_args.args
                self.assertEqual([p[0] for p in start.packets], ['EventStart', 'EventPlay'])
                self.assertEqual(start.packets[0][1:], ev.ep.event_start(PLAYER, q, 15, 0, zone))
                self.assertEqual(struct.unpack_from('<QIH', start.packets[1][2]), (PLAYER, q, 4))
                self.assertFalse(start.rules)
                self.assertTrue(flow.using_cutscene_hold())
                self.assertFalse(click(flow, q, site).packets)
                b._events_client(710, struct.pack('<IHBBII', q, 4, 0, 2, 0, 0))
                returned, = b._events_apply.call_args.args
                self.assertFalse(returned.packets)
                req, = returned.rules
                self.assertEqual(req, dict(type='quest-op', op='arrival', questId=q, ctx=1,
                                           seq=1, npc=0, instance=instance, arrival=5020000,
                                           scene=4, scenes=[4], cutsceneDone=[4], result=1))
                b.link.send.assert_called_once_with(**req)
                self.assertFalse(flow.on_scene_return(q, 4, 0, [0, 0]).rules)
                msg = answered(flow, req)
                for bad in (dict(msg, op='talk'), dict(msg, ctx=2),
                            dict(msg, entry=dict(msg['entry'], seq=255))):
                    self.assertTrue(flow.on_rules(bad).ignored_reply)
                    self.assertEqual(flow.mirror.active[q]['seq'], 1)
                b._events_rules(msg)
                result, = b._events_apply.call_args.args
                self.assertEqual(result.finished, [q])
                self.assertIn(('EventFinish', *ev.ep.event_finish(q, 15, 1, zone)), result.packets)
                self.assertEqual(flow.mirror.active[q]['seq'], 2)
                self.assertTrue(flow.on_rules(msg).ignored_reply)
                self.assertFalse(flow.open)
                b._events_apply.reset_mock()
                b.r_quest_state(state)
                b._events_apply.assert_not_called()  # A later sync cannot re-enter.

    @staticmethod
    def bridge(flow):
        b = object.__new__(front.BridgeConn)
        b.evflow, b.evmirror = None, flow.mirror
        b.in_world, b.zoning = True, False
        b.c, b.link, b.L, b.lock = mock.Mock(), mock.Mock(), mock.Mock(), mock.MagicMock()
        b._scene_hold, b._conditions_release = mock.Mock(), mock.Mock()
        b._events_on = lambda: True
        b._events_build = lambda: flow
        b._patch_503 = lambda payload: payload
        b._events_spawn = mock.Mock()
        b._world_gates = mock.Mock()
        b._events_apply = mock.Mock(wraps=b._events_apply)
        return b

    def test_refusal_or_timeout_closes_once_without_credit(self):
        for timeout in (False, True):
            with self.subTest(timeout=timeout):
                flow, _ = fixture()
                flow.plans.msq_runtime.arrival(flow)
                req, = flow.on_scene_return(67145, 4, 0, [0, 0]).rules
                msg = answered(flow, req)
                if timeout:
                    result = flow.expire(now=flow.open[67145].rules_since + 1000)
                else:
                    result = flow.on_rules(dict(msg, accepted=False, entry=None))
                self.assertEqual(result.packets, [('EventFinish', *ev.ep.event_finish(67145, 15, 0, 398))])
                self.assertFalse(flow.open)
                self.assertTrue(flow.on_rules(msg).ignored_reply)
                self.assertEqual(flow.mirror.active[67145]['seq'], 1)

    def test_failed_sync_and_existing_event_do_not_dispatch(self):
        for fault in ('error', 'busy', 'unmounted'):
            with self.subTest(fault=fault):
                flow, _ = fixture()
                b = self.bridge(flow)
                if fault == 'busy':
                    flow.open[42] = object()
                elif fault == 'unmounted':
                    del flow.plans.msq_runtime
                b.r_quest_state(dict(error=fault == 'error', jobId=19, level=52, completed=[67144],
                                     active=[dict(quest=67145, slot=1, seq=1, vars=[0]*6)]))
                b._events_apply.assert_not_called()

    def test_click_never_substitutes_for_arrival(self):
        flow, site = fixture()
        flow.attune_position = site['position']
        for target in (PLAYER, site['actor'], site['instance'], (1 << 32) | site['instance']):
            result = flow.on_talk(target, 67145)
            self.assertEqual([p[0] for p in result.packets], ['EventStart', 'EventFinish'])
            self.assertFalse(result.rules or flow.open)
            self.assertFalse(flow.on_scene_return(67145, 4, 0, [0, 0]).rules)

    def test_only_one_qualified_active_stage(self):
        for fault in ('zone', 'stage', 'disabled', 'busy', 'player', 'vars', 'prerequisite', 'ambiguous'):
            with self.subTest(fault=fault), mock.patch.dict(os.environ, {}):
                flow, _ = fixture()
                batch = flow.plans.msq_runtime
                active = flow.mirror.active[67145]
                if fault == 'zone':
                    flow.table.territory = 614
                elif fault == 'stage':
                    active['seq'] = 2
                elif fault == 'disabled':
                    os.environ['OF_MSQ_BATCH'] = '0'
                elif fault == 'busy':
                    flow.open[1] = object()
                elif fault == 'player':
                    flow.player_id = 0
                elif fault == 'vars':
                    active['vars'][0] = 1
                elif fault == 'prerequisite':
                    flow.mirror.completed.clear()
                else:
                    batch.routes[68027] = dict(batch.routes[67145], id=68027)
                    batch.stages[68027, 1] = batch.stages[67145, 1]
                    flow.mirror.active[68027] = dict(active, slot=2)
                self.assertIsNone(batch.arrival(flow))

    def test_scene_return_requires_live_player_stage_and_exact_ack(self):
        for fault in ('zone', 'slot', 'player', 'scene', 'status', 'branch', 'tail'):
            with self.subTest(fault=fault):
                flow, _ = fixture()
                flow.plans.msq_runtime.arrival(flow)
                if fault == 'zone':
                    flow.table.territory = 614
                elif fault == 'slot':
                    flow.mirror.active[67145]['slot'] += 1
                elif fault == 'player':
                    flow.player_id += 1
                args = {'tail': [0], 'branch': [1, 0, 0]}.get(fault, [0, 0])
                result = flow.on_scene_return(67145, 5 if fault == 'scene' else 4, int(fault == 'status'), args)
                self.assertFalse(result.rules or flow.open)
                self.assertEqual(result.packets, [('EventFinish', *ev.ep.event_finish(67145, 15, 0, 398))])

    def test_invalid_listener_or_scene_shape(self):
        _, site = fixture()
        for bad in (dict(kind='eobj'), dict(actor=5000000), dict(eventAction=11), dict(fade=True),
                    dict(clips=[]), dict(scenes=[4, 5], clips=[4, 5])):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                rt._validate_stage(67145, dict(op='arrival', seq=1, block='', sites=[dict(site, **bad)]))


if __name__ == '__main__':
    unittest.main()
