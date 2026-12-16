"""Offline SubSea118 frontend. The host alone decides trigger, death and part receipt."""
import os
import struct
from itertools import permutations
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import event_flow as ev
import quest_trial as qt
import station_flow as st

DATA = Path(__file__).resolve().parents[2] / 'data' / 'original-client'
Q = 65951
SW = dict.fromkeys(('OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN',
                    'OF_QUEST_EVENT_ENEMIES','OF_QUEST_ALLOW_HANDOVER','OF_QUEST_SHIP_PARTS'), '1')
SW['OF_QUEST_TRIAL'] = str(Q)
# Base, layout, announcement and (todo, inventory) nibbles. The canvas shares one nibble.
PARTS = ((2000769,3781818,3,('UI8AL','UI8CH')),
         (2000770,3781824,9,('UI8BH','UI8CL')),
         (2000771,3781825,15,('UI8BL',)))
TRADE = ('UI8BH','UI8BL','UI8CH')


def entry(seq, counters=()):
    variables = [0]*6
    for name in counters:
        variables[ord(name[3])-ord('A')] |= 16 if name[4]=='H' else 1
    return dict(slot=0, quest=Q, seq=seq, vars=variables, counters=dict.fromkeys(counters,1))


def flow(seq=0, counters=()):
    plans = ev.QuestPlans.load(DATA / 'quests/playable.json')
    qt.apply(plans)
    st.apply(plans, ev.served_capabilities())
    docs = qt.scene_docs(ev.sf.SceneDocs(DATA / 'quests/scenes'))
    m = ev.QuestMirror()
    m.level, m.completed = 10, {65948}
    if seq:
        m.apply_entry(entry(seq,counters))
    return ev.EventFlow(ev.NpcTable.load(DATA / 'npcs/135.json'), plans, m, scene_docs=docs)


def talk(f, site):
    return f.on_talk((1 << 32) | site, Q)


def scenes(step):
    assert not any('flow error' in n for n in step.notes), step.notes
    return [struct.unpack_from('<H', p, 12)[0] for k, _, p in step.packets if k == 'EventPlay']


def ret(f, scene, *values, status=0):
    return f.on_scene_return(Q, scene, status, [*values, 0, 0])


def answer(f, op, accepted, update=None):
    return f.on_rules(dict(type='quest-result', ctx=op['ctx'], questId=Q, op=op['op'],
                           accepted=accepted, entry=update, slot=0 if accepted else -1, cleared=False, updated=[]))


def interact(f, base, site):
    first = talk(f,site)
    assert not scenes(first) and len(first.rules)==1, first.notes
    op, = first.rules
    assert (op['op'],op['questId'],op['seq'],op['eobj'],op['instance']) == ('interact',Q,2,base,site)
    assert not op.get('eventItem')
    return op


def test():
    for key in SW:
        with patch.dict(os.environ,{key:'0'}):
            f = flow()
            assert not (f.plans.get(Q) or {}).get('trial',{}).get('shipParts'), key
    f = flow()
    assert ev._available(f.plans,f.mirror,Q)
    assert scenes(talk(f,3767041)) == [0]
    assert ret(f,0,1).rules[0]['op']=='accept'
    f = flow(1)
    assert scenes(talk(f,3781814))==[1]
    assert ret(f,1).rules[0]['op']=='talk'
    f = flow(2)
    assert scenes(talk(f,3781814)) == [20] and not ret(f,20).rules
    assert not scenes(answer(f,interact(f,2000769,3781818),True)) and not f.open
    # Re-entering the map must not re-spawn the wheel after it has been collected.
    f = flow(2,PARTS[0][3])
    front = SimpleNamespace(evflow=f, in_world=True, zoning=False, a=SimpleNamespace(territory=135),
                            free=[1,2,3], next_id=0x40000001, c=SimpleNamespace(ipc=lambda *a,**kw:None),
                            L=lambda _:None)
    assert st.spawn_objects(front)==2
    assert {site for kind,site in f.table.entity_of if kind=='eobj'} == {3781824,3781825}
    assert st.spawn_objects(front)==0
    for order in permutations(PARTS):
        f = flow(2)
        counters = []
        for idx,(base,site,scene,flags) in enumerate(order):
            op = interact(f,base,site)
            assert scenes(answer(f,op,True,entry(2,counters)))==[scene]
            assert not ret(f,scene,1).rules and not f.open
            assert not scenes(answer(f,op,True)) and not f.open
            # Before the matching defeat, the second click is refused by the host.
            assert not scenes(answer(f,interact(f,base,site),False)) and not f.open
            op = interact(f,base,site)
            counters.extend(flags)
            e = entry(3,TRADE) if idx==2 else entry(2,counters)
            assert not scenes(answer(f,op,True,e)) and not f.open
            duplicate = talk(f,site)
            assert not scenes(duplicate) and not duplicate.rules and not f.open
        assert f.mirror.active[Q]['seq']==3
    f = flow(2)
    f.scene_docs.get(Q)['interactions'][:] = []
    bad = talk(f,3781818)
    assert not scenes(bad) and not bad.rules and not f.open
    f = flow(3,TRADE[:-1])
    assert not scenes(talk(f,3781814)) and not f.open
    f = flow(3,TRADE)
    for approved in (None,False,True):
        assert scenes(talk(f,3781814))==[21]
        s = ret(f,21,int(approved is not None))
        assert not scenes(s)
        if approved is None:
            assert not s.rules and not f.open
            continue
        op, = s.rules
        assert (op['op'],op['seq'],op['npc'],op['instance'],op['scene'],op['result']) == (
            'hand-over',3,1002456,3781814,21,1)
        assert [(i['eventItemId'],i['count']) for i in op['items']] == [(2000222,1),(2000223,1),(2000224,1)]
        if approved:
            receipt = dict(type='quest-result', ctx=op['ctx'], questId=Q, op='hand-over', slot=0,
                           accepted=True, entry=entry(255), cleared=False, updated=[])
            for change in (dict(ctx=op['ctx']-1),dict(op='talk'),dict(accepted=1),dict(slot=2),
                           dict(entry=entry(3,TRADE)),dict(entry=entry(255,TRADE)),
                           dict(entry=dict(entry(255),slot=2)),dict(cleared=True)):
                ignored=f.on_rules(dict(receipt,**change))
                assert not scenes(ignored) and not ignored.rules and f.open, change
                assert f.mirror.active[Q]['seq']==3 and f.mirror.active[Q]['vars'][1:3]==[17,16], change
        assert scenes(answer(f,op,approved,entry(255) if approved else None)) == ([22] if approved else [])
        if approved:
            assert not ret(f,22).rules
            assert not scenes(f.on_rules(dict(receipt,entry=entry(3,TRADE))))
            assert f.mirror.active[Q]['seq']==255
        assert not f.open
    f = flow(255)
    assert scenes(talk(f,3766680))==[24]
    assert ret(f,24,1).rules[0]['op']=='complete'
    with patch.dict(os.environ, {'OF_QUEST_TRIAL':'65951,65949'}):
        f = flow()
        f.mirror.completed.add(Q)
        f.mirror.apply_entry(dict(slot=0,quest=65949,seq=255,vars=[0]*6))
        for values in ((0,), (1,), (1,4), (1,99999), (1,0,1)):
            assert scenes(f.on_talk((1<<32)|3766655,65949)) == [12]
            assert not f.on_scene_return(65949,12,0,[*values,0,0]).rules and not f.open
        for pick in (0,1,2,3,1753,2146,9186,5824):
            f = flow()
            f.mirror.completed.add(Q)
            f.mirror.apply_entry(dict(slot=0,quest=65949,seq=255,vars=[0]*6))
            assert scenes(f.on_talk((1<<32)|3766655,65949)) == [12]
            result=f.on_scene_return(65949,12,0,[1,pick,0,0])
            assert [(m['op'],m['choice']) for m in result.rules]==[('complete',pick)], result.rules
            assert not f.on_scene_return(65949,12,0,[1,pick,0,0]).rules
    print('PASS 65949 cancel, missing or invalid choice, explicit indices and item IDs')
    print('PASS 65951 trial gates, three ambushes and pickups in six orders, retry, duplicate, all-part trade and report')


if __name__ == '__main__':
    with patch.dict(os.environ, SW, clear=True):
        test()
