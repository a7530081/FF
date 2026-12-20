"""Independent handoff station fixtures. No external connection, saved character or service."""
from collections import Counter
import os
from pathlib import Path
import sys
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import arr_events as arr
import arr_handoff as config
import event_flow as ev
import quest_trial as qt
import range_flow as rg
import station_flow as st


DATA = Path(qt.TRIAL_DIR).resolve().parents[1]
ENV = dict(config.FLAGS, OF_ARR_PROFILE=config.PROFILE)


def fixture_entry(q, seq, *, started=0, handed=False):
    counters = {}
    if (q, seq) in arr.BATTLES:
        counters[arr.STARTS[q]] = started
    held = (q, seq) in arr.DELIVERIES and not handed
    return dict(quest=q, slot=1, seq=seq, vars=[0, 16 if held else 0, 0, 0, 0, 0], counters=counters,
                reportTradeConfirmed=1001353 if handed else 0)


def profile():
    plans = ev.QuestPlans({'quests': []}, scenes_new=True)
    qt.apply(plans)
    docs = qt.scene_docs(ev.sf.SceneDocs(str(DATA/'quests/scenes')))
    st.apply(plans, ev.served_capabilities())
    return plans, docs


def station(q, seq, plans, docs, *, handed=False):
    m = ev.QuestMirror()
    d = plans.get(q)
    active = [fixture_entry(q, seq, handed=handed)] if seq else []
    m.apply_sync(dict(active=active, jobId=19, level=50, classBlocked=[], completed=d['requirements']['previous']))
    row = plans.step(q, seq)
    target = next(iter(row['targetEnpc']+row['targetEobj']), row.get('eventRange'))
    zone = target.get('territoryId', target.get('territory'))
    flow = ev.EventFlow(ev.NpcTable.load(str(DATA/'npcs'/('%d.json' % zone))), plans, m, scene_docs=docs)
    flow.attune_position = tuple(target.get('position', target.get('centre')))
    return flow, target


def bridge(flow):
    return SimpleNamespace(evflow=flow, in_world=True, zoning=False, c=Mock(), free=[11], next_id=0x40000001,
                           a=SimpleNamespace(territory=flow.table.territory), L=Mock(), link=Mock(), send=Mock(),
                           pos=flow.attune_position, lock=threading.RLock())


def respond(flow, req):
    q, op, seq = req['questId'], req['op'], req['seq']
    msg = dict(type='quest-result', ctx=req['ctx'], op=op, questId=q, accepted=True, slot=1, updated=[],
               cleared=False, completeFlag=False, entry=None, reward=None)
    if (q, seq) in arr.BATTLES:
        msg['entry'] = fixture_entry(q, seq, started=1)
    elif (q, op) == (65962, 'hand-over'):
        msg['entry'] = fixture_entry(q, seq, handed=True)
    elif op != 'complete':
        msg['entry'] = fixture_entry(q, flow.plans.next_seq(q, seq))
    else:
        pay = flow.plans.get(q)['rewards']
        gil = pay['gil']
        changed = [dict(c=2000, s=0, item=1, qty=gil + 500, hq=False)]
        drops = []
        if req['choice'] >= 0:
            item = pay['optionalItems'][req['choice']]
            drops = [dict(item=item['itemId'], qty=item['count'])]
            changed.append(dict(c=0, s=1, hq=False, **drops[0]))
        msg.update(cleared=True, completeFlag=True, reward=dict(exp=15, gil=gil, items=drops,
                   loot=dict(type='inv-loot', accepted=True, source='quest', gil=gil+500, changed=changed, drops=drops)))
    return msg


def speak(flow, q, target):
    return flow.on_talk((1 << 32) | target['levelRow'], q)


class ArrStationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = patch.dict(os.environ, ENV, clear=True)
        env.start()
        cls.addClassCleanup(env.stop)
        cls.plans, cls.docs = profile()
        cls.ranges = rg.RangeTable.load(str(DATA/'quests/range-triggers.json'))

    def start(self, q, seq=0, **kw):
        return station(q, seq, self.plans, self.docs, **kw)

    def move(self, b, pos):
        rg.on_pos(b, pos, 100.0, self.ranges)

    def test_overlapping_batches_keep_ownership(self):
        plans = SimpleNamespace(get=lambda q: True, msq_runtime=set(config.IDS))
        arr.attach(SimpleNamespace(plans=plans))
        self.assertFalse(hasattr(plans, 'arr_events'))
        plans.msq_runtime.remove(65900)
        arr.attach(SimpleNamespace(plans=plans))
        self.assertIn(65900, plans.arr_events)
        self.assertNotIn(65901, plans.arr_events)
        plans.msq_runtime.add(65900)
        self.assertNotIn(65900, plans.arr_events)

    def test_registered_steps(self):
        self.assertEqual(set(self.plans.quests), set(config.IDS))
        stats = Counter()
        for q in config.IDS:
            for row in self.plans.get(q)['steps']:
                seq = row['seq']
                with self.subTest(q=q, seq=seq):
                    f, target = self.start(q, seq)
                    b = bridge(f)
                    key = q, seq
                    chain = arr.SCENES[q][-1 if seq == 255 else seq]
                    if key in arr.RANGES:
                        self.move(b, f.attune_position)
                        self.move(b, f.attune_position)
                        b.link.send.assert_called_once()
                        request = b.link.send.call_args.kwargs
                        self.assertEqual((request['listener'], request['levelRow']), (5000000, target['levelRow']))
                        op = 'range'
                    else:
                        if 'eobjId' in target:
                            op = 'interact'
                            self.assertEqual(st.spawn_objects(b), 1, b.L.call_args_list)
                            aid = f.table.entity_of['eobj', target['levelRow']]
                            result = f.on_talk(aid, q)
                            if row.get('eventActionId'):
                                self.assertFalse(result.rules)
                                session = f.open[q]
                                self.assertEqual(session.waiting, 'cast')
                                self.assertEqual(session.ctx['stationCast']['secs'], row['eventAction']['CastTime'])
                                result = st.cast_finish(f, session)
                                self.assertIsNone(st.cast_finish(f, session))
                        else:
                            self.assertIn(f.table.by_instance[target['levelRow']], f.table.visible(f.mirror, f.plans))
                            op = 'accept' if seq == 0 else 'complete' if seq == 255 else 'hand-over' if key == (65901, 2) else 'talk'
                            result = speak(f, q, target)
                        for scene in chain:
                            self.assertFalse(result.rules)
                            self.assertIn('EventPlay', [r[0] for r in result.packets], result.notes)
                            args = []
                            if scene == 0 or (q, scene) in ((65901, 9), (65962, 19), (65963, 3)):
                                args = [1]
                            elif seq == 255:
                                args = [1, 2 if q == 65960 else 0]
                            result = f.on_scene_return(q, scene, 0, args + [0, 0])
                            if (q, scene) == (65962, 19):
                                delivery, = result.rules
                                self.assertEqual((delivery['op'], delivery['raw'], delivery['eventItem']),
                                                 ('hand-over', [1], 2001545))
                                self.assertFalse(result.packets)
                                result = f.on_rules(respond(f, delivery))
                                stats['trade-first'] += 1
                        self.assertEqual(len(result.rules), 1, result.notes)
                        request, = result.rules
                        self.assertFalse(f.on_scene_return(q, 0, 0, [1, 0, 0]).rules)
                    self.assertEqual((request['type'], request['questId'], request['seq'], request['op'], request['instance'],
                                      request['scene'], request['npc'], request['result']),
                                     ('quest-op', q, seq, op, target['levelRow'], chain[-1] if chain else -1,
                                      target.get('enpcBaseId', 0), 1))
                    self.assertEqual(request.get('eventAction', 0), row.get('eventActionId', 0))
                    self.assertEqual(request.get('eobj'), target.get('eobjId'))
                    if len(chain) > 1:
                        self.assertEqual(request.get('previousScene'), chain[-2])
                    if op == 'accept':
                        self.assertEqual(request['raw'], [1])
                    if op == 'complete':
                        self.assertEqual(request['choice'], 2 if q == 65960 else -1)
                        self.assertEqual(request['raw'], [1, max(request['choice'], 0)])
                    if op == 'hand-over':
                        self.assertEqual(request['items'], [dict(eventItemId=2001498, count=1)])
                        self.assertEqual(request['raw'], [1])
                    if key == (65963, 1):
                        self.assertIs(request['confirmed'], True)
                    msg = respond(f, request)
                    end = f.on_rules(msg)
                    self.assertFalse(end.ignored_reply, end.notes)
                    self.assertFalse(f.open)
                    self.assertEqual(end.finished, [] if op == 'range' else [q])
                    self.assertTrue(f.on_rules(msg).ignored_reply)
                    if op == 'complete':
                        self.assertIn(q, f.mirror.completed)
                    elif key in arr.BATTLES:
                        self.assertEqual(f.mirror.active[q]['seq'], seq)
                        self.assertEqual(f.mirror.active[q]['arrStarted'], 1)
                        stats['battle'] += 1
                    else:
                        self.assertEqual(f.mirror.active[q]['seq'], f.plans.next_seq(q, seq))
                    stats[op] += 1
        self.assertEqual(stats, Counter(accept=12, complete=12, interact=13, range=4, talk=29,
                                        battle=9, **{'trade-first': 1, 'hand-over': 1}))

    def test_closed_profile_qualification_and_targets(self):
        for env in ({'OF_ARR_PROFILE': ''}, {'OF_MARKET': '0'}, {'OF_MSQ_BATCH': '1'},
                    {'OF_QUEST_VARS_COMPLETE': 'first'}, {'OF_QUEST_TRIAL': '65900'}):
            f, t = self.start(65900)
            with patch.dict(os.environ, env):
                self.assertFalse(ev._available(self.plans, f.mirror, 65900))
                self.assertEqual(speak(f, 65900, t).finished, [65900])
        for kw in (dict(level=49), dict(job_id=36), dict(completed=set()), dict(class_blocked={65963})):
            f, t = self.start(65963)
            f.mirror.__dict__.update(kw)
            self.assertEqual(speak(f, 65963, t).finished, [65963])
        f, t = self.start(65900)
        for target in (t['levelRow'], (1 << 32) | t['enpcBaseId'], (1 << 32) | (t['levelRow'] + 1)):
            self.assertEqual(f.on_talk(target, 65900).finished, [65900])
        for position in (None, [float('nan'), 0, 0], [1e6]*3):
            f.attune_position = position
            self.assertEqual(speak(f, 65900, t).finished, [65900])

    def test_offer_late_and_inconsistent_returns(self):
        q = 65963
        for args in ([], [0], [True], [1, 0]):
            f, t = self.start(q)
            speak(f, q, t)
            step = f.on_scene_return(q, 0, 0, args + [0, 0])
            self.assertEqual(step.finished, [q])
            self.assertFalse(step.rules)
        for bad in ('late', 'stale', 'wrong', 'out-of-order', 'cancel', 'disabled'):
            f, t = self.start(q)
            speak(f, q, t)
            self.assertFalse(speak(f, q, t).packets)
            self.assertFalse(f.on_scene_return(q, 0, 0, [1, 0, 0]).rules)
            if bad == 'stale':
                f.mirror.active[q] = dict(slot=0, seq=1, vars=[0]*6)
            if bad == 'wrong':
                f.attune_position = None
            with patch.dict(os.environ, {'OF_BANQUET': '0' if bad == 'disabled' else '1'}):
                result = f.on_scene_return(q, {'late': 0, 'out-of-order': 2}.get(bad, 1),
                                           1 if bad == 'cancel' else 0, [0, 0])
            self.assertEqual(result.finished, [q])
            self.assertFalse(result.rules)

    def test_scene_3_and_4_require_explicit_consent(self):
        q = 65963
        for args in ([], [0], [True], [1, 1]):
            f, t = self.start(q, 1)
            speak(f, q, t)
            result = f.on_scene_return(q, 3, 0, args + [0, 0])
            self.assertFalse(result.rules)
            self.assertEqual(result.finished, [q])
        f, t = self.start(q, 1)
        speak(f, q, t)
        f.on_scene_return(q, 3, 0, [1, 0, 0])
        self.assertFalse(f.on_scene_return(q, 4, 0, [1, 0, 0]).rules)

    def test_exact_watch_cast_and_host_update(self):
        q = 65959
        f, t = self.start(q, 4)
        speak(f, q, t)
        s = f.open[q]
        f.attune_position = tuple(x+10 for x in f.attune_position)
        expired = st.cast_finish(f, s)
        self.assertFalse(expired.rules)
        self.assertEqual(expired.finished, [q])
        f, t = self.start(q, 4)
        f.mirror.active[q]['arrStarted'] = 1
        self.assertEqual(speak(f, q, t).finished, [q])
        self.assertFalse(f.on_rules(dict(type='quest-update', entry=fixture_entry(q, 4, started=1))).ignored_reply)
        self.assertTrue(f.on_rules(dict(type='quest-update', entry=fixture_entry(q, 255))).ignored_reply)
        self.assertTrue(f.on_rules(dict(type='quest-update', entry=fixture_entry(q, 5), completeFlag=True)).ignored_reply)
        self.assertFalse(f.on_rules(dict(type='quest-update', entry=fixture_entry(q, 5))).ignored_reply)
        self.assertEqual(f.mirror.active[q]['seq'], 5)

    def test_range_reentry_timeout_and_stale_ack(self):
        f, t = self.start(65904, 3)
        b = bridge(f)
        self.move(b, [0, 0, 0])
        b.link.send.assert_not_called()
        self.move(b, f.attune_position)
        first = b.link.send.call_args.kwargs
        flow = f.plans.arr_events
        flow.expires[first['ctx']] = 0
        self.assertTrue(f.on_rules(respond(f, first)).ignored_reply)
        self.move(b, f.attune_position)
        b.link.send.assert_called_once()
        self.move(b, [0, 0, 0])
        self.move(b, f.attune_position)
        req = b.link.send.call_args.kwargs
        self.assertNotEqual(req['ctx'], first['ctx'])
        msg = respond(f, req)
        self.assertTrue(f.on_rules(dict(msg, entry=fixture_entry(65904, 4))).ignored_reply)
        self.assertFalse(f.on_rules(msg).ignored_reply)
        self.assertEqual(f.mirror.active[65904]['seq'], 3)

    def test_trade_and_resume(self):
        q = 65962
        for bad in ('missing', 'double', 'wrong_trade', 'rejected', 'cancel'):
            f, t = self.start(q, 255)
            if bad == 'missing':
                f.mirror.active[q]['vars'] = [0]*6
                self.assertEqual(speak(f, q, t).finished, [q])
                continue
            speak(f, q, t)
            result = f.on_scene_return(q, 19, 0, ([0] if bad == 'cancel' else [1]) + [0, 0])
            if bad == 'cancel':
                self.assertEqual(result.finished, [q])
                self.assertFalse(result.rules)
                continue
            trade, = result.rules
            self.assertFalse(f.on_scene_return(q, 19, 0, [1, 0, 0]).rules)
            msg = respond(f, trade)
            if bad == 'rejected':
                msg.update(accepted=False, entry=None)
                self.assertEqual(f.on_rules(msg).finished, [q])
            elif bad == 'wrong_trade':
                msg['entry']['reportTradeConfirmed'] = 0
                self.assertTrue(f.on_rules(msg).ignored_reply)
            else:
                f.on_rules(msg)
                self.assertTrue(f.on_rules(msg).ignored_reply)
                self.assertEqual(f.on_scene_return(q, 20, 0, [0, 0, 0, 0]).finished, [q])
                self.assertNotIn(q, f.mirror.completed)
        f, t = self.start(q, 255, handed=True)
        speak(f, q, t)
        self.assertEqual(f.open[q].ctx['run'].cur, 20)
        req, = f.on_scene_return(q, 20, 0, [1, 0, 0, 0]).rules
        self.assertEqual((req['op'], req['previousScene']), ('complete', 19))
        self.assertEqual(f.on_rules(respond(f, req)).finished, [q])

    def test_optional_reward_and_once_only_inventory(self):
        q = 65960
        for bad in ([0, 0], [1], [1, 3], [1, 7060], [1, True]):
            f, t = self.start(q, 255)
            speak(f, q, t)
            self.assertFalse(f.on_scene_return(q, 6, 0, bad + [0, 0]).rules)
        f, t = self.start(q, 255)
        inventory = Mock()
        f.unlock_inventory = lambda: inventory
        speak(f, q, t)
        request, = f.on_scene_return(q, 6, 0, [1, 1, 0, 0]).rules
        reply = respond(f, request)
        corrupt = dict(reply, reward=dict(reply['reward'], items=[]))
        self.assertTrue(f.on_rules(corrupt).ignored_reply)
        self.assertFalse(f.plans.arr_events.sync_inventory(f, corrupt))
        self.assertEqual(f.on_rules(reply).finished, [q])
        self.assertTrue(f.plans.arr_events.sync_inventory(f, reply))
        self.assertFalse(f.plans.arr_events.sync_inventory(f, reply))
        inventory.apply.assert_called_once()


if __name__ == '__main__':
    unittest.main()
