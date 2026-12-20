"""Offline 69410. Only synthetic host responses, no live enemy or save data."""
import os
from threading import RLock
from types import SimpleNamespace
from unittest.mock import patch

import range_flow as rg
import bridge_front as bf
from test_sastasha_quest import flow,entry,scenes
from test_beacon import accept,ack
from test_companies import talk,ret

Q=69410
SW=dict.fromkeys(('OF_CHASE','OF_QUEST_RANGE','OF_QUEST_EVENT_ENEMIES','OF_SCENES_NEW','OF_QUEST_VARS'),'1')
SW.update(OF_QUEST_TRIAL=str(Q),OF_QUEST_EOBJ='1')


def state(seq,mask=0):
    e=entry(seq,Q)
    if seq==3:
        e.update(counters=dict(chaseMask=mask))
        e['vars'][0]=int(bool(mask))
    if seq==5:
        e.update(counters=dict(chaseStarted=mask))
    return e


def make(seq=0,mask=0,zone=None,done=(66711,),level=50):
    f=flow(zone or (212 if seq<2 else 137),0,done,level,Q)
    if seq:
        f.mirror.apply_entry(state(seq,mask))
    return f


def visit(f,seq,site,head,e):
    assert talk(f,Q,site)==[head],(seq,head)
    op,=ret(f,Q,head).rules
    assert (op['op'],op['seq'],op['instance'],op['scene'],op['result'])==('talk',seq,site,head,1)
    assert not ret(f,Q,head).rules and not scenes(ack(f,op,e))


def route():
    for k in ('OF_CHASE','OF_QUEST_RANGE','OF_QUEST_EVENT_ENEMIES','OF_SCENES_NEW','OF_QUEST_VARS',
              'OF_QUEST_TRIAL','OF_QUEST_RANGE_FALLBACK','OF_QUEST_VARS_SEED','OF_QUEST_VARS_COMPLETE'):
        with patch.dict(os.environ,{k:{'OF_QUEST_VARS_SEED':'off','OF_QUEST_VARS_COMPLETE':'first'}.get(k,'0')}):
            assert not make().plans.get(Q),k
    assert not talk(make(done=[]),Q,4497337) and not talk(make(level=49),Q,4497337)
    f=make()
    f.mirror.apply_entry(entry(1,66712))
    assert not talk(f,Q,4497337)
    f=make()
    f.mirror.apply_entry(entry(1,66713))
    accept(f,Q,4497337,state(1))
    visit(f,1,4497327,2,state(2))
    f=make(2)
    assert talk(f,Q,8308401)==[4] and not ret(f,Q,4).rules
    visit(f,2,4258385,3,state(3))
    for order in ((0,1),(1,0)):
        f=make(3)
        for n,i in enumerate(order):
            site=(4258213,4258196)[i]
            assert talk(f,Q,site)==[5+i] and not ret(f,Q,5+i,1).rules
            visit(f,3,site,5+i,state(4) if n else state(3,1<<i))
            if not n:
                f=make(3,1<<i)
                assert not talk(f,Q,site)
    f=make(3)
    assert talk(f,Q,4258213)==[5]
    f.mirror.apply_entry(state(3,1))
    assert not ret(f,Q,5).rules
    visit(make(4),4,4258062,7,state(5))


def raid():
    f=make(5)
    assert not talk(f,Q,4500963)
    assert talk(f,Q,4500970)==[10] and not ret(f,Q,10).rules
    assert talk(f,Q,4258062)==[12] and not ret(f,Q,12).rules
    sent,posted=[],[]
    b=SimpleNamespace(evflow=f,lock=RLock(),in_world=True,zoning=False,a=SimpleNamespace(territory=137),
                      link=SimpleNamespace(send=lambda **kw:sent.append(kw)),_events_apply=posted.append,_refresh_content=lambda:None,
                      L=lambda _:None,_events_rules=lambda msg:b.evflow.on_rules(msg))
    pos=(26.998,54.107,486.18)
    rg.on_pos(b,(35,54,486),1)
    rg.on_pos(b,(27,56.2,486),1.5)
    assert not sent
    rg.on_pos(b,pos,2)
    rg.on_pos(b,pos,3)
    assert sent==[dict(type='quest-op',op='range',questId=Q,seq=5,levelRow=8308399,listener=5000000,
                       instance=8308399,scene=8,npc=0,result=1,source='server-pos',ctx=0)],sent
    response=dict(type='quest-result',questId=Q,ctx=0,op='range',accepted=False)
    bf.BridgeConn.r_quest_result(b,response)
    assert not posted
    rg.on_pos(b,pos,4)
    assert len(sent)==2
    response.update(accepted=True,entry=state(5,1))
    bf.BridgeConn.r_quest_result(b,response)
    bf.BridgeConn.r_quest_result(b,response)
    assert len(posted)==1 and scenes(posted[0])==[8] and not ret(f,Q,8).rules
    b.evflow=f=make(5,1)
    rg.on_pos(b,pos,5)
    assert len(sent)==2
    assert talk(f,Q,4500963)==[8] and not ret(f,Q,8).rules
    assert talk(f,Q,4500970)==[10]
    f.on_rules(dict(type='quest-update',entry=state(6)))
    assert not ret(f,Q,10).rules
    visit(f,6,4500963,13,state(255))
    assert talk(f,Q,4497684)==[15] and not ret(f,Q,15).rules
    for choice in range(4):
        f=make(255)
        for args in ((0,),(1,),(1,4)):
            assert talk(f,Q,4497680)==[14] and not ret(f,Q,14,*args).rules
        assert talk(f,Q,4497680)==[14]
        op,=ret(f,Q,14,1,choice).rules
        assert (op['op'],op['scene'],op['instance'],op['choice'])==('complete',14,4497680,choice)
        ack(f,op)
        assert Q in f.mirror.completed


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        route()
        raid()
        print('PASS 69410 both interview orders, range and retry, denial, re-login, kill update and four rewards')
