"""66726 after the ward. Synthetic character, memory link and host replies only."""
import copy
import os
from pathlib import Path
import struct
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import bridge_front as bridge
import duty_finder as finder
import duty_test_kit as kit
import duty_wire as wire
import quest_trial as trial
from test_archon_route import answer, bridge as character, entry, ops, ret, scenes, talk
from test_moogle_escort import ENV as ESCORT
from travel_flow import after_finish_steps

Q, REPORT = 66726, 4307834
ENV = dict(ESCORT, OF_EVENTS='1', OF_DUTY='1', OF_DUTY_COMBAT='1', OF_DUTY_MOOGLE_TRIAL='1',
           OF_DUTY_WIRE='spawnid,acs-late,finder,finder-929', OF_DUTY_FINDER_TIMEOUT_S='0')


def make(seq, zone=152, level=50, prior=(66725,), counter=0):
    record = entry(seq, Q)
    record['vars'][0] = counter
    b = character(zone, 0, level=level, completed=prior, other=[record])
    if zone == 153:
        b.pos = tuple(b.evflow.table.by_instance[REPORT]['position'])
    return b


def requests(b):
    return [m for m in b.link.msgs if m['type'] in ('quest-op', 'duty-op')]


def stage(b):
    return (b.evmirror.active.get(Q) or {}).get('seq')


def queue(b, *cfcs):
    data = bytearray(40)
    struct.pack_into('<%dH' % len(cfcs), data, 0x1a, *cfcs)
    b.on_client_ipc(finder.C_QUEUE_DUTIES, data)


def ready(instance=1):
    return dict(type='duty-result', ctx=finder.FINDER_CTX, op='register', accepted=True,
                action='ready', cfc=66, territory=1067, instance=instance)


def respond(b, yes):
    b.on_client_ipc(finder.C_929, bytes([0 if yes else 1]) + bytes(7))


class MoogleTrial(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, ENV, clear=True)
        env.start()
        self.addCleanup(env.stop)

    def test_contract(self):
        doc = trial.load(Q)
        self.assertTrue(trial.moogle_route(doc))
        for key in ('OF_DUTY', 'OF_DUTY_COMBAT', 'OF_DUTY_MOOGLE_TRIAL', 'OF_MOOGLE_ESCORT', 'OF_DAWN'):
            with self.subTest(key=key), patch.dict(os.environ, {key:'0'}):
                self.assertFalse(trial.moogle_trial_enabled())
        for seq, key, value in ((7, 'listener', 5020000), (7, 'dutyClearCfcId', 929),
                                (8, 'arrivalTerritory', 1067), (8, 'dutyClearCfcId', 66), (255, 'targetEnpc', [])):
            bad = copy.deepcopy(doc)
            next(r for r in bad['steps'] if r['seq'] == seq)[key] = value
            self.assertFalse(trial.moogle_route(bad))
        with patch.dict(os.environ, {'OF_DUTY_MOOGLE_TRIAL':'0'}):
            self.assertTrue(trial.moogle_route(doc))
            for seq, zone in ((7, 152), (8, 152), (255, 153)):
                b = make(seq, zone)
                queue(b, 66)
                talk(b, REPORT, qid=Q)
                self.assertFalse(requests(b) or scenes(b))

    def test_models(self):
        models = {int(k):v for k,v in bridge.load_json('bnpc-models.json')['bases'].items()}
        b = kit.bridge(1067)
        b.in_duty_zone, b.hate = True, set()
        b.models = bridge.trial_bnpc_models(models, os.environ, bridge.load_json)
        self.assertEqual(set(b.models) - set(models), set(range(14620, 14628)))
        for i in range(8):
            b.on_rules(dict(type='spawn', kind='enemy', id='test-' + str(i), name='Test',
                            bnpcBase=14620+i, bnpcName=718+i, level=50,
                            x=0.0, y=0.0, z=0.0, rot=0.0, hp=100, hpMax=100))
            self.assertTrue(any('BNpcName %d BNpcBase %d ModelChara 8 NpcEquip %d' %
                                (718+i, 14620+i, 328+i) in text for text in b.logs))
        self.assertEqual([p[0] for p in b.c.sent], ['NpcSpawn'] * 8)
        bad = bridge.load_json('bnpc-models-moogle.json')
        bad['bases']['14627']['gear'][1] = 0
        with self.assertRaises(ValueError):
            bridge.trial_bnpc_models(models, os.environ, lambda _: bad)
        with self.assertRaises(ValueError):
            bridge.trial_bnpc_models({14620:{}}, os.environ, bridge.load_json)
        off = dict(os.environ, OF_DUTY_MOOGLE_TRIAL='0')
        self.assertIs(bridge.trial_bnpc_models(models, off, lambda _: self.fail('read while disabled')), models)

    def test_content_and_finder(self):
        b = make(7)
        b._content_rows = frozenset()
        b._apply_content_list(dict(type='duty-result', action='state', op='list',
                                   accepted=True, unlocked=[dict(cfc=66)]))
        self.assertEqual(b._content_rows, frozenset({20011}))
        for choices in ((66, 66), (2, 66), (66, 77)):
            queue(b, *choices)
        self.assertFalse(requests(b))
        queue(b, 66)
        queue(b, 66)
        self.assertEqual(requests(b), [dict(type='duty-op', ctx=finder.FINDER_CTX, op='register', cfc=66)])
        b.on_rules(ready())
        respond(b, False)
        self.assertEqual(requests(b)[-1], dict(type='duty-op', ctx=finder.FINDER_CTX, op='commence',
                                                 answer='withdraw', cfc=66, instance=1))
        queue(b, 66)
        b.on_rules(ready())
        self.assertEqual(finder.state(b), finder.REGISTERING)
        b.on_rules(ready(2))
        b.on_rules(ready(2))
        self.assertEqual(finder.state(b), finder.READY)
        respond(b, True)
        respond(b, True)
        self.assertEqual([r.get('answer', r['op']) for r in requests(b)],
                         ['register', 'withdraw', 'register', 'commence'])
        self.assertEqual(requests(b)[-1], dict(type='duty-op', ctx=finder.FINDER_CTX, op='commence',
                                                 answer='commence', cfc=66, instance=2))
        enter = dict(ready(2), action='enter', op='commence')
        # Ask the Finder hook, not the zoning worker. Exactly one handoff.
        for bad in ({'ctx':123}, {'instance':1}, {'territory':152}, {'cfc':929}, {'op':'register'}):
            self.assertTrue(finder.on_result(b, dict(enter, **bad), wire.tokens()))
            self.assertEqual(finder.state(b), finder.COMMENCING)
        self.assertFalse(finder.on_result(b, enter, wire.tokens()))
        self.assertEqual(finder.state(b), finder.ENTERING)
        self.assertTrue(finder.on_result(b, enter, wire.tokens()))
        self.assertEqual(stage(b), 7)
        self.assertFalse(scenes(b) or ops(b))

    def test_registration_boundaries(self):
        for seq, kw in ((7, {'prior':()}), (7, {'level':49}), (7, {'zone':153}), (7, {'counter':1}), (255, {})):
            b = make(seq, **kw)
            queue(b, 66)
            self.assertFalse(requests(b))
        b = make(7)
        for suffix in (',finder-auto', ',finder-797', ',finder-only-77'):
            with patch.dict(os.environ, {'OF_DUTY_WIRE':ENV['OF_DUTY_WIRE']+suffix}):
                queue(b, 66)
                self.assertFalse(requests(b))
        queue(b, 66)
        b.on_rules(dict(ready(), territory=929))
        self.assertEqual(finder.state(b), finder.IDLE)
        queue(b, 66)
        b.on_rules(ready(2))
        b.evmirror.active[Q]['seq'] = 8
        respond(b, True)
        self.assertEqual(requests(b)[-1]['answer'], 'withdraw')
        self.assertFalse([m for m in requests(b) if m.get('answer') == 'commence'])

    def test_unverified_and_duplicate_results(self):
        b = make(7)
        ret(b, 32, qid=Q)
        ret(b, 35, 1, qid=Q)
        b.on_rules(dict(type='quest-update', entry=entry(8, Q)))
        for op in ('duty-cleared', 'battle-result', 'scene-finished', 'complete'):
            b.on_rules(dict(type='quest-result', ctx=1, questId=Q, op=op, accepted=True,
                            entry=entry(255, Q), cleared=True, completeFlag=True))
        self.assertEqual(stage(b), 7)
        self.assertFalse(b.evflow.moogle_arrival())
        self.assertFalse(scenes(b) or requests(b))
        for args in ({'zone':153}, {'prior':()}, {'counter':1}):
            b = make(8, **args)
            self.assertFalse(scenes(b) or requests(b))

    def test_authoritative_field_update(self):
        # Exercise a field-only sync without simulating a kill or an award.
        # No scene is allowed while the duty is still active.
        from types import SimpleNamespace
        b = make(7)
        b.a.territory = b.evflow.table.territory = 1067
        b.in_duty_zone = True
        b.duty_director = SimpleNamespace(cfc=929)
        msg = dict(type='quest-update', entry=entry(8, Q))
        b.on_rules(msg)
        self.assertEqual(stage(b), 7)
        b.duty_director.cfc = 66
        b.on_rules(dict(msg, entry=entry(255, Q)))
        self.assertEqual(stage(b), 7)
        b.on_rules(msg)
        b.on_rules(msg)
        self.assertEqual(stage(b), 8)
        self.assertEqual(len([p for p in b.c.sent if p[0] == 'UpdateQuest']), 1)
        self.assertFalse(b.evflow.moogle_arrival())
        self.assertFalse(requests(b) or scenes(b))

    def test_arrival(self):
        b = make(8)
        self.assertEqual(scenes(b), [32])
        self.assertEqual(b.evflow.open[Q].arg, 152)
        self.assertFalse(b.evflow.moogle_arrival())
        ret(b, 35, 1, qid=Q)
        ret(b, 32, status=53, qid=Q)
        self.assertFalse(ops(b))
        for field in ('in_duty_zone', 'zoning'):
            with patch.object(b, field, True, create=True):
                self.assertFalse(b.evflow.moogle_arrival())
        b._events_apply(b.evflow.moogle_arrival())
        ret(b, 32, 1, qid=Q)
        self.assertFalse(ops(b))
        b._events_apply(b.evflow.moogle_arrival())
        ret(b, 32, qid=Q)
        ret(b, 32, qid=Q)
        req, = requests(b)
        self.assertEqual(req, dict(type='quest-op', op='scene-finished', questId=Q, seq=8, scene=32,
                                   npc=0, eobj=0, instance=1067, listener=5020000, territory=152, result=1, ctx=req['ctx']))
        for bad in ({'op':'complete'}, {'slot':1}, {'ctx':req['ctx']+1}, {'entry':entry(8, Q)},
                    {'cleared':True}, {'completeFlag':True}, {'entry':entry(255, Q+1)}):
            answer(b, req, **dict({'questId':Q, 'entry':entry(255, Q)}, **bad))
        self.assertEqual(stage(b), 8)
        answer(b, req, questId=Q, entry=entry(255, Q))
        answer(b, req, questId=Q, entry=entry(255, Q))
        self.assertEqual(stage(b), 255)
        self.assertFalse(b.evflow.moogle_arrival())
        self.assertNotIn(Q, b.evflow.open)
        fade, = after_finish_steps('scene', 152, discover=False)
        hits = [i for i, p in enumerate(b.c.sent) if p == (fade.name, fade.opcode, fade.payload)]
        self.assertEqual(len(hits), 3)
        self.assertTrue(all(i > 0 and b.c.sent[i-1][0] == 'EventFinish' for i in hits))

    def test_report(self):
        b = make(255, 153)
        location = b.pos
        b.pos = location[0], location[1]+6.1, location[2]
        talk(b, REPORT, qid=Q)
        b.pos = location
        talk(b, 1007862, qid=Q)
        self.assertFalse(scenes(b))
        for args in ((), (0,), (1, 1), (1, 0, 1)):
            talk(b, REPORT, qid=Q)
            self.assertEqual(scenes(b)[-1], 35)
            ret(b, 35, *args, qid=Q)
        talk(b, REPORT, qid=Q)
        with patch.object(b.a, 'territory', 152):
            ret(b, 35, 1, qid=Q)
        self.assertFalse(ops(b))
        for values in ((1,), (1, 0)):
            talk(b, REPORT, qid=Q)
            ret(b, 35, *values, qid=Q)
            answer(b, ops(b)[-1], questId=Q, accepted=False, reason='declined')
            self.assertEqual(stage(b), 255)
        talk(b, REPORT, qid=Q)
        ret(b, 35, 1, 0xffffffff, qid=Q)
        ret(b, 35, 1, 0xffffffff, qid=Q)
        req = ops(b)[-1]
        self.assertEqual(len(ops(b)), 3)
        self.assertEqual(req, dict(type='quest-op', op='complete', questId=Q, seq=255, scene=35, result=1,
                                   npc=1007862, eobj=0, instance=REPORT, territory=153, choice=-1, ctx=req['ctx']))
        for bad in ({'ctx':0}, {'slot':1}, {'cleared':False}, {'completeFlag':False}, {'entry':entry(255, Q)}):
            answer(b, req, **dict({'questId':Q, 'cleared':True, 'completeFlag':True}, **bad))
            self.assertNotIn(Q, b.evmirror.completed)
        answer(b, req, questId=Q, cleared=True, completeFlag=True)
        answer(b, req, questId=Q, cleared=True, completeFlag=True)
        talk(b, REPORT, qid=Q)
        self.assertIn(Q, b.evmirror.completed)
        self.assertNotIn(Q, b.evmirror.active)
        self.assertEqual(len([p for p in b.c.sent if p[0] == 'QuestCompleteFlag']), 1)


if __name__ == '__main__':
    unittest.main()
