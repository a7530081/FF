'''Offline SubSea057 scene and QB29 checks. Only the check response is simulated.'''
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
Q = 66005
SW = dict(OF_QUEST_TRIAL=str(Q), OF_QUEST_BATTLE='instance', OF_QB_PROMPT='1',
          OF_DUTY='1', OF_SCENES_NEW='1', OF_QUEST_VARS='1')


def flow(seq=None, territory=134, done=(66004,), level=9):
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
    f = flow(4)
    assert talk(f, 3949674) == [19]
    requests, responses = [], []
    b = SimpleNamespace(evflow=f, lock=threading.Lock(), L=lambda msg: None,
                        c=SimpleNamespace(ipc=lambda name, p, opcode: responses.append(name)),
                        link=SimpleNamespace(send=lambda **m: requests.append(m)))
    packet = struct.pack('<H2x5IQ', qb.CMD, 0, 10, 29, 1, 0, 0)
    for _ in range(2):
        assert qb.on_client_trigger(b, packet)
    check, = requests
    assert (check['op'], check['questId'], check['seq'], check['questBattleId'], check['npc'], check['instance']) == (
        'battle-check', Q, 4, 29, 1002647, 3949674)
    assert not responses
    return b, check, responses


def test():
    for gate in SW:
        with patch.dict(os.environ, {gate: '0'}):
            assert Q not in flow().plans.quests, gate
    for env in (dict(OF_QB_BIND='strict'), dict(OF_QB_WIRE='seq=early'), dict(OF_QB_WIRE='noenemies')):
        with patch.dict(os.environ, env):
            assert Q not in flow().plans.quests, env
    assert not talk(flow(done=()), 3906890)
    assert not talk(flow(level=8), 3906890)
    f = flow()
    assert talk(f, 3906890) == [0]
    assert reply(f, 0, 1)[0]['op'] == 'accept'
    for seq, zone, site, actor, scene in ((1,134,3925183,1002633,2), (2,134,3949672,1002645,3),
            (3,134,3949673,1002646,11), (6,134,3906890,1002626,27),
            (7,134,3906890,1002626,29), (255,128,1673081,1000972,30)):
        f = flow(seq, zone)
        assert talk(f, site) == [scene], seq
        op, = reply(f, scene, 1)
        assert (op['npc'], op['op']) == (actor, 'complete' if seq == 255 else 'talk')
        if seq != 255:
            assert op['seq'] == seq
    for seq, site in ((3,3949676), (3,3949674), (4,3949676), (4,3949673), (5,3949674), (6,3949674)):
        f = flow(seq)
        assert not talk(f, site) and not f.open, (seq, site)
    f = flow(4)
    f.scene_docs.get(Q)['interactions'][:] = []
    assert not talk(f, 3949674) and not f.open
    f = flow(4)
    assert talk(f, 3949674) == [19]
    assert not reply(f, 19, 1) and not f.open  # Yes without check
    b, check, _ = pending()
    assert not reply(b.evflow, 19, 1) and not b.evflow.open  # Yes before check answer
    for accepted, selection, changed in ((False,1,False), (True,0,False), (True,1,True), (True,1,False)):
        b, check, responses = pending()
        assert qb.on_rules(b, dict(type='quest-result', op='battle-check', ctx=check['ctx'], questId=Q, accepted=accepted))
        if accepted:
            assert len(responses) == 1
        if changed:
            b.evflow.mirror.active[Q]['seq'] = 5
        rules = reply(b.evflow, 19, selection)
        if accepted and selection and not changed:
            op, = rules
            assert op['op'] == 'battle-enter'
            assert all(op[k] == check[k] for k in ('questId', 'seq', 'questBattleId', 'npc', 'instance'))
        else:
            assert not rules and not b.evflow.open
    print('PASS 66005 opt-in, Limsa NPC routes, QB29 actor/sequence, precheck, decline, stale and accepted responses')


if __name__ == '__main__':
    with patch.dict(os.environ, SW, clear=True), patch.object(qb, 'TIMERS', False):
        test()
