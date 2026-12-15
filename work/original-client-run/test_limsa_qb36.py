'''Offline ManSea007 scene and QB36 checks. Only the check response is simulated.'''
import os
from pathlib import Path
import struct
import sys
import threading
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import event_flow as ev
import qb_prompt as qb
import quest_trial as qt
import station_flow as st

DATA = HERE.parents[1] / 'data' / 'original-client'
Q = 66080
SW = dict(OF_QUEST_TRIAL=str(Q), OF_QUEST_BATTLE='instance', OF_QB_PROMPT='1',
          OF_QB36='1', OF_QUEST_ALLOW_HANDOVER='1', OF_DUTY='1', OF_SCENES_NEW='1', OF_QUEST_VARS='1')


def flow(seq=None, territory=128, done=(66225,), level=14):
    plans = ev.QuestPlans.load(DATA / 'quests/playable.json')
    qt.apply(plans)
    st.apply(plans, ev.served_capabilities())
    docs = qt.scene_docs(ev.sf.SceneDocs(DATA / 'quests/scenes'))
    mirror = ev.QuestMirror()
    mirror.level, mirror.completed = level, set(done)
    if seq is not None:
        mirror.apply_entry(dict(slot=0, quest=Q, seq=seq, vars=[0,16 if seq==1 else 0,0,0,0,0]))
    return ev.EventFlow(ev.NpcTable.load(DATA / f'npcs/{territory}.json'), plans, mirror, scene_docs=docs)


def talk(f, site):
    r = f.on_talk((1 << 32) | site, Q)
    assert not any('flow error' in n for n in r.notes), r.notes
    return [struct.unpack_from('<H', p, 12)[0] for k, _, p in r.packets if k == 'EventPlay']


def reply(f, scene, *args):
    return f.on_scene_return(Q, scene, 0, [*args, 0, 0]).rules


def pending():
    f = flow(2,138)
    assert talk(f, 4102420) == [4]
    requests, responses = [], []
    b = SimpleNamespace(evflow=f, lock=threading.Lock(), L=lambda msg: None,
                        c=SimpleNamespace(ipc=lambda name, p, opcode: responses.append(name)),
                        link=SimpleNamespace(send=lambda **m: requests.append(m)))
    packet = struct.pack('<H2x5IQ', qb.CMD, 0, 10, 36, 1, 0, 0)
    for _ in range(2):
        assert qb.on_client_trigger(b, packet)
    check, = requests
    assert (check['op'], check['questId'], check['seq'], check['questBattleId'], check['npc'], check['instance']) == (
        'battle-check', Q, 2, 36, 1003283, 4102420)
    assert not responses
    return b, check, responses


def test():
    for gate in SW:
        with patch.dict(os.environ, {gate: '0'}):
            assert Q not in flow().plans.quests, gate
    for env in (dict(OF_QUEST_VARS_SEED="off"), dict(OF_QB_BIND='strict'), dict(OF_QB_WIRE='seq=early'), dict(OF_QB_WIRE='noenemies')):
        with patch.dict(os.environ, env):
            assert Q not in flow().plans.quests, env
    binding = st.instance_quests()[Q]
    bad = [dict(binding['enemies'][0],param='INIT_NOTAR_POP_1ST_01'), *binding['enemies'][1:]]
    for change in (dict(enemies=bad),dict(scriptAllies=[]),dict(enemies=binding['enemies'][:-1]), dict(promptSeq=1), dict(battleSeq=4),
                   dict(promptActors=[dict(id=1003282, levelRow=4102426)])):
        with patch.object(st, 'instance_quests', return_value={Q: dict(binding, **change)}):
            assert Q not in flow().plans.quests, change

    def scenes(step):
        assert not any('flow error' in n for n in step.notes), step.notes
        return [struct.unpack_from('<H', p, 12)[0] for k, _, p in step.packets if k == 'EventPlay']

    def answer(f, op, success):
        return scenes(f.on_rules(dict(type='quest-result', ctx=op['ctx'], questId=Q, op=op['op'],
                                     accepted=success, entry=None, cleared=False, updated=[])))

    for rejected in (flow(done=()), flow(level=13), flow(2), flow(3)):
        assert not talk(rejected,1673081) and not rejected.open
    for accept in (0,1):
        f = flow()
        assert talk(f,1673081) == [0]
        rules = reply(f,0,accept)
        if not accept:
            assert not rules and not f.open
            continue
        op, = rules
        assert op['op']=='accept' and answer(f,op,True)==[1]
        assert not reply(f,1) and not f.open
    f=flow(1)
    f.mirror.active[Q]['vars'][1]=0
    assert not talk(f,4102426) and not f.open
    for values in ([],[0],[1,2],[2000519],[1]):
        for success in (False,True):
            f=flow(1)
            assert talk(f,4102426)==[2]
            rules=reply(f,2,*values)
            if values!=[1]:
                assert not rules and not f.open
                continue
            op,=rules
            assert (op['op'],op['seq'],op['npc'],op['instance'],op['scene'],op['result'])==(
                'hand-over',1,1003282,4102426,2,1)
            assert op['items']==[dict(eventItemId=2000519,count=1)]
            assert answer(f,op,success)==([3] if success else [])
            if success:
                assert not reply(f,3)
            assert not f.open
    f=flow(1)
    assert talk(f,4102426)==[2]
    f.mirror.active[Q]['seq']=2
    assert not reply(f,2,1) and not f.open
    for seq in (1,2,3):
        f=flow(seq,138)
        assert not talk(f,4102426)
    for take in (0,1):
        f=flow(255)
        assert talk(f,4102426)==[11]
        assert scenes(f.on_scene_return(Q,11,0,[0,0]))==[12]
        rules=reply(f,12,take)
        if take:
            op,=rules
            assert (op['op'],op['npc'])==('complete',1003282)
        else:
            assert not rules and not f.open
    f = flow(2,138)
    f.mirror.active[Q]['vars'][0] = 1
    assert not talk(f, 4102420)
    f = flow(2,138)
    f.scene_docs.get(Q)['interactions'][:] = []
    assert not talk(f, 4102420) and not f.open
    f = flow(2,138)
    assert not talk(f, 4102426)
    assert talk(f, 4102420) == [4]
    assert not reply(f, 4, 1) and not f.open  # Yes without check
    b, check, _ = pending()
    assert not reply(b.evflow, 4, 1) and not b.evflow.open  # Yes before check answer
    for accepted, selection, changed in ((False,1,False), (True,0,False), (True,1,True), (True,1,False)):
        b, check, responses = pending()
        assert qb.on_rules(b, dict(type='quest-result', op='battle-check', ctx=check['ctx'], accepted=accepted))
        if accepted:
            assert len(responses) == 1
        if changed:
            b.evflow.mirror.active[Q]['seq'] = 4
        rules = reply(b.evflow, 4, selection)
        if accepted and selection and not changed:
            op, = rules
            assert op['op'] == 'battle-enter'
            assert all(op[k] == check[k] for k in ('questId', 'seq', 'questBattleId', 'npc', 'instance'))
        else:
            assert not rules and not b.evflow.open
    print('PASS 66080 opt-in, Limsa NPC routes, QB36 actor/sequence, precheck, decline, stale and accepted responses')


if __name__ == '__main__':
    with patch.dict(os.environ, SW, clear=True), patch.object(qb, 'TIMERS', False):
        test()
