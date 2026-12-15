"""66255 offline. Four witnesses, position-only ambush and a single recovery."""
import os
from itertools import permutations
from threading import RLock
from types import SimpleNamespace
from unittest.mock import patch

import bridge_front as bf
import event_flow as ev
import range_flow as rg
import station_flow as st
from test_sastasha_quest import flow, scenes

Q=66255
HOST,CHEST,NEIGHBOUR=1146516,4268643,4289810
SW=dict.fromkeys(('OF_SUPPLY','OF_QUEST_RANGE','OF_QUEST_RANGE_FALLBACK','OF_SCENES_NEW','OF_QUEST_VARS',
                  'OF_QUEST_REPORT_TRADE','OF_QUEST_ALLOW_HANDOVER','OF_QUEST_EVENT_ENEMIES',
                  'OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN'),'1')
SW['OF_QUEST_TRIAL']=str(Q)


def entry(seq,mask=0,kills=0,started=0,paid=False):
    return dict(quest=Q,slot=0,seq=seq,vars=[mask.bit_count() if seq==1 else kills,
                16 if seq==255 and not paid else 0,0,0,0,0],
                counters=dict(supplyMask=mask,supplyStarted=started),reportTradeConfirmed=1000580 if paid else 0)


def make(seq=0,**kw):
    f=flow(152,0,[69394],21,Q)
    if seq:
        f.mirror.apply_entry(entry(seq,**kw))
    return f


def talk(f,site=HOST):
    return scenes(f.on_talk((1<<32)|site,Q))


def ret(f,scene,*args,status=0):
    return f.on_scene_return(Q,scene,status,[*args,0,0])


def ack(f,op,e,accepted=True):
    return f.on_rules(dict(type='quest-result',questId=Q,ctx=op['ctx'],op=op['op'],accepted=accepted,entry=e))


def witnesses(f,order):
    f.mirror.apply_entry(entry(1))
    mask=0
    for i in order:
        site=(1146521,2360718,1146486,2339532)[i]
        assert talk(f,site)==[i+2]
        op,=ret(f,i+2).rules
        assert (op['op'],op['instance'],op['scene'],op['seq'])==('talk',site,i+2,1)
        mask|=1<<i
        assert not scenes(ack(f,op,entry(2 if mask==15 else 1,mask)))
        assert not talk(f,site)
    assert talk(f)==[6]
    op,=ret(f,6).rules
    assert (op['op'],op['instance'],op['scene'],op['seq'])==('talk',HOST,6,2)
    assert not scenes(ack(f,op,entry(3)))


def raid():
    f=make(3)
    sent,posted,removed=[],[],[]
    b=SimpleNamespace(evflow=f,lock=RLock(),in_world=True,zoning=False,a=SimpleNamespace(territory=152),
                      free=[1,2,3],next_id=0x40000001,c=SimpleNamespace(ipc=lambda *a,**kw:None),
                      L=lambda _:None,send=lambda name,payload,src:removed.append((name,src)),
                      link=SimpleNamespace(send=lambda **kw:sent.append(kw)),_events_apply=posted.append,
                      _events_rules=lambda msg:f.on_rules(msg))
    assert st.spawn_objects(b)==1 and st.spawn_objects(b)==0
    assert ('eobj',NEIGHBOUR) not in f.table.entity_of
    aid=f.table.entity_of['eobj',CHEST]
    assert not scenes(f.on_talk(aid,Q))
    pos=next(r['centre'] for r in rg.RangeTable.load().rows if r['levelRow']==4289786 and r['questId']==Q)
    rg.on_pos(b,(0,0,0),1)
    assert not sent
    rg.on_pos(b,pos,2)
    rg.on_pos(b,pos,3)
    assert sent==[dict(type='quest-op',op='range',questId=Q,seq=3,levelRow=4289786,ctx=0,source='server-pos')],sent
    response=dict(type='quest-result',questId=Q,ctx=0,op='range',accepted=False)
    bf.BridgeConn.r_quest_result(b,response)
    assert not posted
    rg.on_pos(b,pos,4)
    assert len(sent)==2
    response.update(accepted=True,entry=entry(3,started=1))
    bf.BridgeConn.r_quest_result(b,response)
    assert len(posted)==1 and scenes(posted[0])==[7] and not ret(f,7).rules
    bf.BridgeConn.r_quest_result(b,response)
    assert len(posted)==1
    for n in range(4):
        assert scenes(f.on_talk(aid,Q))==[8]
        f.on_rules(dict(type='quest-update',entry=entry(3,kills=n+1,started=1)))
        assert not ret(f,8).rules  # even when the fourth death arrives while open
        assert not talk(f,NEIGHBOUR) and not talk(f)
    assert scenes(f.on_talk(aid,Q))==[8] and not ret(f,8,1).rules
    assert scenes(f.on_talk(aid,Q))==[8]
    op,=ret(f,8).rules
    assert (op['op'],op['seq'],op['instance'],op['eobj'],op['scene'],op['result'])==(
        'interact',3,CHEST,2001918,8,1)
    assert not ret(f,8).rules and not scenes(ack(f,op,entry(255)))
    assert st.spawn_objects(b)==0 and removed==[('DeleteActor',aid)]
    b.evflow=make(3,started=1,kills=2)
    rg.on_pos(b,pos,5)
    assert len(sent)==2 and talk(b.evflow,CHEST)==[8] and not ret(b.evflow,8).rules


def test():
    for key in [*SW,'OF_QUEST_VARS_SEED','OF_QUEST_VARS_COMPLETE']:
        with patch.dict(os.environ,{key:'first' if key=='OF_QUEST_VARS_COMPLETE' else 'off'}):
            f=make()
            assert not ev._available(f.plans,f.mirror,Q),key
    f=make()
    assert ev._available(f.plans,f.mirror,Q)
    assert talk(f)==[0] and not ret(f,0,0).rules
    assert talk(f)==[0]
    op,=ret(f,0,1).rules
    assert (op['op'],op['instance'],op['seq'],op['scene'])==('accept',HOST,0,0)
    assert scenes(ack(f,op,entry(1)))==[1] and not ret(f,1).rules
    assert not talk(make(1,mask=2),2360718)
    for order in permutations(range(4)):
        witnesses(f,order)
    raid()
    f=make(255)
    assert talk(f)==[12] and not ret(f,12,1,status=53).rules
    assert talk(f)==[12]
    op,=ret(f,12,1).rules
    assert not scenes(ack(f,op,entry(255))) and not f.open
    assert talk(f)==[12]
    op,=ret(f,12,1).rules
    assert (op['op'],op['result'],op['scene'],op['npc'],op['instance'],op['eventItem'])==(
        'hand-over',1,12,1000580,HOST,2000578)
    assert op['raw']==[1] and op['items']==[dict(eventItemId=2000578,count=1)]
    assert scenes(ack(f,op,entry(255,paid=True)))==[13]
    assert not ret(f,13,0).rules and not f.open
    for choice in range(2):
        f=make(255,paid=True)
        assert talk(f)==[13] and not ret(f,13,1,2).rules
        assert talk(f)==[13]
        op,=ret(f,13,1,choice).rules
        assert (op['op'],op['scene'],op['choice'],op['instance'])==('complete',13,choice,HOST)
    print('PASS 66255 24 witness orders, range retries, four enemies, chest and two rewards')


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True),patch.object(rg,'TIMERS',False):
        test()
