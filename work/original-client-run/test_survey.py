"""Offline 66274. Five distinct sites and host-confirmed ambush kills."""
import os
from itertools import permutations
from types import SimpleNamespace
from unittest.mock import patch
import station_flow as st
from test_companies import talk,ret
from test_sastasha_quest import flow,entry,scenes

Q=66274
BAR=1146551
SW=dict.fromkeys(('OF_SURVEY','OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN','OF_QUEST_EVENT_ENEMIES'),'1')
SW['OF_QUEST_TRIAL']=str(Q)


def state(mask,kills):
    e=entry(255 if mask==31 and kills==7 else 1,Q)
    if e['seq']==1:
        e['counters']=dict(surveyMask=mask,surveyKills=kills)
        e['vars'][:2]=[16*(int(bool(kills&1))+int((kills&6)==6)+sum(bool(mask&b) for b in (4,8,16)))+int(bool(mask&4)),
                       16*int(bool(mask&8))+int(bool(mask&16))]
    return e


def make():
    return flow(153,0,[66273],23,Q)


def ack(f,op,e=None):
    return f.on_rules(dict(type='quest-result',questId=Q,ctx=op['ctx'],op=op['op'],accepted=True,
                           **(dict(entry=e) if e else dict(cleared=True,completeFlag=True))))


def run():
    for key in (*SW,'OF_QUEST_VARS_SEED'):
        with patch.dict(os.environ,{key:'off'}):
            assert not make().plans.get(Q),key
    f=make()
    assert talk(f,Q,BAR)==[0] and not ret(f,Q,0,0).rules
    assert talk(f,Q,BAR)==[0]
    op,=ret(f,Q,0,1).rules
    assert (op['op'],op['instance'],op['scene'])==('accept',BAR,0)
    assert scenes(ack(f,op,state(0,0)))==[1] and not ret(f,Q,1).rules
    for order in permutations(range(5)):
        mask=0
        f.mirror.apply_entry(state(0,0))
        for i in order:
            site=4268899+i
            head=(3,5,6,10,11)[i]
            assert talk(f,Q,site)==[head],(order,i)
            op,=ret(f,Q,head).rules
            assert (op['op'],op['instance'],op['scene'],op['eobj'],op['result'])==(
                'interact',site,head,2001949+i,1)
            mask|=1<<i
            assert not scenes(ack(f,op,state(mask,0)))
            assert not talk(f,Q,site) and not talk(f,Q,BAR)
        for k in (2,3,7):
            f.on_rules(dict(type='quest-update',entry=state(mask,k)))
            if k!=7:
                assert not talk(f,Q,BAR)
        assert talk(f,Q,BAR)==[12] and not ret(f,Q,12,0).rules
    f=make()
    # UI8AH counts all cleared sites, including the three searches without battles.
    f.mirror.apply_entry(state(29,1))
    assert f.mirror.active[Q]['vars'][:2]==[65,17]
    assert talk(f,Q,4268900)==[5]
    op,=ret(f,Q,5).rules
    ack(f,op,state(31,1))
    assert not talk(f,Q,BAR)
    f.mirror.apply_entry(state(2,4))
    removed=[]
    b=SimpleNamespace(evflow=f,in_world=True,zoning=False,a=SimpleNamespace(territory=153),
                      free=[1,2,3,4,5],next_id=0x40000001,c=SimpleNamespace(ipc=lambda *a,**kw:None),
                      L=lambda _:None,send=lambda name,payload,src:removed.append((name,src)))
    assert st.spawn_objects(b)==4 and st.spawn_objects(b)==0
    assert ('eobj',4268900) not in f.table.entity_of
    aid=f.table.entity_of['eobj',4268899]
    assert scenes(f.on_talk(aid,Q))==[3] and not ret(f,Q,3,1).rules
    assert scenes(f.on_talk(aid,Q))==[3]
    f.mirror.apply_entry(state(3,7))
    assert not ret(f,Q,3).rules
    assert st.spawn_objects(b)==0 and removed==[('DeleteActor',aid)]
    assert talk(f,Q,4268902)==[10]
    assert not f.on_scene_return(Q,10,53,[0,0]).rules
    f.mirror.apply_entry(state(31,7))
    assert st.spawn_objects(b)==0 and len(removed)==4 and not f.table.entity_of and len(b.free)==5
    for choice in range(4):
        f=make()
        f.mirror.apply_entry(state(31,7))
        for args in ((),(1,),(0,1),(1,4)):
            assert talk(f,Q,BAR)==[12] and not ret(f,Q,12,*args).rules
        assert talk(f,Q,BAR)==[12]
        op,=ret(f,Q,12,1,choice).rules
        assert (op['op'],op['scene'],op['instance'],op['choice'])==('complete',12,BAR,choice)
        ack(f,op)
        assert Q in f.mirror.completed and not talk(f,Q,BAR)
    print('PASS 66274 all 120 survey orders, kill receipts, stale return, reload, spawn retirement and rewards')


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        run()
