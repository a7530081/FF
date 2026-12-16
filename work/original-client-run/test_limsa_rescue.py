"""Offline, in-memory SubSea054 routing checks. No game, network, saves or live state."""
import os
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import struct

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import event_flow as ev
import station_flow as st
import quest_trial as qt

DATA = HERE.parents[1] / 'data' / 'original-client'
Q = 66002
SW = dict.fromkeys(('OF_SCENES_NEW', 'OF_QUEST_VARS', 'OF_QUEST_EMOTE', 'OF_QUEST_EOBJ', 'OF_QUEST_EOBJ_SPAWN',
                    'OF_QUEST_ALLOW_HANDOVER', 'OF_QUEST_REPORT_TRADE'), '1')
SW['OF_QUEST_TRIAL'] = str(Q)


def flow(seq=None):
    plans = ev.QuestPlans.load(DATA / 'quests/playable.json')
    qt.apply(plans)
    st.apply(plans, ev.served_capabilities())
    docs = qt.scene_docs(ev.sf.SceneDocs(DATA / 'quests/scenes'))
    m = ev.QuestMirror()
    m.level, m.completed = 5, {66001}
    if seq is not None:
        m.apply_entry(dict(slot=0, quest=Q, seq=seq, vars=[0] * 6))
    return ev.EventFlow(ev.NpcTable.load(DATA / 'npcs/134.json'), plans, m, scene_docs=docs)


def talk(f, site):
    return f.on_talk((1 << 32) | site, Q)


def scenes(step):
    assert not any('flow error' in n for n in step.notes), step.notes
    return [struct.unpack_from('<H', p, 12)[0] for k, _, p in step.packets if k == 'EventPlay']


def ret(f, scene, *values):
    return f.on_scene_return(Q, scene, 0, [*values, 0, 0])


def answer(f, op, accepted):
    return f.on_rules(dict(type='quest-result', ctx=op['ctx'], questId=Q, op=op['op'],
                           accepted=accepted, entry=None, cleared=False, updated=[]))


def test():
    for gate in SW:
        with patch.dict(os.environ, {gate: '' if gate == 'OF_QUEST_TRIAL' else '0'}):
            f = flow()
            assert not ev._available(f.plans, f.mirror, Q), gate
    f = flow()
    assert ev._available(f.plans, f.mirror, Q)
    assert not scenes(talk(f, 3929260))
    assert scenes(talk(f, 3906890)) == [0]
    assert ret(f, 0, 1).rules[0]['op'] == 'accept'
    f = flow(1)
    assert scenes(talk(f, 3929260)) == [1]
    assert not ret(f, 1).rules
    front = SimpleNamespace(evflow=f, rules_id=lambda _: None, L=lambda _: None)
    assert st.emote_target(front, (1 << 32) | 3929260) == '1002640'
    assert st.emote_target(front, 0) is None
    for idx, scene in enumerate((8, 11, 14)):
        f = flow(2)
        assert not scenes(talk(f, 3929264))
        assert not scenes(talk(f, 3929260))
        assert scenes(talk(f, 3929261 + idx)) == [scene]
        op, = ret(f, scene).rules
        assert (op['op'], op['npc'], op['seq']) == ('talk', 1002641 + idx, 2)
        assert not scenes(answer(f, op, False)) and not f.open
    f = flow(2)
    f.scene_docs.get(Q)['interactions'][:] = []
    assert not scenes(talk(f, 3929262)) and not f.open
    f = flow(3)
    assert scenes(talk(f, 3929260)) == [24]
    assert ret(f, 24).rules[0]['op'] == 'talk'
    f = flow(4)
    assert not scenes(talk(f, 3929261))
    assert scenes(talk(f, 3929264)) == [31]
    op, = ret(f, 31).rules
    assert (op['op'], op['eobj'], op['instance'], op['seq']) == ('interact', 2001279, 3929264, 4)
    for seq, site, scene, item in ((5, 3907928, 33, 2000356), (255, 3906890, 36, 2000357)):
        for accepted in (None, False, True):
            f = flow(seq)
            assert scenes(talk(f, site)) == [scene]
            result = ret(f, scene, int(accepted is not None))
            assert not scenes(result)
            if accepted is None:
                assert not result.rules and not f.open
                continue
            op, = result.rules
            assert op['op'] == 'hand-over' and op['seq'] == seq
            assert [(x['eventItemId'], x.get('count', 1)) for x in op['items']] == [(item, 1)]
            follow = answer(f, op, accepted)
            if not accepted:
                assert not scenes(follow) and not f.open
                continue
            assert scenes(follow) == [scene + 1]
            end = ret(f, scene + 1, 1, 0)
            if seq == 255:
                assert [r['op'] for r in end.rules] == ['complete']
            else:
                assert not end.rules and not f.open
        f = flow(seq)
        assert scenes(talk(f, site)) == [scene]
        echoed, = ret(f, scene, 1, item, 1, 0).rules
        assert echoed['raw'] == [1,item,1,0] and echoed['items'][0]['count'] == 1
    print('PASS 66002 trial gates, emote target, three rescues, sack, two distinct trades, cancellation and refusal')


if __name__ == '__main__':
    with patch.dict(os.environ, SW):
        test()
