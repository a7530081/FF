"""Offline passage tests with local placements, synthetic movement and host replies."""
from copy import deepcopy
from functools import lru_cache
import math
import os
from pathlib import Path
import struct
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_msq_runtime import SWITCHES, answered, click, ev, placement, rt, stage_flow, station_flow


# Quest, source territory and guide, destination and arrival marker, guide scene.
GUIDES = {
    70401: (1185, 1046686, 10312697, 1188, 10312801, [-300.95, -15.404, -729.903], 9),
    68008: (628, 1020463, 6843417, 639, 6997879, [-.09, 0., -1.236], 14),
    68860: (813, 1028303, 7944369, 817, 7928649, [-718.434, 9.073, 682.621], 9),
}
Q = 70401
table_for = lru_cache(maxsize=6)(placement)


def movement(zone):
    # Deliberately distinct from the arrival marker. Never sent on the wire.
    return dict(territory=zone, pop=1234567, position=[35.25, 3, -7.5], yaw=-1.25)


def passage(q=Q):
    source, actor, inst, dest, marker, position, scene = GUIDES[q]
    guide = dict(kind='npc', actor=actor, instance=inst, territory=source, scenes=[scene],
                 clips=[], position=list(table_for(source).by_instance[inst]['position']),
                 fade=q == Q, move=movement(dest))
    arrival = dict(kind='arrival', actor=rt.ARRIVAL_LISTENER, instance=marker, territory=dest,
                   position=list(position), scenes=[scene-1], clips=[scene-1], fade=False)
    return dict(seq=2, op='arrival', sites=[arrival], departure=guide, block='')


def fixture(q=Q, stage=None):
    stage = passage(q) if stage is None else stage
    rt._validate_stage(q, stage)
    seq = stage['seq']
    site = stage.get('departure', stage['sites'][0])
    steps = [stage]
    if seq != 255:
        steps.append(dict(seq=255 if q == 68008 or seq == 3 else seq+1, op='blocked', sites=[], block='test'))
    row = dict(id=q, name='fixture', level=90, previous=[q-1], checks=[], clears=[], steps=steps,
               rewards=dict(items=[], optional=[], gil=0, expFactor=0, block=''))
    plans = ev.QuestPlans(dict(quests=[rt._plan(row)]), scenes_new=True)
    plans.msq_runtime = rt.MsqRuntime({q: row})
    flow = stage_flow(plans, table_for(site['territory']), q, seq)
    flow.attune_position = tuple(site['position'])
    flow.mirror.active[q].update(flags=2, acceptJob=19)
    return flow, site


def echo(flow, req):
    q = req['questId']
    return dict(type='quest-result', questId=q, ctx=req['ctx'], op='depart', accepted=True,
                entry=dict(deepcopy(flow.mirror.active[q]), quest=q, counters={}),
                slot=1, cleared=False, completeFlag=False, updated=[], reward=None)


class Passage(unittest.TestCase):
    def setUp(self):
        env = mock.patch.dict(os.environ, SWITCHES, clear=True)
        env.start()
        self.addCleanup(env.stop)

    def confirm(self, q=Q):
        flow, guide = fixture(q)
        scene, = guide['scenes']
        plan = flow.plans.step(q, 2)
        self.assertEqual(plan['targetEnpc'], [dict(territoryId=guide['territory'], levelRow=guide['instance'],
                                                 position=guide['position'], enpcBaseId=guide['actor'])])
        self.assertIn(flow.table.by_instance[guide['instance']], flow.table.visible(flow.mirror, flow.plans))
        self.assertEqual((plan['type'], plan['arrivalTerritory'], plan['scenes']),
                         ('arrival', guide['move']['territory'], [scene-1]))
        flow.player_id = 0x10000001
        self.assertIsNone(flow.plans.msq_runtime.arrival(flow))
        start = click(flow, q, guide)
        self.assertEqual([p[0] for p in start.packets], ['EventStart', 'EventPlay'], start.notes)
        self.assertEqual(struct.unpack_from('<QIH', start.packets[1][2]),
                         ((1 << 32) | guide['instance'], q, scene))
        self.assertFalse(start.rules or click(flow, q, guide).packets)
        send = flow.on_scene_return(q, scene, 0, [1, 0, 0])
        self.assertFalse(send.packets)
        req, = send.rules
        self.assertEqual(req, dict(type='quest-op', ctx=1, questId=q, seq=2, op='depart',
                                   npc=guide['actor'], instance=guide['instance'], scene=scene, scenes=[scene], result=1))
        self.assertFalse(flow.on_scene_return(q, scene, 0, [1, 0, 0]).rules)
        return flow, guide, echo(flow, req)

    def test_departure_echo_and_optional_independent_arrival(self):
        for q in GUIDES:
            with self.subTest(q=q):
                flow, guide, msg = self.confirm(q)
                old = deepcopy(flow.mirror.active)
                result = flow.on_rules(msg)
                self.assertEqual(result.finished, [q], result.notes)
                self.assertEqual([p[0] for p in result.packets], ['UpdateQuest', 'QuestTracker', 'EventFinish'])
                self.assertEqual(flow.mirror.active, old)
                self.assertEqual(flow.table.territory, guide['territory'])
                self.assertEqual(flow.attune_position, tuple(guide['position']))
                self.assertTrue(flow.on_rules(msg).ignored_reply)
                self.assertEqual(click(flow, q, guide).finished, [q])
                self.assertFalse(flow.on_scene_return(q, guide['scenes'][0], 0, [1, 0, 0]).rules)
                # Fresh zone sync is the only trigger. Normal travel can also reach it.
                for prior in (flow, fixture(q)[0]):
                    batch = prior.plans.msq_runtime
                    target, = batch.stages[q, 2]['sites']
                    zone = ev.NpcTable(dict(territory=target['territory'], npcs=[]))
                    fresh = ev.EventFlow(zone, prior.plans, prior.mirror, scene_docs=object())
                    fresh.player_id = 0x10000001
                    self.assertEqual(click(fresh, q, target).finished, [q])
                    start = batch.arrival(fresh)
                    scene, = target['scenes']
                    self.assertEqual(struct.unpack_from('<QIH', start.packets[1][2]), (fresh.player_id, q, scene))
                    req, = fresh.on_scene_return(q, scene, 0, [0, 0]).rules
                    self.assertEqual(req, dict(type='quest-op', op='arrival', ctx=1, questId=q, seq=2, npc=0,
                                               arrival=rt.ARRIVAL_LISTENER, instance=target['instance'],
                                               scene=scene, scenes=[scene], cutsceneDone=[scene], result=1))
                    self.assertEqual(fresh.mirror.active[q]['seq'], 2)
                    self.assertEqual(fresh.on_rules(answered(fresh, req)).finished, [q])
                    self.assertEqual(fresh.mirror.active[q]['seq'], fresh.plans.next_seq(q, 2))
                    self.assertIsNone(batch.arrival(fresh))

    def test_only_explicit_consent_on_the_playing_guide_scene(self):
        for status, scene, args in ((1, 9, [1, 0, 0]), (0, 8, [1, 0, 0]), (0, 9, [1]),
                                    (0, 9, [1, 0]), (0, 9, [0, 0, 0]), (0, 9, [True, 0, 0]),
                                    (0, 9, [2, 0, 0]), (0, 9, [1, 0, 0, 0])):
            with self.subTest(status=status, scene=scene, args=args):
                flow, guide = fixture()
                click(flow, Q, guide)
                result = flow.on_scene_return(Q, scene, status, args)
                self.assertEqual(result.packets, [('EventFinish', *ev.ep.event_finish(Q, ev.EV_TALK, 0, 0))])
                self.assertFalse(result.rules or flow.open)
                self.assertFalse(flow.on_scene_return(Q, 9, 0, [1, 0, 0]).rules)
                self.assertEqual(flow.mirror.active[Q]['seq'], 2)

    def test_live_identity_and_range(self):
        for fault in ('target', 'zone', 'before', 'after', 'stale', 'disabled', 'npc'):
            with self.subTest(fault=fault), mock.patch.dict(os.environ, {}):
                flow, guide = fixture()
                if fault == 'target':
                    self.assertEqual(flow.on_talk(guide['actor'], Q).finished, [Q])
                    continue
                if fault == 'before':
                    flow.attune_position = (0, 0, 0)
                start = click(flow, Q, guide)
                if fault == 'before':
                    self.assertEqual(start.finished, [Q])
                    continue
                if fault == 'after':
                    flow.attune_position = (0, 0, 0)
                elif fault == 'zone':
                    flow.table = ev.NpcTable(dict(territory=1188, npcs=[]))
                elif fault == 'stale':
                    flow.mirror.active[Q]['seq'] = 3
                elif fault == 'disabled':
                    os.environ['OF_MSQ_BATCH'] = '0'
                elif fault == 'npc':
                    flow.open[Q].ctx['npc'] = dict(flow.open[Q].ctx['npc'])
                result = flow.on_scene_return(Q, 9, 0, [1, 0, 0])
                self.assertFalse(result.rules or flow.open)
                self.assertEqual(result.finished, [Q])

    def test_reject_mismatched_or_advancing_echo(self):
        flow, _, msg = self.confirm()
        old = deepcopy(flow.mirror.active)
        faults = [dict(ctx=2), dict(op='arrival'), dict(op='talk'), dict(questId=68860),
                  dict(slot=5), dict(entry=None), dict(updated=[msg['entry']]), dict(completeFlag=True),
                  dict(cleared=True), dict(reward={'exp': 1}), dict(tradeDone=True)]
        faults += [dict(entry=dict(msg['entry'], **change)) for change in (
            dict(quest=68008), dict(seq=3), dict(seq=255), dict(slot=2), dict(flags=0), dict(acceptJob=1),
            dict(markerA=2), dict(reportEmoteConfirmed=True), dict(batchSeen=[1]), dict(vars=[0]*5+[1]),
            dict(counters=dict(UI8AL=1)), dict(counters=dict(UI8BH=1)))]
        for change in faults:
            with self.subTest(change=change):
                result = flow.on_rules(dict(msg, **change))
                self.assertTrue(result.ignored_reply)
                self.assertFalse(result.packets or result.finished)
                self.assertEqual(flow.mirror.active, old)
        self.assertEqual(flow.on_rules(msg).finished, [Q])

    def test_refusal_timeout_and_retry(self):
        for timeout in (False, True):
            with self.subTest(timeout=timeout):
                flow, guide, msg = self.confirm()
                if timeout:
                    result = flow.expire(now=flow.open[Q].rules_since + 1000)
                else:
                    result = flow.on_rules(dict(msg, accepted=False, entry=None))
                self.assertEqual(result.packets, [('EventFinish', *ev.ep.event_finish(Q, ev.EV_TALK, 0, 0))])
                self.assertEqual(flow.mirror.active[Q]['seq'], 2)
                self.assertEqual(click(flow, Q, guide).packets[-1][0], 'EventPlay')
                req, = flow.on_scene_return(Q, 9, 0, [1, 0, 0]).rules
                self.assertTrue(flow.on_rules(msg).ignored_reply)
                self.assertEqual(flow.on_rules(echo(flow, req)).finished, [Q])

    def test_ordinary_talk_interact_and_two_scene_wait(self):
        for op in ('talk', 'interact', 'wait'):
            with self.subTest(op=op):
                if op == 'talk':
                    q, seq, site = Q, 1, passage()['departure']
                else:
                    q, seq = 70436, 3
                    site = dict(kind='eobj', actor=2013649, instance=10310227, territory=1189,
                                position=[-521.983, 28.761, -422.655], scenes=[10, 11], clips=[11],
                                fade=True, move=movement(1189))
                    if op == 'wait':
                        site['eventAction'] = 12
                flow, _ = fixture(q, dict(seq=seq, op=op, sites=[site], block=''))
                start = click(flow, q, site)
                if op == 'wait':
                    begin, = start.rules
                    self.assertEqual(begin, dict(type='quest-op', op='wait-begin', ctx=1, questId=q,
                                                 seq=3, npc=0, eobj=2013649, instance=10310227, eventAction=12))
                    flow.on_rules(dict(type='quest-result', ctx=1, questId=q, op='wait-begin',
                                       accepted=True, waitNonce='b'*32))
                    session = flow.open[q]
                    with mock.patch.object(rt.time, 'monotonic', return_value=session.ctx['msq_due']):
                        start = station_flow.cast_finish(flow, session)
                self.assertEqual(start.packets[-1][0], 'EventPlay', start.notes)
                for scene in site['scenes']:
                    result = flow.on_scene_return(q, scene, 0, [0, 0])
                    if scene == 10:
                        self.assertFalse(result.rules)
                        self.assertEqual(result.packets[0][0], 'EventPlay')
                        self.assertEqual(struct.unpack_from('<H', result.packets[0][2], 12)[0], 11)
                req, = result.rules
                expected = dict(type='quest-op', op=op, ctx=1, questId=q, seq=seq, npc=0,
                                instance=site['instance'], scene=site['scenes'][-1], scenes=site['scenes'], result=1)
                expected[site['kind']] = site['actor']
                if site['clips']:
                    expected.update(cutsceneDone=[11])
                if op == 'wait':
                    expected.update(ctx=2, eventAction=12, waitNonce='b'*32)
                self.assertEqual(req, expected)
                self.assertEqual(flow.on_rules(answered(flow, req)).finished, [q])
                self.assertEqual(flow.mirror.active[q]['seq'], flow.plans.next_seq(q, seq))

    def test_report_with_same_zone_move_needs_reward_confirmation_and_host(self):
        for q, zone, actor, inst, n in ((70407, 1187, 1046548, 10265407, 15), (70469, 1186, 1048061, 10413048, 11)):
            site = dict(kind='npc', actor=actor, instance=inst, territory=zone,
                        position=table_for(zone).by_instance[inst]['position'], scenes=[n],
                        clips=[n] if q == 70469 else [], fade=q == 70407, move=movement(zone))
            with self.subTest(q=q):
                flow, _ = fixture(q, dict(seq=255, op='complete', sites=[site], block=''))
                click(flow, q, site)
                self.assertFalse(flow.on_scene_return(q, n, 0, [0, 0, 0, 0]).rules)
                self.assertNotIn(q, flow.mirror.completed)
                click(flow, q, site)
                req, = flow.on_scene_return(q, n, 0, [1, 0, 0, 0]).rules
                expected = dict(type='quest-op', ctx=1, op='complete', questId=q, seq=255, npc=actor,
                                instance=inst, scene=n, scenes=[n], result=1, choice=-1)
                if site['clips']:
                    expected.update(cutsceneDone=[n])
                self.assertEqual(req, expected)
                self.assertNotIn(q, flow.mirror.completed)
                self.assertEqual(flow.on_rules(answered(flow, req)).finished, [q])
                self.assertIn(q, flow.mirror.completed)
                self.assertEqual(flow.attune_position, tuple(site['position']))

    def test_bad_departures_and_move_values(self):
        stage = passage()
        guide, arrival = stage['departure'], stage['sites'][0]
        move = guide['move']
        no_move = {k: v for k, v in guide.items() if k != 'move'}
        invalid = [None, [], no_move, dict(guide, kind='eobj'), dict(guide, actor=rt.ARRIVAL_LISTENER),
                   dict(guide, fade=1), dict(guide, scenes=[8]), dict(guide, scenes=[9, 10]),
                   dict(guide, scenes=[11]), dict(guide, clips=[9]), dict(guide, territory=arrival['territory']),
                   dict(guide, move=None), dict(guide, move={})]
        for change in (dict(territory=1), dict(pop=True), dict(pop=0), dict(pop=2**31), dict(yaw=False),
                       dict(yaw=math.nan), dict(yaw=math.inf), dict(yaw=-6.3), dict(extra=1),
                       dict(position=None), dict(position=[1, 2]), dict(position=[1, 2, 3, 4]),
                       dict(position=[1, None, 0]), dict(position=[math.nan, 0, 0]),
                       dict(position=[0, 0, -100000]), dict(position=[1, 2, True])):
            invalid.append(dict(guide, move=dict(move, **change)))
        for bad in invalid:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                rt._validate_stage(Q, dict(stage, departure=bad))
        for yaw in (math.tau, -math.tau):
            rt._validate_stage(Q, dict(stage, departure=dict(guide, move=dict(move, yaw=yaw))))

    def test_unsupported_combinations(self):
        stage = passage()
        guide, arrival = stage['departure'], stage['sites'][0]
        second = dict(guide, actor=1046691, instance=10312793)
        del second['move']
        for bad in (dict(stage, op='talk', sites=[guide]), dict(stage, op='blocked', sites=[], block='test'),
                    dict(stage, counter='UI8AL'), dict(stage, sites=[dict(arrival, move=guide['move'])]),
                    dict(seq=2, op='depart', sites=[guide], block=''),
                    dict(seq=2, op='talk', sites=[guide, second], counter='UI8AL', block=''),
                    dict(seq=0, op='accept', sites=[dict(guide, scenes=[0, 1])], block=''),
                    dict(seq=255, op='complete', sites=[guide], block=''),
                    dict(seq=255, op='complete', block='',
                         sites=[dict(guide, kind='eobj', move=movement(guide['territory']))]),
                    dict(seq=2, op='deliver', block='',
                         sites=[dict(guide, scenes=[9, 10], eventItem=2000001, fade=False)])):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                rt._validate_stage(68498, bad)


if __name__ == '__main__':
    unittest.main()
