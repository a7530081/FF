'''Offline SubSea117 scene and QB24 checks. Only the check response is simulated.'''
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
Q = 65950
SW = dict(OF_QUEST_TRIAL=str(Q), OF_QUEST_BATTLE='instance', OF_QB_PROMPT='1',
          OF_QB24='1', OF_DUTY='1', OF_SCENES_NEW='1', OF_QUEST_VARS='1')


def flow(seq=None, territory=135, done=(65949,), level=14):
    plans = ev.QuestPlans.load(DATA / 'quests/playable.json')
    qt.apply(plans)
    st.apply(plans, ev.served_capabilities())
    docs = qt.scene_docs(ev.sf.SceneDocs(DATA / 'quests/scenes'))
    mirror = ev.QuestMirror()
    mirror.level, mirror.completed = level, set(done)
    if seq is not None:
        mirror.apply_entry(dict(slot=0, quest=Q, seq=seq, vars=[0] * 6))
    return ev.EventFlow(ev.NpcTable.load(DATA / f'npcs/{territory}.json'), plans, mirror, scene_docs=docs)


def talk(f, site):
    r = f.on_talk((1 << 32) | site, Q)
    assert not any('flow error' in n for n in r.notes), r.notes
    return [struct.unpack_from('<H', p, 12)[0] for k, _, p in r.packets if k == 'EventPlay']


def reply(f, scene, *args):
    return f.on_scene_return(Q, scene, 0, [*args, 0, 0]).rules


def pending():
    f = flow(3)
    assert talk(f, 3766655) == [4]
    requests, responses = [], []
    b = SimpleNamespace(evflow=f, lock=threading.Lock(), L=lambda msg: None,
                        c=SimpleNamespace(ipc=lambda name, p, opcode: responses.append(name)),
                        link=SimpleNamespace(send=lambda **m: requests.append(m)))
    packet = struct.pack('<H2x5IQ', qb.CMD, 0, 10, 24, 1, 0, 0)
    for _ in range(2):
        assert qb.on_client_trigger(b, packet)
    check, = requests
    assert (check['op'], check['questId'], check['seq'], check['questBattleId'], check['npc'], check['instance']) == (
        'battle-check', Q, 3, 24, 1002237, 3766655)
    assert not responses
    return b, check, responses


def test():
    for gate in SW:
        with patch.dict(os.environ, {gate: '0'}):
            assert Q not in flow().plans.quests, gate
    for env in (dict(OF_QB_BIND='strict'), dict(OF_QB_WIRE='seq=early'), dict(OF_QB_WIRE='noenemies')):
        with patch.dict(os.environ, env):
            assert Q not in flow().plans.quests, env
    binding = st.instance_quests()[Q]
    for change in (dict(enemies=binding['enemies'][:-1]), dict(promptSeq=2), dict(battleSeq=4),
                   dict(promptActors=[dict(id=1002651, levelRow=3961746)])):
        with patch.object(st, 'instance_quests', return_value={Q: dict(binding, **change)}):
            assert Q not in flow().plans.quests, change
    for rejected in (flow(done=()), flow(level=13), flow(254), flow(2), flow(4)):
        assert not talk(rejected, 3766655) and not rejected.open
    f = flow()
    assert talk(f, 3766655) == [0]
    assert reply(f, 0, 1)[0]['op'] == 'accept'
    guards = [(3765383,1002229,1,0,1), (3766692,1002240,2,1,16)]
    for order in (guards, guards[::-1]):
        counters = [0] * 6
        for site, actor, scene, byte, value in order:
            f = flow(1)
            f.mirror.active[Q]['vars'] = counters[:]
            assert not talk(f, 3961746)
            assert talk(f, site) == [scene]
            op, = reply(f, scene, 1)
            assert (op['npc'], op['op']) == (actor, 'talk')
            counters[byte] = value
            f = flow(1)
            f.mirror.active[Q]['vars'] = counters[:]
            assert not talk(f, site) and not f.open
    for seq, site, actor, scene in ((2,3961746,1002651,3), (4,3766680,1002238,7), (255,3766655,1002237,8)):
        f = flow(seq)
        assert talk(f, site) == [scene], seq
        op, = reply(f, scene, 1)
        assert (op['npc'], op['op']) == (actor, 'complete' if seq == 255 else 'talk')
    f = flow(3)
    f.mirror.active[Q]['vars'][0] = 1
    assert not talk(f, 3766655)
    f = flow(3)
    f.scene_docs.get(Q)['interactions'][:] = []
    assert not talk(f, 3766655) and not f.open
    f = flow(3)
    assert not talk(f, 3961746)
    assert talk(f, 3766655) == [4]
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
    with patch.dict(os.environ,OF_QUEST_ALLOW_HANDOVER='1',OF_QUEST_REPORT_TRADE='1'):
        for q,scene in ((66225,2),(66226,4)):
            def report():
                f=flow(territory=128,done=(65950,66080))
                f.mirror.apply_entry(dict(slot=0,quest=q,seq=255,vars=[0]*6,reportTradeConfirmed=1000972))
                return f
            def opened(f):
                return [struct.unpack_from('<H',p,12)[0] for k,_,p in f.on_talk((1<<32)|1673081,q).packets if k=='EventPlay']
            f=report()
            assert opened(f)==[scene+1],q
            assert not f.on_scene_return(q,scene+1,0,[0,0,0]).rules and not f.open
            f=report()
            assert opened(f)==[scene+1]
            op,=f.on_scene_return(q,scene+1,0,[1,0,0]).rules
            assert (op['op'],op['npc'])==('complete',1000972)
    print('PASS 66225 and 66226 confirmed handovers reopen only the reward')
    print('PASS 65950 opt-in, Limsa NPC routes, QB24 actor/sequence, precheck, decline, stale and accepted responses')


if __name__ == '__main__':
    with patch.dict(os.environ, SW, clear=True), patch.object(qb, 'TIMERS', False):
        test()
