"""Offline ManWil007 NPC routes. No room change or item credit on a declined or stale scene."""
import os
import struct
from pathlib import Path
from unittest.mock import patch

import event_flow as ev
import quest_trial as qt
import station_flow as st

DATA = Path(__file__).resolve().parents[2] / 'data' / 'original-client'
Q = 66087
SW = dict.fromkeys(('OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN','OF_ROOM_WARP','OF_QB38','OF_QUEST_ALLOW_HANDOVER',
                    'OF_QB_PROMPT','OF_DUTY','OF_SCENES_NEW','OF_QUEST_VARS'),'1')
SW.update(OF_QUEST_TRIAL=str(Q),OF_QUEST_BATTLE='instance')


def entry(seq):
    return dict(slot=0,quest=Q,seq=seq,vars=[0,16 if seq==1 else 0,0,0,0,0])


def flow(area,seq=0,done=(66164,),level=14):
    plans=ev.QuestPlans.load(DATA/'quests/playable.json')
    qt.apply(plans)
    st.apply(plans,ev.served_capabilities())
    docs=qt.scene_docs(ev.sf.SceneDocs(DATA/'quests/scenes'))
    mirror=ev.QuestMirror()
    mirror.level,mirror.completed=level,set(done)
    if seq:
        mirror.apply_entry(entry(seq))
    return ev.EventFlow(ev.NpcTable.load(DATA/f'npcs/{area}.json'),plans,mirror,scene_docs=docs)


def scenes(step):
    assert not any('flow error' in n for n in step.notes),step.notes
    return [struct.unpack_from('<H',p,12)[0] for k,_,p in step.packets if k=='EventPlay']


def talk(f,site):
    return scenes(f.on_talk((1<<32)|site,Q))


def ret(f,scene,*args,status=0):
    s=f.on_scene_return(Q,scene,status,[*args,0,0])
    scenes(s)
    return s


def answer(f,op,ok,seq=None):
    return scenes(f.on_rules(dict(type='quest-result',ctx=op['ctx'],questId=Q,op=op['op'],accepted=ok,
        entry=entry(seq) if seq and ok else None,cleared=not seq and ok,updated=[])))


def test():
    for key in SW:
        with patch.dict(os.environ,{key:'0'}):
            assert not flow(130).plans.get(Q),key
    for f in (flow(130,done=()),flow(130,level=13),flow(130,1)):
        assert not talk(f,3146810)
    for take in (0,1):
        f=flow(130)
        assert talk(f,3146810)==[0]
        ops=ret(f,0,take).rules
        assert [op['op'] for op in ops]==['accept']*take
        if take:
            assert ops[0]['npc']==1001353 and answer(f,ops[0],True,1)==[1]
            assert scenes(ret(f,1))==[2]
            assert not ret(f,2).rules
        assert not f.open
    for seq in (0,2,3):
        assert not talk(flow(131,seq),4094111)
    for seq,scene in ((1,3),(255,11)):
        for args,status,stale in (([],0,0),([0],0,0),([1,1],0,0),([1],53,0),([1],0,1),([1],0,0)):
            f=flow(131,seq)
            assert talk(f,4094111)==[scene]
            if stale:
                f.mirror.apply_entry(entry(2))
            moves=ret(f,scene,*args,status=status).rules
            expected=dict(type='command-room-entry',questId=Q,scene=scene,npc=1004005,instance=4094111)
            assert moves==[expected]*(args==[1] and not status and not stale),(args,status,stale,moves)
            assert not f.open and not ret(f,scene,1).rules
    f=flow(210,1)
    f.mirror.active[Q]['vars'][1]=0
    assert not talk(f,4094165)
    for args,stale in (([],0),([0],0),([1,2],0),([2000398],0),([1],1),([1],0)):
        for ok in (False,True):
            f=flow(210,1)
            assert talk(f,4094165)==[4]
            if stale:
                f.mirror.apply_entry(entry(2))
            ops=ret(f,4,*args).rules
            if args==[1] and not stale:
                op,=ops
                assert (op['op'],op['seq'],op['npc'],op['instance'],op['scene'],op['raw'])==('hand-over',1,1004002,4094165,4,[1])
                assert op['items']==[dict(eventItemId=2000398,count=1)]
                assert answer(f,op,ok,2)==[5]*ok
                if ok:
                    assert not ret(f,5).rules
            else:
                assert not ops
            assert not f.open
    for seq,scene in ((2,9),(255,14)):
        f=flow(210,seq)
        assert talk(f,4094165)==[scene] and not ret(f,scene,1).rules and not f.open
    for seq in (1,2,3):
        assert not talk(flow(210,seq),4094167)
    for take,stale,ok in ((0,0,0),(1,1,1),(1,0,0),(1,0,1)):
        f=flow(210,255)
        assert talk(f,4094167)==[12]
        if stale:
            f.mirror.apply_entry(entry(2))
        ops=ret(f,12,take).rules
        if take and not stale:
            op,=ops
            assert op['op']=='complete' and op['npc']==1004003
            assert answer(f,op,ok)==[13]*ok
            if ok:
                assert not ret(f,13).rules
        else:
            assert not ops
        assert not f.open
    print('PASS 66087 NPCs offer, YesNo room, handover, reminders, reward, stale and refused replies')


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        test()
