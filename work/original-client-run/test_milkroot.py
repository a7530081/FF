"""66246. Offline inventory, ambush, trade and reward replay."""
import os
from types import SimpleNamespace
from unittest.mock import patch

import event_flow as ev
import station_flow as st
from test_sastasha_quest import flow, scenes

Q=66246
GIVER,ROSA,SITE=2339530,2332547,4268415
SW=dict.fromkeys(('OF_MILKROOT','OF_QUEST_REPORT_TRADE','OF_QUEST_ALLOW_HANDOVER','OF_QUEST_EVENT_ENEMIES',
                  'OF_QUEST_VARS','OF_SCENES_NEW','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN'),'1')
SW['OF_QUEST_TRIAL']=str(Q)


def entry(seq,items,receipt=0):
    return dict(quest=Q,slot=0,seq=seq,vars=[0,items,0,0,0,0],reportTradeConfirmed=receipt)


def make(seq=0,items=0,receipt=0):
    f=flow(152,0,[66245],20,Q)
    if seq:
        f.mirror.apply_entry(entry(seq,items,receipt))
    return f


def talk(f,site):
    return scenes(f.on_talk((1<<32)|site,Q))


def ret(f,scene,*args,status=0):
    return f.on_scene_return(Q,scene,status,[*args,0,0])


def ack(f,op,e,accepted=True):
    return f.on_rules(dict(type='quest-result',questId=Q,ctx=op['ctx'],op=op['op'],accepted=accepted,entry=e))


def test():
    for key in [*SW,'OF_QUEST_VARS_SEED']:
        with patch.dict(os.environ,{key:'off'}):
            f=make()
            assert not ev._available(f.plans,f.mirror,Q),key
            assert not talk(f,GIVER)
    f=make()
    assert ev._available(f.plans,f.mirror,Q)
    f.mirror.completed.clear()
    assert not talk(f,GIVER)
    f=make()
    assert talk(f,GIVER)==[0] and not ret(f,0,0).rules
    assert talk(f,GIVER)==[0]
    op,=ret(f,0,1).rules
    assert (op['op'],op['seq'],op['instance'],op['scene'])==('accept',0,GIVER,0)
    assert scenes(ack(f,op,entry(1,0)))==[1]
    assert not ret(f,1).rules
    assert not talk(f,SITE)
    assert talk(f,ROSA)==[2]
    op,=ret(f,2).rules
    assert (op['op'],op['seq'],op['instance'],op['scene'])==('talk',1,ROSA,2)
    assert not scenes(ack(f,op,entry(2,16)))
    assert not talk(f,ROSA)
    for args,status in [((),0),((1,),0),((2000831,),0),((2000571,1),0),((2000571,),53)]:
        assert talk(f,SITE)==[3]
        assert not ret(f,3,*args,status=status).rules and not f.open
    assert talk(f,SITE)==[3]
    f.mirror.apply_entry(entry(2,0))
    assert not ret(f,3,2000571).rules and not f.open
    for ok,items in [(False,16),(True,16),(True,0)]:
        f=make(2,16)
        front=SimpleNamespace(evflow=f,in_world=True,zoning=False,a=SimpleNamespace(territory=152),
                              free=[1,2,3],next_id=0x40000001,c=SimpleNamespace(ipc=lambda *a,**kw:None),
                              L=lambda _:None)
        assert st.spawn_objects(front)==1 and st.spawn_objects(front)==0
        aid=f.table.entity_of['eobj',SITE]
        assert scenes(f.on_talk(aid,Q))==[3]
        op,=ret(f,3,2000571).rules
        assert (op['op'],op['seq'],op['scene'],op['eobj'],op['instance'],op['eventItem'],op['result'])==(
            'interact',2,3,2001902,SITE,2000571,1)
        assert not ret(f,3,2000571).rules
        assert scenes(ack(f,op,entry(2,items),ok))==([4] if ok and not items else [])
        if ok and not items:
            assert not ret(f,4).rules and not talk(f,SITE)
        assert not f.open and not talk(f,GIVER)
    for items,receipt in [(0,0),(1,1000540),(16,0),(0,1000766)]:
        assert not talk(make(255,items,receipt),GIVER)
    f=make(255,1)
    for args in ((),(0,),(1,0)):
        assert talk(f,GIVER)==[5]
        assert not ret(f,5,*args).rules and not f.open
    assert talk(f,GIVER)==[5]
    op,=ret(f,5,1).rules
    assert not scenes(ack(f,op,entry(255,1))) and not f.open
    assert talk(f,GIVER)==[5]
    op,=ret(f,5,1).rules
    assert (op['op'],op['seq'],op['scene'],op['npc'],op['instance'],op['eventItem'])==(
        'hand-over',255,5,1000540,GIVER,2000831)
    assert op['raw']==[1] and op['items']==[dict(eventItemId=2000831,count=1)]
    assert scenes(ack(f,op,entry(255,0,1000540)))==[6]
    assert not ret(f,6,0).rules and not f.open
    f=make(255,0,1000540)
    assert talk(f,GIVER)==[6]
    op,=ret(f,6,1,0).rules
    assert (op['op'],op['scene'],op['choice'],op['instance'])==('complete',6,-1,GIVER)
    assert not ret(f,6,1,0).rules
    print('PASS 66246 amber liquid, delayed ambush notice, hand-over and reward retry')


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        test()
