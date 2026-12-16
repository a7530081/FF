"""Offline SubSea106 routing. No client, sockets, or player state."""
import os
import struct
from pathlib import Path
from unittest.mock import patch

import event_flow as ev
import quest_trial as qt
import station_flow as st

DATA = Path(__file__).resolve().parents[2] / 'data' / 'original-client'
Q = 65939
SW = dict.fromkeys(('OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN',
                    'OF_QUEST_EVENT_ENEMIES','OF_QUEST_ALLOW_HANDOVER'), '1')
SW['OF_QUEST_TRIAL'] = str(Q)


def flow(seq=0, zone=138, counts=None):
    plans = ev.QuestPlans.load(DATA / 'quests/playable.json')
    qt.apply(plans)
    st.apply(plans, ev.served_capabilities())
    docs = qt.scene_docs(ev.sf.SceneDocs(DATA / 'quests/scenes'))
    m = ev.QuestMirror()
    m.level, m.completed = 10, {65938}
    if seq:
        counts = {2:16, 4:1}.get(seq,0) if counts is None else counts
        m.apply_entry(dict(slot=0, quest=Q, seq=seq, vars=[0, counts, 0, 0, 0, 0]))
    return ev.EventFlow(ev.NpcTable.load(DATA / ('npcs/%d.json' % zone)), plans, m, scene_docs=docs)


def talk(f, site):
    return f.on_talk((1 << 32) | site, Q)


def scenes(step):
    assert not any('flow error' in n for n in step.notes), step.notes
    return [struct.unpack_from('<H', p, 12)[0] for k, _, p in step.packets if k == 'EventPlay']


def ret(f, scene, *values, status=0):
    return f.on_scene_return(Q, scene, status, [*values, 0, 0])


def answer(f, op, accepted):
    return f.on_rules(dict(type='quest-result', ctx=op['ctx'], questId=Q, op=op['op'],
                           accepted=accepted, entry=None, cleared=False, updated=[]))


def test():
    for key in SW:
        with patch.dict(os.environ, {key:'0'}):
            f = flow()
            assert not ev._available(f.plans, f.mirror, Q), key
    f = flow()
    assert ev._available(f.plans, f.mirror, Q)
    f.mirror.active[65940] = dict(seq=1)
    assert not ev._available(f.plans, f.mirror, Q) and not scenes(talk(f,4137926))
    f.mirror.active.clear()
    f.mirror.completed.add(65940)
    assert ev._available(f.plans, f.mirror, Q)
    assert scenes(talk(f,4137926)) == [0]
    assert ret(f,0,1).rules[0]['op'] == 'accept'
    for seq, zone, site, scene in [(1,138,3921240,1),(5,138,4137926,17)]:
        f = flow(seq,zone)
        assert scenes(talk(f,site)) == [scene]
        assert ret(f,scene,1).rules[0]['op'] == 'talk'
    for choice in (0, 1, 2661, 2662, 5824):
        f = flow(255,128)
        for values in ((0,), (1,), (1,3), (1,99999), (1,0,1)):
            assert scenes(talk(f,1673111)) == [18]
            assert not ret(f,18,*values).rules and not f.open, values
        assert scenes(talk(f,1673111)) == [18]
        result = ret(f,18,1,choice)
        assert [(m['op'],m.get('choice')) for m in result.rules] == [('complete',choice)], result.rules
    for seq, counts, site in [(2,0,3929792),(2,16,3929797),(3,0,3929792),(3,1,3929797),(4,0,3921240)]:
        f = flow(seq,counts=counts)
        step = talk(f,site)
        assert not step.rules and not scenes(step) and not f.open, step.notes
    for values, status in [((),0),((1,),0),((2000344,),0),((2000343,1),0),((2000343,),53),((2000343,),0)]:
        f = flow(2)
        start = talk(f,3929792)
        assert scenes(start) == [2], start.notes
        reply = ret(f,2,*values,status=status)
        if status or values != (2000343,):
            assert not reply.rules and not f.open
        else:
            op, = reply.rules
            assert (op['op'],op['scene'],op['seq'],op['eobj'],op['instance'],op['eventItem'],op['result']) == (
                'interact',2,2,2001260,3929792,2000343,1)
            assert not ret(f,2,*values).rules
            assert not scenes(answer(f,op,True)) and not f.open
    for accepted in (False, True):
        f = flow(3)
        click = talk(f,3929797)
        assert not scenes(click) and len(click.rules)==1, click.notes
        op, = click.rules
        assert (op['op'],op['scene'],op['seq'],op['eobj'],op['instance'],op['result']) == (
            'interact',9,3,2001261,3929797,1)
        assert not ret(f,9).rules
        assert scenes(answer(f,op,accepted)) == ([9] if accepted else [])
        if accepted:
            assert not ret(f,9).rules
        assert not f.open and not scenes(answer(f,op,True))
    for approved in (None, False, True):
        f = flow(4)
        assert scenes(talk(f,3921240)) == [11]
        step = ret(f,11,int(approved is not None))
        assert not scenes(step)
        if approved is None:
            assert not step.rules and not f.open
            continue
        op, = step.rules
        assert (op['op'],op['instance'],op['scene'],op['seq'],op['npc'],op['result']) == (
            'hand-over',3921240,11,4,1003246,1)
        assert [(i['eventItemId'],i['count']) for i in op['items']] == [(2000344,1)]
        assert scenes(answer(f,op,approved)) == ([12] if approved else [])
        if approved:
            assert not ret(f,12).rules
        assert not f.open
    print('PASS 65939 gated offer, conflict, cage selection, ignition acknowledgement, confirmed delivery and report')


def shipyard():
    # Both follow-ups are already in the normal catalog. A cancelled report must not
    # fall back to the non-reward reminder for 65948 or send a second claim.
    for qid, prev, zone, issuer, receiver, npc in (
            (65942,65939,128,1673111,3766680,1002238),
            (65948,65942,135,3766680,3767041,1002274)):
        f=flow(zone=zone)
        assert not ev._available(f.plans, f.mirror, qid)
        f.mirror.completed.add(prev)
        assert ev._available(f.plans, f.mirror, qid)
        assert scenes(f.on_talk((1<<32)|issuer,qid))==[0]
        op,=f.on_scene_return(qid,0,0,[1,0,0]).rules
        assert (op['op'],op['questId'])==('accept',qid)
        for choice in range(3):
            f=flow(zone=135)
            f.mirror.completed.add(prev)
            f.mirror.apply_entry(dict(slot=0,quest=qid,seq=255,vars=[0]*6))
            assert scenes(f.on_talk((1<<32)|receiver,qid))==[100]
            assert not f.on_scene_return(qid,100,0,[0,0,0]).rules and not f.open
            assert scenes(f.on_talk((1<<32)|receiver,qid))==[100]
            op,=f.on_scene_return(qid,100,0,[1,choice,0,0]).rules
            assert (op['op'],op['npc'],op['choice'])==('complete',npc,choice)
            assert not f.on_scene_return(qid,100,0,[1,choice,0,0]).rules
    print('PASS 65942 and 65948 offers, cancel, reopen, three options and one claim')


if __name__ == '__main__':
    with patch.dict(os.environ, SW, clear=True):
        test()
        shipyard()
