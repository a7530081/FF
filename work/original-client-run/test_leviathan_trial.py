"""Isolated 66897 / CFC 72. Memory connection, synthetic character and host replies only."""
import copy
import os
from pathlib import Path
import sys
from types import SimpleNamespace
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
from test_archon_route import answer, bridge as character, entry, ret, scenes, talk
from test_moogle_trial import queue, respond
from travel_flow import after_finish_steps

Q = 66897
ISSUER, GUIDE, REPORT = 4629181, 4054953, 4087076
ENV = dict(OF_EVENTS='1', OF_QUEST_TRIAL='66897', OF_DUTY_LEVIATHAN_TRIAL='1',
           OF_DUTY='1', OF_DUTY_COMBAT='1', OF_EXPANSION_TERRAIN='1', OF_SCENES_NEW='1',
           OF_QUEST_VARS='1', OF_ROOM_WARP='1', OF_DUTY_FINDER_TIMEOUT_S='0',
           OF_DUTY_WIRE='spawnid,acs-late,finder,finder-929')


def make(seq=0, zone=135, level=50, prior=(66896,)):
    b = character(zone, 0, level=level, completed=prior, other=[entry(seq, Q)] if seq else [])
    site = {129:GUIDE, 135:ISSUER, 198:REPORT}[zone]
    b.pos = tuple(b.evflow.table.by_instance[site]['position'])
    return b


def stage(b):
    return (b.evmirror.active.get(Q) or {}).get('seq')


def requests(b):
    return [m for m in b.link.msgs if m['type'] in ('quest-op', 'duty-op', 'command-room-entry')]


def ready(instance):
    return dict(type='duty-result', ctx=finder.FINDER_CTX, op='register', accepted=True,
                action='ready', cfc=72, territory=281, instance=instance)


def restored(b, zone):
    # Check that a restore is emitted once and only after the event closes.
    fade, = after_finish_steps('scene', zone, discover=False)
    return [i for i, packet in enumerate(b.c.sent) if packet[0] == fade.name and packet[-1] == fade.payload]


class LeviathanTrial(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, ENV, clear=True)
        env.start()
        self.addCleanup(env.stop)

    def test_isolated_contract(self):
        q = trial.load(Q)
        self.assertTrue(trial.leviathan_route(q))
        for changes in ({'OF_QUEST_TRIAL':'66897,66726'}, {'OF_MSQ_BATCH':'1'}, {'OF_DUTY_LEVIATHAN_TRIAL':'0'},
                        {'OF_EXPANSION_TERRAIN':'0'}, {'OF_SCENES_NEW':'0'}, {'OF_DUTY_COMBAT':'0'},
                        {'OF_DUTY':'0'}, {'OF_ROOM_WARP':'0'}, {'OF_NO_TRAVEL':'1'},
                        {'OF_DUTY_WIRE':'finder,finder-auto,finder-929'}, {'OF_DUTY_WIRE':'finder'}):
            with self.subTest(changes=changes), patch.dict(os.environ, changes):
                self.assertFalse(trial.leviathan_route(q))
        for field, value in (('listener',5020000), ('territoryId',1067), ('instanceContentRow',20011),
                             ('targetEnpc',[1002694]), ('scenes',[{'scene':15}])):
            bad = copy.deepcopy(q)
            bad['steps'][1][field] = value
            self.assertFalse(trial.leviathan_route(bad))
        with patch.dict(os.environ, {'OF_DUTY_LEVIATHAN_TRIAL':'0'}):
            for seq, zone, site in ((0,135,ISSUER), (1,135,ISSUER), (255,129,GUIDE), (255,198,REPORT)):
                b = make(seq, zone)
                queue(b, 72)
                talk(b, site, qid=Q)
                self.assertFalse(scenes(b) or requests(b))

    def test_numeric_models(self):
        models = {int(k):v for k,v in bridge.load_json('bnpc-models.json')['bases'].items()}
        b = kit.bridge(281)
        b.in_duty_zone, b.hate = True, set()
        b.models = bridge.trial_bnpc_models(models, os.environ, bridge.load_json)
        self.assertEqual(set(b.models) - set(models), {2663, 2694})
        for base, name, model in ((2663,2550,305), (2694,2551,642)):
            b.on_rules(dict(type='spawn', kind='enemy', id='test-' + str(base), name='Test',
                            bnpcBase=base, bnpcName=name, level=50, x=0., y=0., z=0., rot=0., hp=100, hpMax=100))
            self.assertIn('BNpcName %d BNpcBase %d ModelChara %d' % (name, base, model), b.logs[-1])
        self.assertEqual([p[0] for p in b.c.sent], ['NpcSpawn', 'NpcSpawn'])
        bad = bridge.load_json('bnpc-models-leviathan.json')
        bad['bases']['2694']['modelChara'] = 305
        with self.assertRaises(ValueError):
            bridge.trial_bnpc_models(models, os.environ, lambda _: bad)
        with self.assertRaises(ValueError):
            bridge.trial_bnpc_models({2663:{}}, os.environ, bridge.load_json)
        off = dict(os.environ, OF_DUTY_LEVIATHAN_TRIAL='0')
        self.assertIs(bridge.trial_bnpc_models(models, off, lambda _: self.fail('read while off')), models)

    def test_offer_acceptance_once(self):
        b = make()
        talk(b, ISSUER, qid=Q)
        ret(b, 0, 1, qid=Q)
        self.assertEqual(scenes(b), [0, 1])
        self.assertFalse(requests(b))
        ret(b, 0, 1, qid=Q)
        ret(b, 1, qid=Q)
        ret(b, 1, qid=Q)
        pending, = requests(b)
        self.assertEqual(pending, dict(type='quest-op', op='accept', ctx=pending['ctx'], questId=Q,
            seq=0, scene=1, npc=1008693, territory=135, instance=ISSUER, result=1, choice=-1, eobj=0))
        answer(b, pending, questId=Q, entry=entry(255, Q))
        self.assertIsNone(stage(b))
        answer(b, pending, questId=Q, entry=entry(1, Q))
        answer(b, pending, questId=Q, entry=entry(1, Q))
        self.assertEqual(stage(b), 1)
        self.assertFalse(b.evflow.open)
        self.assertEqual(len(restored(b, 135)), 1)
        self.assertEqual(b.c.sent[restored(b, 135)[0]-1][0], 'EventFinish')

    def test_bad_sites_and_cancellations(self):
        for args in ({'level':49}, {'prior':()}):
            b = make(**args)
            talk(b, ISSUER, qid=Q)
            self.assertFalse(scenes(b) or requests(b))
        for seq, zone, site in ((0,135,ISSUER), (255,129,GUIDE), (255,198,REPORT)):
            b = make(seq, zone)
            b.pos = (b.pos[0], b.pos[1] + 6.1, b.pos[2])
            talk(b, site, qid=Q)
            self.assertFalse(scenes(b) or requests(b))
        for seq, zone, site, scene, values in ((0,135,ISSUER,0,[0]), (255,198,REPORT,15,[]),
                (255,198,REPORT,15,[1,7]), (255,129,GUIDE,17,[1]), (255,129,GUIDE,17,[])):
            b = make(seq, zone)
            talk(b, site, qid=Q)
            ret(b, scene, *values, qid=Q)
            self.assertFalse(requests(b) or b.evflow.open)
            if not values:
                self.assertFalse(restored(b, zone))
        b = make()
        talk(b, ISSUER, qid=Q)
        ret(b, 0, 1, qid=Q)
        b.pos = (0., 0., 0.)
        ret(b, 1, qid=Q)
        self.assertFalse(requests(b))
        self.assertTrue(restored(b, 135))

    def test_ready_and_field_binding(self):
        b = make(1)
        b._content_rows = frozenset()
        b._apply_content_list(dict(type='duty-result', action='state', op='list',
                                   accepted=True, unlocked=[dict(cfc=72)]))
        self.assertEqual(b._content_rows, frozenset({20017}))
        for selected in ((72,72), (2,72), (72,66), (66,), (77,), (4,)):
            queue(b, *selected)
        self.assertFalse(requests(b))
        queue(b, 72)
        queue(b, 72)
        self.assertEqual(requests(b), [dict(type='duty-op', ctx=finder.FINDER_CTX, op='register', cfc=72)])
        b.on_rules(ready(1))
        respond(b, False)
        self.assertEqual(requests(b)[-1], dict(type='duty-op', ctx=finder.FINDER_CTX, op='commence',
                                                answer='withdraw', cfc=72, instance=1))
        queue(b, 72)
        b.on_rules(ready(1))
        self.assertEqual(finder.state(b), finder.REGISTERING)
        b.on_rules(ready(2))
        b.on_rules(ready(2))
        respond(b, True)
        respond(b, True)
        self.assertEqual([r.get('answer', r['op']) for r in requests(b)],
                         ['register', 'withdraw', 'register', 'commence'])
        self.assertEqual(requests(b)[-1], dict(type='duty-op', ctx=finder.FINDER_CTX, op='commence',
                                               answer='commence', cfc=72, instance=2))
        enter = dict(ready(2), action='enter', op='commence')
        for bad in ({'ctx':-1}, {'op':'register'}, {'instance':1}, {'territory':135}, {'cfc':66}):
            self.assertTrue(finder.on_result(b, dict(enter, **bad), wire.tokens()))
            self.assertEqual(finder.state(b), finder.COMMENCING)
        # Check only the handoff, never launch a zoning worker.
        self.assertFalse(finder.on_result(b, enter, wire.tokens()))
        self.assertTrue(finder.on_result(b, enter, wire.tokens()))
        self.assertEqual(finder.state(b), finder.ENTERING)
        self.assertEqual(stage(b), 1)

    def test_bound_exit(self):
        from duty_flow import party_plan
        party, = party_plan(8)
        self.assertEqual([m['role'] for m in party], ['tank']*2 + ['healer']*2 + ['melee']*2 + ['ranged']*2)
        self.assertEqual(sum(m['player'] for m in party), 1)
        b = kit.bridge(281)
        b.in_duty_zone = True
        zone = b.duty_enter_zone(dict(ready(7), action='enter', op='commence'))
        with patch.object(b, 'zone_change'):
            b._duty_zone_in(zone)
        st = b.duty_director
        self.assertEqual((st.cfc, st.territory, st.row), (72, 281, 20017))
        b._duty_spawn_eobjs(st)
        exit_obj, = [o for o in b.duty_eobjs.values() if o.get('gtype') == 6]
        self.assertEqual((exit_obj['layout'], exit_obj['base'], exit_obj['shown']), (4600461, 2000139, False))
        award = dict(type='duty-result', ctx=0, op='event', action='award', accepted=True,
                     cfc=72, territory=281, state='cleared', instance=7)
        for wrong in ({'instance':6}, {'cfc':66}, {'territory':135}, {'state':'active'}, {'accepted':False}):
            b.on_rules(dict(award, **wrong))
            self.assertFalse(st.completed or exit_obj['shown'])
        b.on_rules(award)
        self.assertTrue(st.completed and exit_obj['shown'])
        count = len(b.c.sent)
        b.on_rules(award)
        self.assertEqual(len(b.c.sent), count)

    def test_no_self_award(self):
        for seq, zone in ((0,135),(1,129),(1,198),(255,135)):
            b = make(seq, zone)
            queue(b, 72)
            self.assertFalse(requests(b))
        b = make(1)
        queue(b, 72)
        b.on_rules(ready(3))
        b.a.territory = 129
        respond(b, True)
        self.assertEqual(requests(b)[-1]['answer'], 'withdraw')
        b = make(1)
        msg = dict(type='quest-update', entry=entry(255, Q))
        b.on_rules(msg)
        self.assertEqual(stage(b), 1)
        b.a.territory = b.evflow.table.territory = 281
        b.in_duty_zone = True
        b.duty_director = SimpleNamespace(cfc=66)
        b.on_rules(msg)
        self.assertEqual(stage(b), 1)
        b.duty_director.cfc = 72
        b.on_rules(dict(msg, entry=dict(entry(255, Q), slot=1)))
        self.assertEqual(stage(b), 1)
        b.on_rules(msg)
        self.assertEqual(stage(b), 255)
        self.assertFalse(scenes(b) or requests(b))
        self.assertFalse(scenes(make(255, 135)))

    def test_room_and_report(self):
        b = make(255, 129)
        talk(b, GUIDE, qid=Q)
        ret(b, 17, 4, qid=Q)
        ret(b, 17, 4, qid=Q)
        self.assertEqual(requests(b), [dict(type='command-room-entry', questId=Q, seq=255, scene=17,
                                          npc=1001029, instance=GUIDE, territory=129, result=4)])
        self.assertEqual(stage(b), 255)
        b = make(255, 198)
        talk(b, REPORT, qid=Q)
        ret(b, 15, 1, qid=Q)
        ret(b, 15, 1, qid=Q)
        pending, = requests(b)
        self.assertEqual(pending, dict(type='quest-op', op='complete', ctx=pending['ctx'], questId=Q,
            seq=255, scene=15, npc=1002694, territory=198, instance=REPORT, result=1, choice=-1, eobj=0))
        answer(b, pending, questId=Q, cleared=True, completeFlag=False)
        self.assertEqual(stage(b), 255)
        answer(b, pending, questId=Q, cleared=True, completeFlag=True)
        answer(b, pending, questId=Q, cleared=True, completeFlag=True)
        self.assertIn(Q, b.evmirror.completed)
        self.assertIsNone(stage(b))
        self.assertEqual(len(restored(b, 198)), 1)
        self.assertEqual(b.c.sent[restored(b, 198)[0]-1][0], 'EventFinish')
        self.assertEqual([p[0] for p in b.c.sent].count('QuestCompleteFlag'), 1)
        self.assertFalse(b.evflow.open)


if __name__ == '__main__':
    unittest.main()
