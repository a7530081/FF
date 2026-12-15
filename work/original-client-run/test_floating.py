"""Offline Floating Village trials. No real item replies or field defeats implied."""
import os
from itertools import permutations
from types import SimpleNamespace
from unittest.mock import patch
import station_flow as st
from test_companies import talk,ret
from test_sastasha_quest import flow,entry,scenes
from test_beacon import accept,ack

A,B=66322,66323
SW=dict.fromkeys(('OF_FLOATING','OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN',
                  'OF_QUEST_EVENT_ENEMIES','OF_QUEST_REPORT_TRADE','OF_QUEST_ALLOW_HANDOVER'),'1')
SW['OF_QUEST_TRIAL']='66322,66323'
SITES=(4273291,4273292,4273293,4273294,4273296)
HEADS=(4,5,6,12,13)


def state(mask,paid=False):
    if mask==31:
        return dict(entry(255,B),vars=[0,0 if paid else 5,0,0,0,0],reportTradeConfirmed=1006241 if paid else 0)
    flags=[int(bool(mask&(1<<i))) for i in range(5)]
    a,b,c,d,e=flags
    return dict(entry(2,B),vars=[sum(flags)*16+a,b*16+c,d*16+e,sum(flags),0,0],counters=dict(crystalMask=mask))


def make(*active):
    f=flow(154,0,[69400],28,A)
    for e in active:
        f.mirror.apply_entry(e)
    return f


def report(f,q,site,head):
    assert talk(f,q,site)==[head] and not ret(f,q,head,0).rules
    assert talk(f,q,site)==[head]
    op,=ret(f,q,head,1).rules
    assert (op['op'],op['scene'],op['instance'],op['choice'])==('complete',head,site,-1)
    ack(f,op)
    assert q in f.mirror.completed


def run():
    for key in (*SW,'OF_QUEST_VARS_SEED','OF_QUEST_VARS_COMPLETE'):
        with patch.dict(os.environ,{key:'first' if key=='OF_QUEST_VARS_COMPLETE' else 'off'}):
            assert not make().plans.get(A) and not make().plans.get(B),key
    f=make()
    search=dict(entry(1,A),counters=dict(floatingStarted=0))
    rock=dict(entry(1,B),slot=1,vars=[0,16,0,0,0,0])
    accept(f,A,4256814,search)
    accept(f,B,4256813,rock)
    front=SimpleNamespace(evflow=f,in_world=True,zoning=False,a=SimpleNamespace(territory=154),
                          free=list(range(1,10)),next_id=0x40000001,c=SimpleNamespace(ipc=lambda *a,**kw:None),
                          L=lambda _:None,send=lambda *a,**kw:None)
    assert st.spawn_objects(front)==2 and not st.spawn_objects(front)
    assert not talk(f,A,4273290) and not talk(f,B,4273283)
    assert talk(f,A,4273283)==[3] and not ret(f,A,3,1).rules
    assert scenes(f.on_talk(f.table.entity_of['eobj',4273283],A))==[3]
    op,=ret(f,A,3).rules
    assert (op['op'],op['eobj'],op['scene'],op['instance'],op['result'])==('interact',2001982,3,4273283,1)
    started=dict(search,counters=dict(floatingStarted=1))
    ack(f,op,started)
    assert not st.spawn_objects(front) and ('eobj',4273283) not in f.table.entity_of
    f=make(started,rock)
    assert not talk(f,A,4273283) and not talk(f,A,4256814)
    f.on_rules(dict(type='quest-update',entry=entry(255,A)))
    report(f,A,4256814,4)
    for args in ((),(1,),(2000617,),(2000616,1)):
        assert talk(f,B,4273290)==[2] and not ret(f,B,2,*args).rules
    for ok,e in ((False,rock),(True,rock),(True,state(0))):
        assert talk(f,B,4273290)==[2]
        op,=ret(f,B,2,2000616).rules
        assert (op['op'],op['eventItem'],op['eobj'],op['scene'],op['instance'])==('interact',2000616,2001983,2,4273290)
        assert scenes(ack(f,op,e,ok))==([3] if e['seq']==2 else [])
    assert not ret(f,B,3).rules and not talk(f,B,4273290)
    front.evflow=f
    assert st.spawn_objects(front)==5
    f.mirror.apply_entry(state(17))
    assert not st.spawn_objects(front) and len(f.table.floating_spawns)==3
    f=make(state(17))
    assert not talk(f,B,SITES[0]) and not talk(f,B,SITES[4])
    assert talk(f,B,SITES[1])==[5] and not ret(f,B,5,1).rules
    for order in permutations(range(5)):
        mask=0
        f.mirror.apply_entry(state(0))
        for i in order:
            site,scene=SITES[i],HEADS[i]
            assert talk(f,B,site)==[scene],(mask,i)
            op,=ret(f,B,scene).rules
            assert (op['op'],op['seq'],op['scene'],op['eobj'],op['instance'],op['result'])==(
                'interact',2,scene,2001984+i,site,1) and 'eventItem' not in op
            mask|=1<<i
            ack(f,op,state(mask))
            assert not talk(f,B,site)
    f=make(state(31))
    for args in ((),(0,),(1,0)):
        assert talk(f,B,4256813)==[14] and not ret(f,B,14,*args).rules
    for paid in (False,True):
        assert talk(f,B,4256813)==[14]
        op,=ret(f,B,14,1).rules
        assert (op['op'],op['scene'],op['eventItem'],op['raw'])==('hand-over',14,2000617,[1])
        assert op['items']==[dict(eventItemId=2000617,count=5)]
        assert scenes(ack(f,op,state(31,paid)))==([15] if paid else [])
    assert not ret(f,B,15,0).rules
    report(make(state(31,True)),B,4256813,15)


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        run()
        print('PASS 66322/66323 parallel search, rock, 120 crystal orders, trade, relog and rewards')
