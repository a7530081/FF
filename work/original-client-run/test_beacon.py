"""Offline beacon and downstream trades using the public dialogue handlers."""
import os
from itertools import permutations
from unittest.mock import patch

from test_sastasha_quest import flow,entry,scenes
from test_companies import talk,ret
from types import SimpleNamespace
import station_flow as st

SW=dict.fromkeys(('OF_BEACON','OF_QUEST_REPORT_TRADE','OF_QUEST_ALLOW_HANDOVER','OF_QUEST_EVENT_ENEMIES',
                  'OF_QUEST_VARS','OF_SCENES_NEW','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN'),'1')
SW['OF_QUEST_TRIAL']='66292'
Q=66292
GIVER,SITE=4250571,4269998


def state(q,seq,items,paid=0):
    return dict(entry(seq,q),vars=[0,items,0,0,0,0],reportTradeConfirmed=paid)


def make(q=Q,zone=145,e=None):
    f=flow(zone,0,[{Q:66284,66293:Q,66297:66293,66310:66301}[q]],27,q)
    if e:
        f.mirror.apply_entry(e)
    return f


def ack(f,op,e=None,ok=True):
    update=dict(entry=e) if e else dict(cleared=True,completeFlag=True)
    return f.on_rules(dict(type='quest-result',questId=op['questId'],ctx=op['ctx'],op=op['op'],accepted=ok,**update))


def accept(f,q,site,e):
    assert talk(f,q,site)==[0] and not ret(f,q,0,0).rules
    assert talk(f,q,site)==[0]
    op,=ret(f,q,0,1).rules
    assert op['op']=='accept'
    assert scenes(ack(f,op,e))==[1] and not ret(f,q,1).rules


def trade(q,zone,site,seq,head,items,item,n,e):
    f=make(q,zone,state(q,seq,items))
    for args in ((),(0,),(1,0)):
        assert talk(f,q,site)==[head] and not ret(f,q,head,*args).rules
    assert talk(f,q,site)==[head]
    assert not scenes(ack(f,ret(f,q,head,1).rules[0],state(q,seq,items)))
    assert talk(f,q,site)==[head]
    step=ret(f,q,head,1)
    op,=step.rules
    assert (op['op'],op['seq'],op['scene'],op['instance'],op['result'],op['eventItem'])==(
        'hand-over',seq,head,site,1,item)
    assert op['items']==[dict(eventItemId=item,count=n)] and op['raw']==[1]
    assert not ret(f,q,head,1).rules and scenes(ack(f,op,e))==[head+1]
    assert not ret(f,q,head+1,0).rules and not f.open


def beacon():
    for key in (*SW,'OF_QUEST_VARS_SEED'):
        with patch.dict(os.environ,{key:'off'}):
            assert not make().plans.get(Q)
    f=make()
    f.mirror.apply_entry(entry(1,66288))
    assert not talk(f,Q,GIVER)
    f=make()
    accept(f,Q,GIVER,state(Q,1,16))
    for args in ((),(1,),(2000935,),(2000604,1)):
        assert talk(f,Q,SITE)==[2] and not ret(f,Q,2,*args).rules
    assert talk(f,Q,SITE)==[2]
    assert not f.on_scene_return(Q,2,53,[2000604,0,0]).rules and not f.open
    front=SimpleNamespace(evflow=f,in_world=True,zoning=False,a=SimpleNamespace(territory=145),
                          free=[1,2,3],next_id=0x40000001,c=SimpleNamespace(ipc=lambda *a,**kw:None),L=lambda _:None)
    assert st.spawn_objects(front)==1 and not st.spawn_objects(front)
    aid=f.table.entity_of['eobj',SITE]
    assert scenes(f.on_talk(aid,Q))==[2]
    f.mirror.apply_entry(state(Q,1,0))
    assert not ret(f,Q,2,2000604).rules and not f.open
    f=make(e=state(Q,1,16))
    for ok,n in ((False,16),(True,16),(True,0)):
        assert talk(f,Q,SITE)==[2]
        op,=ret(f,Q,2,2000604).rules
        assert (op['op'],op['eobj'],op['instance'],op['scene'],op['eventItem'],op['result'])==(
            'interact',2001965,SITE,2,2000604,1)
        assert not ret(f,Q,2,2000604).rules
        assert scenes(ack(f,op,state(Q,1,n),ok))==([3] if ok and not n else [])
    assert not ret(f,Q,3).rules
    f=make(e=state(Q,1,0))
    assert not talk(f,Q,SITE) and not talk(f,Q,GIVER)
    f.on_rules(dict(type='quest-update',entry=state(Q,255,16)))
    assert talk(f,Q,GIVER)==[4] and not ret(f,Q,4,0).rules
    paid=state(Q,255,0,1006196)
    trade(Q,145,GIVER,255,4,16,2000935,1,paid)
    f=make(e=paid)
    assert talk(f,Q,GIVER)==[5]
    op,=ret(f,Q,5,1).rules
    assert (op['op'],op['choice'])==('complete',-1)
    ack(f,op)
    assert Q in f.mirror.completed


def follow():
    q=66293
    f=make(q)
    accept(f,q,GIVER,entry(1,q))
    f=make(q,146,entry(1,q))
    assert talk(f,q,4251636)==[2]
    op,=ret(f,q,2).rules
    assert op['op']=='talk'
    ack(f,op,entry(255,q))
    assert talk(f,q,4251866)==[3]
    op,=ret(f,q,3,1,0).rules
    assert op['op']=='complete'
    ack(f,op)
    q=66297
    initial=dict(entry(1,q),vars=[0,0,48,0,0,0])
    f=make(q,146)
    accept(f,q,4251812,initial)
    for order in permutations(range(3)):
        f=make(q,146,initial)
        done=set()
        for i in order:
            site,head=(4263950,4263957,4263964)[i],2+2*i
            assert talk(f,q,site)==[head] and not ret(f,q,head,0).rules
            assert talk(f,q,site)==[head]
            op,=ret(f,q,head,1).rules
            assert (op['op'],op['npc'])==('hand-over',1006702+i)
            assert [(x['eventItemId'],x.get('count',1)) for x in op['items']]==[(2000607,1)]
            done.add(i)
            e=entry(255 if len(done)==3 else 1,q)
            if len(done)<3:
                e['vars'][:3]=[16*len(done)+int(0 in done),16*int(1 in done)+int(2 in done),16*(3-len(done))]
            assert scenes(ack(f,op,e))==[head+1]
            assert not ret(f,q,head+1).rules
            if len(done)<3:
                assert not talk(f,q,site)
        assert talk(f,q,4251812)==[8]
        op,=ret(f,q,8,1,0).rules
        assert op['op']=='complete'
        ack(f,op)
        assert q in f.mirror.completed


def supplies():
    q=66310
    f=make(q,153)
    accept(f,q,2366523,entry(1,q))
    assert not talk(f,q,2366523)
    f.on_rules(dict(type='quest-update',entry=state(q,2,64)))
    assert talk(f,q,2366523)==[2] and not ret(f,q,2,0).rules
    for seq,site,wrong in ((2,2366523,16),(3,1146551,17),(255,4255738,16)):
        assert not talk(make(q,153,state(q,seq,wrong)),q,site)
    trade(q,153,2366523,2,2,64,2000612,4,state(q,3,64))
    trade(q,153,1146551,3,4,64,2000612,4,state(q,255,1))
    paid=state(q,255,0,1006680)
    trade(q,153,4255738,255,6,1,2000613,1,paid)
    for choice in range(4):
        f=make(q,153,paid)
        assert talk(f,q,4255738)==[7] and not ret(f,q,7,1,4).rules
        assert talk(f,q,4255738)==[7]
        op,=ret(f,q,7,1,choice).rules
        assert (op['op'],op['scene'],op['choice'])==('complete',7,choice)
        ack(f,op)
        assert q in f.mirror.completed


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        beacon()
        supplies()
        follow()
        print('PASS 66292 ignition, ambush, relog, 66310 explicit trade counts, 66293 and six 66297 orders')
