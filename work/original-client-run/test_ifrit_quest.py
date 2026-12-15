"""Offline Ifrit quest. Synthetic events, no service or saved character."""
import os
import struct
from threading import RLock
from types import SimpleNamespace
from unittest.mock import patch

import duty_finder as df
import qb_prompt as qb
import station_flow as st
from test_sastasha_quest import entry,flow,scenes

Q=65879
SW=dict(OF_QUEST_TRIAL=str(Q),OF_SCENES_NEW='1',OF_DUTY='1',OF_QUEST_BATTLE='instance',
        OF_QB_PROMPT='1',OF_QB45='1',OF_QUEST_EOBJ='1',OF_QUEST_EOBJ_SPAWN='1',
        OF_ROOM_WARP='1',OF_QUEST_VARS='1')


def make(zone,seq=0,done=(65808,),level=20):
    return flow(zone,seq,done,level,Q)


def talk(f,site):
    return scenes(f.on_talk((1<<32)|site,Q))


def ret(f,scene,*args):
    return f.on_scene_return(Q,scene,0,[*args,0,0])


def guide(f,handler=1900561,site=4374408):
    return f.on_talk((1<<32)|site,handler).rules


def battle(case):
    f=make(145,2)
    sent=[]
    b=SimpleNamespace(evflow=f,lock=RLock(),free=[8],next_id=50001,a=SimpleNamespace(territory=145),
                      in_world=True,zoning=False,c=SimpleNamespace(ipc=lambda *a,**kw:None),
                      link=SimpleNamespace(send=lambda **m:sent.append(m)),L=lambda msg:None)
    assert st.spawn_objects(b)==1 and not st.spawn_objects(b)
    start=f.on_talk(50001,Q)
    assert scenes(start)==[8],start.notes
    if case!='unchecked':
        p=struct.pack('<H2x5I',9003,1,11 if case=='kind' else 10,45,0,0)
        assert qb.on_client_trigger(b,p)
        if case=='kind':
            assert not sent and not f.open
            return
        query,=sent
        assert (query['op'],query['npc'],query['eobj'],query['instance'],query['seq'],query['scene'],
                query['questBattleId'])==('battle-check',0,2001592,4092602,2,8,45)
        assert qb.on_client_trigger(b,p) and len(sent)==1
        assert qb.on_rules(b,dict(type='quest-result',op='battle-check',ctx=query['ctx'],accepted=case!='refused'))
        if case=='stale':
            f.mirror.apply_entry(entry(3,Q))
    result=ret(f,8,int(case!='cancel'))
    assert not scenes(result)
    if case!='yes':
        assert not result.rules and not f.open,case
        return
    op,=result.rules
    assert (op['op'],op['npc'],op['eobj'],op['instance'],op['seq'],op['scene'],
            op['questBattleId'])==('battle-enter',0,2001592,4092602,2,8,45)
    assert f.mirror.active[Q]['seq']==2 and not ret(f,8,1).rules


def test():
    for key in (*SW,'OF_DUTY_COMBAT'):
        with patch.dict(os.environ,{key:'0'}):
            assert not make(212).plans.get(Q),key
    for change in [dict(OF_QB_BIND='strict'),dict(OF_QB_WIRE='seq=early'),dict(OF_QB_WIRE='noenemies')]:
        with patch.dict(os.environ,change):
            assert not make(212).plans.get(Q)
    f=make(212)
    assert f.plans.get(Q) and qb.quest_served(Q)
    binding=st.instance_quests()[Q]
    party=binding['scriptAllies']
    assert len(party)==4
    for index in range(4):
        broken=dict(binding,scriptAllies=party[:index]+party[index+1:])
        with patch.object(st,'instance_quests',return_value={Q:broken}):
            assert not qb.quest_served(Q) and not make(212).plans.get(Q),index
    for change in (dict(name=' '),dict(param=''),dict(role='damage'),dict(wave=2),
                   dict(position=[0,1]),dict(position=[0,1,float('inf')]),dict(yaw=float('nan'))):
        assert not qb.battle_entry_served(dict(binding,scriptAllies=[dict(party[0],**change),*party[1:]])),change
    for field in ('promptActors','requestKind','enemies','resultSequence','promptScene','levelSync','scriptAllies'):
        assert not qb.battle_entry_served({k:v for k,v in binding.items() if k!=field}),field
    assert not talk(make(212,level=19),4170055) and not talk(make(212,done=()),4170055)
    assert talk(f,4170055)==[0] and not ret(f,0,0).rules
    assert talk(f,4170055)==[0]
    accept,=ret(f,0,1).rules
    assert (accept['op'],accept['instance'],accept['seq'],accept['scene'])==('accept',4170055,0,0)
    assert scenes(f.on_rules(dict(type='quest-result',ctx=accept['ctx'],op='accept',questId=Q,
                                  accepted=True,entry=entry(1,Q))))==[1]
    assert not ret(f,1).rules
    for seq,zone,site,scene in [(1,145,4163974,2),(3,146,4154609,14),(5,145,4184530,40)]:
        f=make(zone,seq)
        assert not talk(f,site+1)
        assert talk(f,site)==[scene],seq
        f.mirror.apply_entry(entry(4,Q))
        assert not ret(f,scene).rules
        f=make(zone,seq)
        assert talk(f,site)==[scene]
        op,=ret(f,scene).rules
        assert (op['op'],op['instance'],op['seq'],op['scene'])==('talk',site,seq,scene)
    for case in ('unchecked','kind','cancel','stale','refused','yes'):
        battle(case)
    f=make(146,4)
    assert not talk(f,4154609) and not talk(make(145,4),4184530)
    for wrong in (854624,721668,1900547):
        assert not guide(f,wrong)
    assert not guide(f,site=4374410) and not guide(make(146,3)) and not guide(make(145,4))
    assert guide(f)==[dict(type='trial-duty-guide',cfc=56)] and not f.open
    sent=[]
    b=SimpleNamespace(evflow=f,link=SimpleNamespace(send=lambda **m:sent.append(m)))
    assert not df.register_guide(b,56,set()) and not df.register_guide(b,56,{'finder','finder-auto'})
    assert df.register_guide(b,56,{'finder'}) and not df.register_guide(b,56,{'finder'})
    assert len(sent)==1 and sent[0]['op']=='register' and sent[0]['cfc']==56
    assert f.mirror.active[Q]['seq']==4
    f=make(212,255)
    assert talk(f,4147225)==[51] and not ret(f,51,0).rules
    assert talk(f,4147225)==[51]
    done=ret(f,51,1)
    assert not scenes(done)
    op,=done.rules
    assert (op['op'],op['instance'],op['scene'],op['choice'])==('complete',4147225,51,-1)
    ack=f.on_rules(dict(type='quest-result',op='complete',ctx=op['ctx'],questId=Q,accepted=True,
                        completeFlag=True,cleared=True))
    assert scenes(ack)==[52],ack.notes
    assert not ret(f,52).rules and not f.open
    print('PASS 65879: QB45 gate, cancellation and stale replies, manual CFC56, report and cutscene')


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True),patch.object(qb,'TIMERS',False):
        test()
