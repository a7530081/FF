"""65620 synthetic host states only. No victory or duty completion is generated."""
import os
import json
from types import SimpleNamespace
from unittest.mock import patch

import bridge_front as bf
from test_beacon import accept,ack
from test_companies import talk,ret
from test_sastasha_quest import DATA,entry,flow,scenes

Q,GIVER,ALLY,GUARD,REPORT=65620,4725177,5036018,5041719,5036060
SW=dict(OF_QUEST_TRIAL=str(Q),OF_ICE='1',OF_SCENES_NEW='1',OF_DUTY='1',OF_QUEST_VARS='1')


def make(seq=0,zone=155,done=(65618,),level=50):
    return flow(zone,seq,done,level,Q)


def route():
    assert not talk(make(zone=351,done=[]),Q,GIVER) and not talk(make(zone=351,level=49),Q,GIVER)
    accept(make(zone=351),Q,GIVER,entry(1,Q))
    f=make(1)
    assert talk(f,Q,ALLY)==[2] and not ret(f,Q,3).rules and not f.open
    for status,raw in ((0,[1,0,0]),(0,[]),(0x32,[0,0])):
        assert talk(f,Q,ALLY)==[2] and scenes(ret(f,Q,2))==[3]
        assert not f.on_scene_return(Q,3,status,raw).rules and not f.open
    assert talk(f,Q,ALLY)==[2]
    mid=ret(f,Q,2)
    assert not mid.rules and scenes(mid)==[3]
    op,=ret(f,Q,3).rules
    assert (op['op'],op['seq'],op['previousScene'],op['scene'],op['instance'])==('talk',1,2,3,ALLY)
    assert not ret(f,Q,3).rules and not scenes(ack(f,op,entry(2,Q)))
    for seq,site,scene in ((2,ALLY,5),(3,GUARD,7)):
        assert talk(f,Q,site)==[scene] and not ret(f,Q,scene,1).rules
        assert talk(f,Q,site)==[scene]
        op,=ret(f,Q,scene).rules
        assert (op['op'],op['seq'],op['instance'],op['scene'],op['result'])==('talk',seq,site,scene,1)
        assert not ret(f,Q,scene).rules and not scenes(ack(f,op,entry(seq+1,Q)))
    assert f.plans.step(Q,4)['dutyClearCfcId']==79
    assert not f.ice_arrival() and not ret(f,Q,12).rules
    for site in (GUARD,ALLY,REPORT):
        assert not talk(f,Q,site) and not f.open
    inside=make(5)
    with patch.object(inside.table,'territory',377):
        assert not inside.ice_arrival()


def sync(seq):
    f=make()
    received=[]
    bridge=SimpleNamespace(evflow=None,evmirror=f.mirror,_events_on=lambda:True,_events_build=lambda:f,
                           _events_spawn=lambda:None,_events_apply=received.append,_world_gates=lambda m:None,
                           c=SimpleNamespace(ipc=lambda *a,**k:None),_patch_503=lambda payload:payload)
    for _ in range(2):
        bf.BridgeConn.r_quest_state(bridge,dict(active=[entry(seq,Q)],completed=[65618],level=50))
    assert [scenes(step) for step in received]==([[12]] if seq==5 else [])
    return f


def arrival():
    assert not sync(4).ice_arrival()
    f=sync(5)
    assert not f.ice_arrival() and not f.on_scene_return(Q,12,53,[0,0]).rules
    assert not talk(f,Q,REPORT)
    assert scenes(f.ice_arrival())==[12] and not ret(f,Q,12,1).rules
    assert scenes(f.ice_arrival())==[12]
    f.mirror.apply_entry(entry(4,Q))
    assert not ret(f,Q,12).rules and not f.open
    f=make(5)
    for ok in (False,True):
        assert scenes(f.ice_arrival())==[12]
        op,=ret(f,Q,12).rules
        assert (op['op'],op['seq'],op['scene'],op['npc'],op['listener'],op['instance'],op['result'])==(
            'scene-finished',5,12,0,5020000,377,1)
        assert not ret(f,Q,12).rules
        assert not scenes(ack(f,op,entry(255 if ok else 5,Q),ok))
    assert not f.ice_arrival()
    for args in ((),(0,),(1,1)):
        assert talk(f,Q,REPORT)==[13] and not ret(f,Q,13,*args).rules
    assert talk(f,Q,REPORT)==[13]
    op,=ret(f,Q,13,1).rules
    assert (op['op'],op['instance'],op['scene'],op['choice'])==('complete',REPORT,13,-1)
    ack(f,op)
    assert Q in f.mirror.completed


def followups():
    q=65622
    doc=json.loads((DATA.parent/'story/scenes/65622.json').read_bytes())
    for n in (2,6):
        steps=next(s['steps'] for s in doc['scenes'] if s['scene']==n)
        assert [s['method'] for s in steps if s['method'] in ('FadeIn','FadeOut')][-1]=='FadeOut'
    f=flow(155,0,[Q],50,q)
    accept(f,q,REPORT,entry(1,q))
    for site,scene,nxt in ((5033541,2,2),(4261335,6,255)):
        assert talk(f,q,site)==[scene]
        op,=ret(f,q,scene).rules
        assert op['op']=='talk' and not scenes(ack(f,op,entry(nxt,q)))
    assert talk(f,q,5419594)==[9]
    op,=ret(f,q,9,1,0).rules
    assert op['op']=='complete'
    ack(f,op)
    assert q in f.mirror.completed
    q=65623
    accept(flow(155,0,[65622],50,q),q,5032850,entry(255,q))
    f=flow(351,255,[65622],50,q)
    assert talk(f,q,GIVER)==[3]
    op,=ret(f,q,3,1,0).rules
    assert op['op']=='complete'
    ack(f,op)
    assert q in f.mirror.completed


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        for key in (*SW,'OF_DUTY_COMBAT','OF_QUEST_VARS_SEED','OF_QUEST_VARS_COMPLETE'):
            with patch.dict(os.environ,{key:{'OF_QUEST_VARS_SEED':'off','OF_QUEST_VARS_COMPLETE':'first'}.get(key,'0')}):
                assert not make().plans.get(Q),key
        assert make().plans.get(Q)
        route()
        arrival()
        followups()
        print('PASS 65620 621 -> 5, no local clear, host seq5 623 and reward, 65622/3. CFC79 and fades OPEN.')
