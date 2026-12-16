"""Offline camp quest trials. Only static data and synthetic mirrors."""
import os
import struct
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from threading import RLock

import event_flow as ev
import quest_trial as qt
import station_flow as st
import range_flow as rg

DATA=Path(__file__).resolve().parents[2]/'data/original-client'
SW=dict.fromkeys(('OF_SCENES_NEW','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN','OF_QUEST_VARS',
                  'OF_QUEST_RANGE','OF_QUEST_RANGE_FALLBACK','OF_QUEST_EVENT_ENEMIES',
                  'OF_QUEST_ALLOW_HANDOVER','OF_QUEST_TRADE_MULTI'),'1')
SW['OF_QUEST_TRIAL']='66157,66158'


def entry(q,seq,counter=None):
    if counter is None:
        counter=2 if (q,seq)==(66157,2) else 16 if q==66158 and seq in (3,4) else 0
    return dict(quest=q,slot=0,seq=seq,vars=[0,counter,0,0,0,0])


def flow(q,seq=0,counter=None):
    plans=ev.QuestPlans.load(DATA/'quests/playable.json')
    qt.apply(plans)
    st.apply(plans,ev.served_capabilities())
    m=ev.QuestMirror()
    m.level,m.completed=20,{q-1}
    if seq:
        m.apply_entry(entry(q,seq,counter))
    return ev.EventFlow(ev.NpcTable.load(DATA/'npcs/145.json'),plans,m,
                        scene_docs=qt.scene_docs(ev.sf.SceneDocs(DATA/'quests/scenes')))


def scenes(step):
    assert not any('flow error' in n for n in step.notes),step.notes
    return [struct.unpack_from('<H',p,12)[0] for k,_,p in step.packets if k=='EventPlay']


def test():
    for q,scene,options in ((66157,17,(3332,3334,5824)),(66158,17,(3784,3788,5825))):
        for index,item in enumerate(options):
            for pick in (index,item):
                f=flow(q,255)
                assert scenes(f.on_talk((1<<32)|3967311,q))==[scene]
                op,=f.on_scene_return(q,scene,0,[1,pick,0,0]).rules
                assert (op['op'],op['choice'])==('complete',index),(q,pick,op)
                assert not f.on_scene_return(q,scene,0,[1,pick,0,0]).rules
        for bad in ([1],[0,0],[1,3],[1,-1],[1,99999],[1,True],[1,0,1]):
            f=flow(q,255)
            assert scenes(f.on_talk((1<<32)|3967311,q))==[scene]
            assert not f.on_scene_return(q,scene,0,[*bad,0,0]).rules and not f.open,(q,bad)
            assert f.mirror.active[q]['seq']==255
    for q in (66157,66158):
        for key in [*SW,'OF_QUEST_VARS_SEED']:
            if key in ('OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN','OF_QUEST_ALLOW_HANDOVER','OF_QUEST_TRADE_MULTI') and q==66157:
                continue
            if key in ('OF_QUEST_RANGE','OF_QUEST_RANGE_FALLBACK','OF_QUEST_EVENT_ENEMIES') and q==66158:
                continue
            with patch.dict(os.environ,{key:'off'}):
                f=flow(q)
                assert not ev._available(f.plans,f.mirror,q),(key,q)
        f=flow(q)
        assert ev._available(f.plans,f.mirror,q),q
        f.mirror.completed.clear()
        assert not scenes(f.on_talk((1<<32)|3967311,q))
    for q,seq,site,scene,op,args in [
        (66157,0,3967311,0,'accept',[1]),(66157,1,4102003,2,'talk',[]),
        (66157,2,4102002,9,'talk',[]),(66157,255,3967311,17,'complete',[1,0]),
        (66158,0,3967311,0,'accept',[1]),(66158,1,4102113,1,'talk',[]),
        (66158,2,3975264,2,'interact',[]),(66158,3,4102113,6,'hand-over',[1]),
        (66158,4,4102116,8,'hand-over',[1]),(66158,5,4102115,13,'talk',[]),
        (66158,255,3967311,17,'complete',[1,0])]:
        f=flow(q,seq)
        start=f.on_talk((1<<32)|site,q)
        assert scenes(start)==[scene],(q,seq,start.notes)
        assert not f.on_scene_return(q,scene,53,[*args,0,0]).rules and not f.open
        assert scenes(f.on_talk((1<<32)|site,q))==[scene]
        result=f.on_scene_return(q,scene,0,[*args,0,0])
        assert len(result.rules)==1,(q,seq,result.notes,result.rules)
        msg=result.rules[0]
        assert (msg['op'],msg['questId'],msg['instance'],msg['seq'],msg['scene'])==(op,q,site,seq,scene),msg
        if op=='interact':
            assert msg['result']==1 and msg.get('eventItem') is None
        if op=='hand-over':
            assert msg['items']==[dict(eventItemId=2000390,count=1)] and msg['raw']==[1]
        if seq==255:
            assert msg['choice']==0
        assert not f.on_scene_return(q,scene,0,[*args,0,0]).rules
        if op=='hand-over' or (q==66157 and not seq):
            assert not scenes(result)
            receipt=dict(type='quest-result',op=op,questId=q,ctx=msg['ctx'],accepted=True,slot=0,entry=entry(q,seq+1))
            if op=='hand-over':
                for bad in (dict(ctx=msg['ctx']+1),dict(op='talk'),dict(accepted=1),dict(slot=1),
                            dict(entry=entry(q,seq+2)),dict(entry=entry(q,seq+1,0 if seq==3 else 16)),
                            dict(entry=entry(66157,seq+1)),dict(cleared=True)):
                    ignored=f.on_rules(dict(receipt,**bad))
                    assert not ignored.packets and not ignored.rules and f.open and f.mirror.active[q]['seq']==seq,bad
            ack=f.on_rules(receipt)
            if op=='hand-over':
                assert f.mirror.active[q]['seq']==seq+1
                assert not f.on_rules(dict(receipt,entry=entry(q,seq))).packets
                assert f.mirror.active[q]['seq']==seq+1
            assert scenes(ack)==[scene+1],(q,seq,ack.notes)
            assert not f.on_scene_return(q,scene+1,0,[0,0]).rules and not f.open
    for seq,site,scene in [(3,4102113,6),(4,4102116,8)]:
        f=flow(66158,seq)
        assert scenes(f.on_talk((1<<32)|site,66158))==[scene]
        request=f.on_scene_return(66158,scene,0,[1,0,0]).rules[0]
        denied=f.on_rules(dict(type='quest-result',op='hand-over',questId=66158,
                               ctx=request['ctx'],accepted=False,entry=None))
        assert not scenes(denied) and not f.open and f.mirror.active[66158]['seq']==seq
        assert scenes(f.on_talk((1<<32)|site,66158))==[scene]
    for seq,site,scene,args in [(0,3967311,0,[0]),(2,3975264,2,[1]),(3,4102113,6,[0]),
                                (4,4102116,8,[1,1]),(255,3967311,17,[1])]:
        f=flow(66158,seq)
        assert scenes(f.on_talk((1<<32)|site,66158))==[scene]
        assert not f.on_scene_return(66158,scene,0,[*args,0,0]).rules and not f.open
    for seq,site,scene in [(2,4102113,5),(4,4102115,10),(5,4102116,14),(255,4102116,18)]:
        f=flow(66158,seq)
        assert scenes(f.on_talk((1<<32)|site,66158))==[scene],scene
        assert not f.on_scene_return(66158,scene,0,[0,0]).rules
    for q,seq,site,value in [(66157,2,4102002,0),(66157,2,4102002,1),(66158,3,4102113,0),
                             (66158,4,4102116,0),(66158,2,3975270,0),(66158,3,3975264,16)]:
        assert not scenes(flow(q,seq,value).on_talk((1<<32)|site,q)),(q,seq,site,value)
    sent=[]
    b=SimpleNamespace(evflow=flow(66158,2),free=[8],next_id=50001,a=SimpleNamespace(territory=145),
                      in_world=True,zoning=False,c=SimpleNamespace(ipc=lambda *args,**kw:None),
                      lock=RLock(),link=SimpleNamespace(send=lambda **kw:sent.append(kw)),L=print)
    assert st.spawn_objects(b)==1 and st.spawn_objects(b)==0
    assert scenes(b.evflow.on_talk(50001,66158))==[2]
    b.evflow.mirror.apply_entry(entry(66158,3))
    assert not b.evflow.on_scene_return(66158,2,0,[0,0]).rules
    for kills in (0,1,2):
        sent.clear()
        b.evflow=flow(66157,2,kills)
        rg.on_pos(b,(0,0,0),1)
        assert not sent
        for now in (2,3):
            rg.on_pos(b,(-420.410,-.344,-278.061),now)
        assert len(sent)==int(kills<2),(kills,sent)
        if sent:
            assert sent[0]==dict(type='quest-op',op='range',questId=66157,seq=2,levelRow=4102016,source='server-pos',ctx=0)
    print('PASS camp rescue, range, object, handovers, reminders, reward and stale returns')


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        test()
