"""Offline challenge, cast and scene tests; no client, sockets or saves."""
from copy import deepcopy
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_msq_runtime import SWITCHES, answered, click, ev, placement, rt, stage_flow, station_flow

# Actual placements; use a separate in-memory journal for every test.
CASES = {
    67888: (1, 2, 155, 2007472, 6487080, [-140.978, 304.127, -311.147], 11, 3, []),
    68507: (1, 2, 621, 2009047, 7074716, [526.818, 69.993, 577.416], 12, 4, [4]),
    68867: (2, 255, 817, 2009878, 7927467, [-78.895, -19.26, 312.512], 12, 9, [9]),
    68878: (2, 3, 817, 2009894, 7928439, [-259.51, -2.373, 332.835], 12, 16, []),
    70482: (1, 2, 1185, 2013767, 10392620, [-99.321, 100.0, -193.866], 12, 4, [4]),
}
NONCE = '0123456789abcdef' * 2


def fixture(q):
    seq, nxt, zone, actor, instance, pos, action, n, clips = CASES[q]
    site = dict(kind='eobj', actor=actor, instance=instance, territory=zone, position=pos,
                scenes=[n], clips=clips, fade=not clips, eventAction=action)
    wait = dict(seq=seq, op='wait', sites=[site], block='')
    rt._validate_stage(q, wait)
    row = dict(id=q, name='fixture', level=70, previous=[q-1], checks=[], clears=[],
               steps=[wait, dict(seq=nxt, op='blocked', sites=[], block='fixture')],
               rewards=dict(items=[], optional=[], gil=0, expFactor=0))
    plans = ev.QuestPlans(dict(quests=[rt._plan(row)]), scenes_new=True)
    plans.msq_runtime = rt.MsqRuntime({q: row})
    flow = stage_flow(plans, placement(zone), q, seq)
    return flow, site


class TimedWait(unittest.TestCase):
    def setUp(self):
        env = mock.patch.dict(os.environ, SWITCHES, clear=True)
        env.start()
        self.addCleanup(env.stop)

    def begin(self, q=68507):
        flow, site = fixture(q)
        result = click(flow, q, site)
        self.assertEqual([p[0] for p in result.packets], ['EventStart'], result.notes)
        request, = result.rules
        self.assertEqual(request, dict(type='quest-op', ctx=1, op='wait-begin', questId=q,
                                       seq=CASES[q][0], npc=0, eobj=site['actor'],
                                       instance=site['instance'], eventAction=site['eventAction']))
        reply = dict(type='quest-result', ctx=1, op='wait-begin', questId=q,
                     accepted=True, waitNonce=NONCE)
        return flow, site, reply

    def cast(self, q=68507):
        flow, site, reply = self.begin(q)
        result = flow.on_rules(reply)
        self.assertFalse(result.rules)
        self.assertEqual(result.packets, [station_flow.cast_packet(site['eventAction'], True)], result.notes)
        session = flow.open[q]
        self.assertEqual(session.waiting, 'cast')
        self.assertTrue(flow.on_rules(reply).ignored_reply)
        self.assertFalse(click(flow, q, site).rules)
        self.assertEqual(flow.mirror.active[q]['seq'], CASES[q][0])
        return flow, site, session

    def finish(self, flow, session, delta=0):
        with mock.patch.object(rt.time, 'monotonic', return_value=session.ctx['msq_due'] + delta):
            return station_flow.cast_finish(flow, session)

    def test_challenge_cast_scene_then_host(self):
        for q in CASES:
            with self.subTest(quest=q):
                flow, site, session = self.cast(q)
                self.assertEqual(session.ctx['stationCast']['secs'], {11: 2, 12: 5}[site['eventAction']])
                played = self.finish(flow, session)
                self.assertEqual([p[0] for p in played.packets], ['ActorControl', 'EventPlay'], played.notes)
                self.assertEqual(played.packets[0], station_flow.cast_packet(site['eventAction'], False))
                self.assertFalse(played.rules)
                self.assertIsNone(self.finish(flow, session))
                n, = site['scenes']
                returned = flow.on_scene_return(q, n, 0, [0, 0])
                self.assertFalse(returned.packets)
                req, = returned.rules
                expected = dict(type='quest-op', ctx=2, op='wait', questId=q, seq=CASES[q][0],
                                npc=0, eobj=site['actor'], instance=site['instance'],
                                scene=n, scenes=[n], result=1, eventAction=site['eventAction'], waitNonce=NONCE)
                if site['clips']:
                    expected['cutsceneDone'] = [n]
                self.assertEqual(req, expected)
                self.assertFalse(flow.on_scene_return(q, n, 0, [0, 0]).rules)
                self.assertEqual(flow.mirror.active[q]['seq'], CASES[q][0])
                msg = answered(flow, req)
                self.assertTrue(flow.on_rules(dict(msg, op='interact')).ignored_reply)
                self.assertEqual(flow.on_rules(msg).finished, [q])
                self.assertEqual(flow.mirror.active[q]['seq'], CASES[q][1])
                self.assertTrue(flow.on_rules(msg).ignored_reply)

    def test_challenge_must_match_pending_context(self):
        flow, site, reply = self.begin()
        for change in (dict(ctx=5), dict(ctx=True), dict(questId=67888), dict(type='quest-update')):
            result = flow.on_rules(dict(reply, **change))
            self.assertTrue(result.ignored_reply)
            self.assertFalse(result.packets)
        self.assertFalse(flow.on_scene_return(68507, 4, 0, [0, 0]).rules)
        self.assertEqual(flow.open[68507].waiting, 'rules')
        self.assertEqual(flow.expire(now=flow.open[68507].rules_since+1000).finished, [68507])
        self.assertTrue(flow.on_rules(reply).ignored_reply)

    def test_refused_or_malformed_begin_never_casts_or_updates(self):
        for change in (dict(accepted=False), dict(accepted=1), dict(waitNonce=None), dict(waitNonce='A'*32),
                       dict(waitNonce='f'*31), dict(entry=dict(quest=68507, seq=2)),
                       dict(cleared=True), dict(completeFlag=True), dict(updated=[1]), dict(tradeDone=True),
                       dict(reward={'gil': 1})):
            with self.subTest(change=change):
                flow, site, reply = self.begin()
                result = flow.on_rules(dict(reply, **change))
                self.assertEqual([p[0] for p in result.packets], ['EventFinish'])
                self.assertFalse(flow.open)
                self.assertEqual(flow.mirror.active[68507]['seq'], 1)

    def test_early_or_moved_cast_never_plays(self):
        for fault in ('early', 'movement', 'stale', 'target', 'wrong-action', 'duration', 'disabled'):
            with self.subTest(fault=fault):
                flow, site, session = self.cast()
                if fault == 'movement':
                    x, y, z = flow.attune_position
                    flow.attune_position = (x+1.5, y, z)
                elif fault == 'stale':
                    flow.mirror.active[68507]['slot'] += 1
                elif fault == 'target':
                    session.target += 1
                elif fault == 'wrong-action':
                    session.ctx['stationCast']['row'] = 11
                elif fault == 'duration':
                    session.ctx['stationCast']['secs'] = 1
                elif fault == 'disabled':
                    os.environ['OF_QUEST_EOBJ'] = '0'
                done = self.finish(flow, session, -.1 if fault == 'early' else 0)
                self.assertEqual([p[0] for p in done.packets], ['ActorControl', 'EventFinish'])
                self.assertFalse(done.rules)
                self.assertNotIn(68507, flow.open)

    def test_aborted_cast_stops_bar_and_invalidates_timer(self):
        flow, site, session = self.cast()
        result = flow.on_scene_return(68507, 4, 1, [0, 0])
        self.assertEqual([p[0] for p in result.packets], ['ActorControl', 'EventFinish'])
        self.assertIsNone(self.finish(flow, session))
        self.assertEqual(flow.mirror.active[68507]['seq'], 1)

    def test_timer_only_applies_to_the_original_front_once(self):
        flow, site, reply = self.begin()
        front = SimpleNamespace(lock=mock.MagicMock(), evflow=flow, _events_apply=mock.Mock(), L=mock.Mock())
        station_flow.attach(flow, front)
        with mock.patch.object(station_flow.threading, 'Timer') as timer:
            flow.on_rules(reply)
        timer.return_value.start.assert_called_once()
        seconds, callback = timer.call_args.args
        self.assertEqual(seconds, 5)
        front.evflow = None
        callback(*timer.call_args.kwargs['args'])
        front._events_apply.assert_not_called()
        front.evflow = flow
        with mock.patch.object(rt.time, 'monotonic', return_value=flow.open[68507].ctx['msq_due']):
            callback(*timer.call_args.kwargs['args'])
            callback(*timer.call_args.kwargs['args'])
        front._events_apply.assert_called_once()
        step, = front._events_apply.call_args.args
        self.assertEqual([p[0] for p in step.packets], ['ActorControl', 'EventPlay'])
        self.assertFalse(step.rules)
        front.L.assert_not_called()

    def test_malformed_or_cancelled_scene_cannot_confirm(self):
        for n, status, args in ((4, 1, [0, 0]), (5, 0, [0, 0]), (4, 0, [1, 0, 0])):
            with self.subTest(scene=n, status=status, args=args):
                flow, site, session = self.cast()
                self.finish(flow, session)
                step = flow.on_scene_return(68507, n, status, args)
                self.assertEqual(step.finished, [68507])
                self.assertFalse(step.rules)
                self.assertEqual(flow.mirror.active[68507]['seq'], 1)

    def test_schema_requires_timed_eobj(self):
        flow, site = fixture(68507)
        stage = flow.plans.msq_runtime.stages[68507, 1]
        for change in (dict(eventAction=True), dict(eventAction=12.0), dict(eventAction=1), dict(kind='npc')):
            with self.assertRaises(ValueError):
                rt._validate_stage(68507, dict(stage, sites=[dict(site, **change)]))
        with self.assertRaises(ValueError):
            rt._validate_stage(68507, dict(stage, op='interact'))
        missing = deepcopy(stage)
        del missing['sites'][0]['eventAction']
        with self.assertRaises(ValueError):
            rt._validate_stage(68507, missing)


if __name__ == '__main__':
    unittest.main()
