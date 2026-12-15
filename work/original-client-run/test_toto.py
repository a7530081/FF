"""Toto-Rak duty clear, homecoming and report. Only synthetic quest messages."""
import os
from types import SimpleNamespace
import bridge_front as bf
from unittest.mock import patch
from test_companies import talk,ret
from test_sastasha_quest import entry,flow,scenes

Q=66050
BAR,GUARD=1146551,1506869
SW=dict(OF_QUEST_TRIAL=str(Q),OF_DUTY_TOTO_TRIAL='1',OF_SCENES_NEW='1',OF_DUTY='1')


def make(seq=0,zone=153):
    return flow(zone,seq,[69398],24,Q)


def ack(f,op,seq,ok=True):
    q=op['questId']
    update=dict(entry=entry(seq,q)) if seq else dict(cleared=True,completeFlag=True)
    return f.on_rules(dict(type='quest-result',questId=q,ctx=op['ctx'],op=op['op'],accepted=ok,**update))


def test():
    for key in (*SW,'OF_DUTY_COMBAT'):
        with patch.dict(os.environ,{key:'0'}):
            assert not make().plans.get(Q),key
    f=make()
    assert talk(f,Q,BAR)==[0] and not ret(f,Q,0,0).rules
    assert talk(f,Q,BAR)==[0]
    op,=ret(f,Q,0,1).rules
    assert (op['op'],op['instance'],op['scene'])==('accept',BAR,0)
    assert scenes(ack(f,op,1))==[1] and not ret(f,Q,1).rules
    assert talk(f,Q,GUARD)==[2]
    op,=ret(f,Q,2).rules
    assert (op['op'],op['instance'],op['scene'])==('talk',GUARD,2)
    assert not scenes(ack(f,op,2))
    assert f.plans.step(Q,2)['dutyClearCfcId']==1
    assert talk(f,Q,GUARD)==[3] and not ret(f,Q,3).rules and not f.open
    assert not f.toto_arrival() and not talk(f,Q,BAR)
    f=make(2,152)
    f.on_rules(dict(type='quest-update',entry=entry(3,Q)))
    assert not f.toto_arrival()
    # A fresh quest-state sync plays the return once. A later refresh must not restart it.
    f=make()
    received=[]
    bridge=SimpleNamespace(evflow=None,evmirror=f.mirror,_events_on=lambda:True,_events_build=lambda:f,
                           _events_spawn=lambda:None,_events_apply=received.append,_world_gates=lambda m:None,
                           c=SimpleNamespace(ipc=lambda *a,**k:None),_patch_503=lambda payload:payload)
    for _ in range(2):
        bf.BridgeConn.r_quest_state(bridge,dict(active=[entry(3,Q)],completed=[69398],level=24))
    assert len(received)==1 and scenes(received[0])==[4] and not f.toto_arrival()
    assert not f.on_scene_return(Q,4,53,[0,0]).rules
    assert not talk(f,Q,BAR)
    assert talk(f,Q,GUARD)==[4] and not ret(f,Q,4,1).rules
    assert scenes(f.toto_arrival())==[4]
    f.mirror.apply_entry(entry(2,Q))
    assert not ret(f,Q,4).rules and not f.open
    f=make(3)
    assert scenes(f.toto_arrival())==[4]
    op,=ret(f,Q,4).rules
    assert (op['op'],op['seq'],op['scene'],op['npc'],op['listener'],op['instance'],op['result'])==(
        'scene-finished',3,4,0,5020000,1039,1)
    assert not ret(f,Q,4).rules
    assert not scenes(ack(f,op,3,False))
    assert talk(f,Q,GUARD)==[4]
    op,=ret(f,Q,4).rules
    assert not scenes(ack(f,op,255)) and not f.toto_arrival()
    for choice in range(4):
        f=make(255)
        for args in ((0,),(1,),(1,4)):
            assert talk(f,Q,BAR)==[5] and not ret(f,Q,5,*args).rules
        assert talk(f,Q,BAR)==[5]
        op,=ret(f,Q,5,1,choice).rules
        assert (op['op'],op['instance'],op['scene'],op['choice'])==('complete',BAR,5,choice)
        ack(f,op,0)
        assert Q in f.mirror.completed and not talk(f,Q,BAR)
    print('PASS Toto-Rak CFC1 reminder, arrival, retry, recovery and report')


def rose():
    q=66279
    site=1146512
    def report(n,receipt=0):
        return dict(entry(255,q),vars=[0,n*16,0,0,0,0],reportTradeConfirmed=receipt)

    def reply(f,op,e):
        return f.on_rules(dict(type='quest-result',questId=q,ctx=op['ctx'],op=op['op'],accepted=True,entry=e))

    f=flow(153,0,[Q],24,q)
    assert talk(f,q,BAR)==[0]
    op,=ret(f,q,0,1).rules
    assert (op['op'],op['scene'],op['instance'])==('accept',0,BAR)
    assert scenes(reply(f,op,report(1)))==[1] and not ret(f,q,1).rules
    f=flow(152,0,[Q],24,q)
    for bad in (report(0),report(2),report(1,1000576),report(0,1000590)):
        f.mirror.apply_entry(bad)
        assert not talk(f,q,site)
    f.mirror.apply_entry(report(1))
    assert talk(f,q,site)==[2] and not ret(f,q,2,0).rules
    assert talk(f,q,site)==[2]
    op,=ret(f,q,2,1).rules
    assert op['items']==[dict(eventItemId=2000595,count=1)]
    assert (op['op'],op['scene'],op['eventItem'],op['instance'])==('hand-over',2,2000595,site)
    assert not scenes(reply(f,op,report(0)))
    f.mirror.apply_entry(report(1))
    assert talk(f,q,site)==[2]
    op,=ret(f,q,2,1).rules
    assert scenes(reply(f,op,report(0,1000576)))==[3]
    assert not ret(f,q,3,0).rules
    for choice in range(4):
        f=flow(152,0,[Q],24,q)
        f.mirror.apply_entry(report(0,1000576))
        assert talk(f,q,site)==[3] and not ret(f,q,3,1,4).rules
        assert talk(f,q,site)==[3]
        op,=ret(f,q,3,1,choice).rules
        assert (op['op'],op['scene'],op['choice'])==('complete',3,choice)
        ack(f,op,0)
        assert q in f.mirror.completed and not talk(f,q,site)
    print('PASS 66279 one rose oil and receipt-only reward on reload')


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        test()
        with patch.dict(os.environ,OF_QUEST_VARS='1',OF_QUEST_REPORT_TRADE='1',OF_QUEST_ALLOW_HANDOVER='1'):
            rose()
