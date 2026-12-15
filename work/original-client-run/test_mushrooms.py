"""69394 offline. Host-driven mushroom masks, kill updates and report trade."""
import os
from itertools import permutations
from types import SimpleNamespace
from unittest.mock import patch

import event_flow as ev
import station_flow as st
from test_sastasha_quest import flow, scenes

Q=69394
GIVER,GUIDE,HOST=4250368,1146520,1146516
SW=dict.fromkeys(('OF_MUSHROOMS','OF_QUEST_REPORT_TRADE','OF_QUEST_ALLOW_HANDOVER','OF_QUEST_VARS',
                  'OF_SCENES_NEW','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN'),'1')
SW['OF_QUEST_TRIAL']=str(Q)


def entry(seq,items=0,mask=0,receipt=0):
    n=mask.bit_count()
    return dict(quest=Q,slot=0,seq=seq,vars=[0,items,0,0,0,0] if seq!=2 else [n,items,n*16,0,0,0],
                counters=dict(mushroomMask=mask),reportTradeConfirmed=receipt)


def make(*args):
    f=flow(152,0,[69393],21,Q)
    if args:
        f.mirror.apply_entry(entry(*args))
    return f


def talk(f,site=HOST):
    return scenes(f.on_talk((1<<32)|site,Q))


def ret(f,scene,*args,status=0):
    return f.on_scene_return(Q,scene,status,[*args,0,0])


def ack(f,op,e,accepted=True):
    return f.on_rules(dict(type='quest-result',questId=Q,ctx=op['ctx'],op=op['op'],accepted=accepted,entry=e))


def mixed(f,order):
    f.mirror.apply_entry(entry(2))
    mask=kills=0
    for i,goal in enumerate(order):
        if goal<3:
            site=4268626+goal
            head=(3,4,8)[goal]
            assert talk(f,site)==[head],(order,goal)
            msg,=ret(f,head).rules
            assert (msg['op'],msg['seq'],msg['scene'],msg['instance'],msg['eobj'],msg['result'])==(
                'interact',2,head,site,2001913+goal,1)
            mask|=1<<goal
        else:
            kills|=1 if goal==223 else 16
        update=entry(255,48) if mask==7 and kills==17 else entry(2,kills,mask)
        if goal<3:
            assert not scenes(ack(f,msg,update))
        else:
            step=f.on_rules(dict(type='quest-update',entry=update))
            assert not scenes(step) and not step.rules
        assert not f.open and f.mirror.active[Q]['seq']==(255 if i==4 else 2)
        if i<4:
            assert not talk(f)
            for index in range(3):
                if mask & (1<<index):
                    assert not talk(f,4268626+index)
    assert talk(f)==[9] and not ret(f,9,0).rules and not f.open


def test():
    for key in [*SW,'OF_QUEST_VARS_SEED']:
        with patch.dict(os.environ,{key:'off'}):
            assert not ev._available(make().plans,make().mirror,Q),key
    f=make()
    assert ev._available(f.plans,f.mirror,Q)
    f.mirror.active[66254]=dict(seq=1)
    assert not talk(f,GIVER)
    f.mirror.active.clear()
    assert talk(f,GIVER)==[0] and not ret(f,0,0).rules
    assert talk(f,GIVER)==[0]
    op,=ret(f,0,1).rules
    assert (op['op'],op['instance'],op['scene'])==('accept',GIVER,0)
    assert scenes(ack(f,op,entry(1)))==[1] and not ret(f,1).rules
    assert talk(f,GUIDE)==[2]
    op,=ret(f,2).rules
    assert (op['op'],op['instance'],op['scene'])==('talk',GUIDE,2)
    assert not scenes(ack(f,op,entry(2)))
    for order in permutations((0,1,2,223,2157)):
        mixed(f,order)
    # Reload with a single prior pickup: hide only the credited site.
    f=make(2,1,2)
    removed=[]
    b=SimpleNamespace(evflow=f,in_world=True,zoning=False,a=SimpleNamespace(territory=152),
                      free=[1,2,3],next_id=0x40000001,c=SimpleNamespace(ipc=lambda *a,**kw:None),
                      L=lambda _:None,send=lambda name,payload,src:removed.append((name,src)))
    assert st.spawn_objects(b)==2 and st.spawn_objects(b)==0
    assert ('eobj',4268627) not in f.table.entity_of
    aid=f.table.entity_of['eobj',4268628]
    assert scenes(f.on_talk(aid,Q))==[8] and not ret(f,8,1).rules
    assert scenes(f.on_talk(aid,Q))==[8]
    f.mirror.apply_entry(entry(2,1,6))
    assert not ret(f,8).rules
    assert st.spawn_objects(b)==0 and removed==[('DeleteActor',aid)]
    assert len(f.table.entity_of)==1 and len(b.free)==2
    f.mirror.apply_entry(entry(255,48))
    assert st.spawn_objects(b)==0 and len(removed)==2 and not f.table.entity_of and len(b.free)==3
    for items,receipt in [(0,0),(48,1000580),(16,0),(0,1000540)]:
        assert not talk(make(255,items,0,receipt))
    f=make(255,48)
    assert talk(f)==[9] and not ret(f,9,1,status=53).rules
    assert talk(f)==[9]
    op,=ret(f,9,1).rules
    assert not scenes(ack(f,op,entry(255,48))) and not f.open
    assert talk(f)==[9]
    op,=ret(f,9,1).rules
    assert (op['op'],op['result'],op['scene'],op['npc'],op['instance'],op['eventItem'])==(
        'hand-over',1,9,1000580,HOST,2003005)
    assert op['raw']==[1] and op['items']==[dict(eventItemId=2003005,count=3)]
    assert scenes(ack(f,op,entry(255,0,0,1000580)))==[10]
    assert not ret(f,10,0).rules and not f.open
    f=make(255,0,0,1000580)
    assert talk(f)==[10]
    op,=ret(f,10,1,0).rules
    assert (op['op'],op['scene'],op['choice'],op['instance'])==('complete',10,-1,HOST)
    print('PASS 69394 all 120 objective orders, individual pickup masks, despawn and reward retry')


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        test()
