"""65611 synthetic host states only. No victory or duty completion is generated."""
import os
from types import SimpleNamespace
from unittest.mock import patch

import bridge_front as bf
from test_beacon import accept,ack
from test_companies import talk,ret
from test_sastasha_quest import entry,flow,scenes

Q,GIVER,KNIGHT,ALLY,GUARD=65611,4261568,5036005,5036018,5041719
SW=dict(OF_QUEST_TRIAL=str(Q),OF_SNOW='1',OF_SCENES_NEW='1',OF_DUTY='1',OF_QUEST_VARS='1')


def make(seq=0,zone=155,done=(65610,),level=50):
    return flow(zone,seq,done,level,Q)


def route():
    assert not talk(make(done=[]),Q,GIVER) and not talk(make(level=49),Q,GIVER)
    f=make()
    accept(f,Q,GIVER,entry(1,Q))
    for seq,site,scene in ((1,KNIGHT,2),(2,ALLY,8),(3,GUARD,14)):
        assert not talk(f,Q,GIVER)
        assert talk(f,Q,site)==[scene] and not ret(f,Q,scene,1).rules
        assert talk(f,Q,site)==[scene] and not f.on_scene_return(Q,scene,53,[0,0]).rules
        assert talk(f,Q,site)==[scene]
        op,=ret(f,Q,scene).rules
        assert (op['op'],op['seq'],op['instance'],op['scene'],op['result'])==('talk',seq,site,scene,1)
        assert not ret(f,Q,scene).rules and not scenes(ack(f,op,entry(seq+1,Q)))
    assert f.plans.step(Q,4)['dutyClearCfcId']==27
    assert not f.snow_arrival() and not ret(f,Q,26).rules
    for site in (GUARD,ALLY,KNIGHT,GIVER):
        assert not talk(f,Q,site) and not f.open
    inside=make(5)
    with patch.object(inside.table,'territory',1062):
        assert not inside.snow_arrival()


def sync(seq):
    f=make()
    received=[]
    bridge=SimpleNamespace(evflow=None,evmirror=f.mirror,_events_on=lambda:True,_events_build=lambda:f,
                           _events_spawn=lambda:None,_events_apply=received.append,_world_gates=lambda m:None,
                           c=SimpleNamespace(ipc=lambda *a,**k:None),_patch_503=lambda payload:payload)
    for _ in range(2):
        bf.BridgeConn.r_quest_state(bridge,dict(active=[entry(seq,Q)],completed=[65610],level=50))
    assert [scenes(step) for step in received]==([[26]] if seq==5 else [])
    return f


def arrival():
    assert not sync(4).snow_arrival()
    f=sync(5)
    assert not f.snow_arrival() and not f.on_scene_return(Q,26,53,[0,0]).rules
    assert not talk(f,Q,ALLY)
    assert scenes(f.snow_arrival())==[26] and not ret(f,Q,26,1).rules
    assert scenes(f.snow_arrival())==[26]
    f.mirror.apply_entry(entry(4,Q))
    assert not ret(f,Q,26).rules and not f.open
    f=make(5)
    for ok in (False,True):
        assert scenes(f.snow_arrival())==[26]
        op,=ret(f,Q,26).rules
        assert (op['op'],op['seq'],op['scene'],op['npc'],op['listener'],op['instance'],op['result'])==(
            'scene-finished',5,26,0,5020000,1062,1)
        assert not ret(f,Q,26).rules
        assert not scenes(ack(f,op,entry(255 if ok else 5,Q),ok))
    assert not f.snow_arrival()
    for args in ((),(0,),(1,1)):
        assert talk(f,Q,ALLY)==[27] and not ret(f,Q,27,*args).rules
    assert talk(f,Q,ALLY)==[27]
    op,=ret(f,Q,27,1).rules
    assert (op['op'],op['instance'],op['scene'],op['choice'])==('complete',ALLY,27,-1)
    ack(f,op)
    assert Q in f.mirror.completed


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        for key in (*SW,'OF_DUTY_COMBAT','OF_QUEST_VARS_SEED','OF_QUEST_VARS_COMPLETE'):
            with patch.dict(os.environ,{key:{'OF_QUEST_VARS_SEED':'off','OF_QUEST_VARS_COMPLETE':'first'}.get(key,'0')}):
                assert not make().plans.get(Q),key
        assert make().plans.get(Q)
        route()
        arrival()
        print('PASS 65611 dialogue, no local clear, host seq5 arrival, reload and report. CFC27 clear OPEN.')
