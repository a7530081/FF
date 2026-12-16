"""Offline 66156 route and overlapping burial objects. No client or saved character."""
import os
import struct
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import event_flow as ev
import quest_trial as qt
import station_flow as st

Q=66156
DATA=Path(__file__).resolve().parents[2]/'data/original-client'
SW=dict.fromkeys(('OF_SCENES_NEW','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN','OF_QUEST_VARS'),'1')
SW['OF_QUEST_TRIAL']=str(Q)


def entry(seq,held=None):
    return dict(quest=Q,slot=0,seq=seq,vars=[0,16*(int(seq==2) if held is None else held),0,0,0,0])


def flow(seq=0,held=None):
    plans=ev.QuestPlans.load(DATA/'quests/playable.json')
    qt.apply(plans)
    st.apply(plans,ev.served_capabilities())
    m=ev.QuestMirror()
    m.level,m.completed=18,{66155}
    if seq:
        m.apply_entry(entry(seq,held))
    return ev.EventFlow(ev.NpcTable.load(DATA/'npcs/145.json'),plans,m,
                        scene_docs=qt.scene_docs(ev.sf.SceneDocs(DATA/'quests/scenes')))


def talk(f,site):
    return f.on_talk((1<<32)|site,Q)


def scenes(step):
    assert not any('flow error' in n for n in step.notes),step.notes
    return [struct.unpack_from('<H',p,12)[0] for k,_,p in step.packets if k=='EventPlay']


def ret(f,scene,*args,status=0):
    return f.on_scene_return(Q,scene,status,[*args,0,0])


def test():
    for q,scene,options in ((66156,16,(3039,27666,5825)),):
        for index,item in enumerate(options):
            for pick in (index,item):
                f=flow(255)
                assert scenes(f.on_talk((1<<32)|3967311,q))==[scene]
                op,=f.on_scene_return(q,scene,0,[1,pick,0,0]).rules
                assert (op['op'],op['choice'])==('complete',index),(q,pick,op)
                assert not f.on_scene_return(q,scene,0,[1,pick,0,0]).rules
        for bad in ([1],[0,0],[1,3],[1,-1],[1,99999],[1,True],[1,0,1]):
            f=flow(255)
            assert scenes(f.on_talk((1<<32)|3967311,q))==[scene]
            assert not f.on_scene_return(q,scene,0,[*bad,0,0]).rules and not f.open,(q,bad)
            assert f.mirror.active[q]['seq']==255
    for key in [*SW,'OF_QUEST_VARS_SEED']:
        with patch.dict(os.environ,{key:'off'}):
            assert not ev._available(flow().plans,flow().mirror,Q),key
    f=flow()
    assert ev._available(f.plans,f.mirror,Q)
    f.mirror.completed.clear()
    assert not scenes(talk(f,3967311))
    for seq,site,scene,op,values in [
        (0,3967311,0,'accept',[1]),(1,4175947,1,'talk',[]),
        (2,4101645,2,'interact',[2000517]),(3,4101646,5,'interact',[]),
        (4,4175947,9,'talk',[]),(5,4101683,12,'talk',[]),(255,3967311,16,'complete',[1,0])]:
        f=flow(seq)
        start=talk(f,site)
        assert scenes(start)==[scene],(seq,start.notes)
        assert not ret(f,scene,*values,status=53).rules and not f.open
        assert scenes(talk(f,site))==[scene]
        result=ret(f,scene,*values)
        assert len(result.rules)==1,(seq,result.notes,result.rules)
        msg=result.rules[0]
        assert (msg['op'],msg['instance'],msg['seq'],msg['scene'])==(op,site,seq,scene),msg
        if seq in (2,3):
            assert msg['result']==1 and msg.get('eventItem')==(2000517 if seq==2 else None)
            receipt=dict(type='quest-result',op=op,questId=Q,ctx=msg['ctx'],accepted=True,slot=0,entry=entry(seq+1))
            for bad in (dict(ctx=msg['ctx']+1),dict(op='talk'),dict(accepted=1),dict(slot=1),
                        dict(entry=entry(seq+2)),dict(entry=entry(seq+1,1)),dict(completeFlag=True)):
                ignored=f.on_rules(dict(receipt,**bad))
                assert not ignored.packets and not ignored.rules and f.open and f.mirror.active[Q]['seq']==seq,bad
            f.on_rules(receipt)
            assert f.mirror.active[Q]['seq']==seq+1
            assert not f.on_rules(dict(receipt,entry=entry(seq))).packets
            assert f.mirror.active[Q]['seq']==seq+1
        if seq==255:
            assert msg['choice']==0
        assert not ret(f,scene,*values).rules
    for seq,site,scene in [(2,4175947,4),(5,4175947,13),(255,4175947,17),(255,4101683,18)]:
        f=flow(seq)
        assert scenes(talk(f,site))==[scene],scene
        assert not ret(f,scene).rules
    for seq,site in [(2,4101646),(3,4101645),(4,4101646),(1,4101645)]:
        f=flow(seq)
        wrong=talk(f,site)
        assert not scenes(wrong) and not wrong.rules
    for seq,site,scene,values in [(0,3967311,0,[0]),(2,4101645,2,[]),(2,4101645,2,[1]),
                                  (2,4101645,2,[2000518]),(3,4101646,5,[0]),
                                  (255,3967311,16,[0]),(255,3967311,16,[1])]:
        f=flow(seq)
        assert scenes(talk(f,site))==[scene]
        assert not ret(f,scene,*values).rules and not f.open
    for seq,site,held in [(2,4101645,0),(3,4101646,1)]:
        assert not scenes(talk(flow(seq,held),site))
    f=flow(2)
    sent=[]
    def send(name,p,**kw):
        sent.append((name,kw['src']))
    b=SimpleNamespace(evflow=f,free=[8],next_id=50001,a=SimpleNamespace(territory=145),in_world=True,
                      zoning=False,c=SimpleNamespace(ipc=send),send=send,L=print)
    assert st.spawn_objects(b)==1 and st.spawn_objects(b)==0
    assert scenes(f.on_talk(50001,Q))==[2]
    f.mirror.apply_entry(entry(3))
    assert not ret(f,2,2000517).rules
    assert st.spawn_objects(b)==1 and st.spawn_objects(b)==0
    assert 50001 not in f.table.spawned and ('eobj',4101645) not in f.table.entity_of
    assert not scenes(f.on_talk(50001,Q))
    assert scenes(f.on_talk(50002,Q))==[5]
    assert ret(f,5).rules[0]['instance']==4101646
    f.mirror.apply_entry(entry(4))
    assert st.spawn_objects(b)==0 and st.spawn_objects(b)==0 and b.free==[8]
    assert sent==[('ObjectSpawn',50001),('DeleteActor',50001),('ObjectSpawn',50002),('DeleteActor',50002)],sent
    print('PASS 66156 offer, item, sequential objects, stale target, cleanup, NPC reminders and reward retry')


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        test()
