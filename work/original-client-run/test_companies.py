"""Offline company choices, crash ranges and prompted rescue battles."""
import os
import struct
from threading import RLock
from types import SimpleNamespace
from unittest.mock import patch

import bridge_front as bf
import event_flow as ev
import qb_prompt as qb
import range_flow as rg
import station_flow as st
from test_sastasha_quest import entry,flow,scenes

ROUTES={
    66216:(4148860,132,3975025,152,4126642,4126725,6,46,19),
    66217:(4148862,128,4058244,135,4126868,4126875,6,48,20),
    66218:(4148861,130,3643460,140,4126799,4126792,13,47,18)}
SW=dict(OF_QUEST_TRIAL='66216,66217,66218',OF_SCENES_NEW='1',OF_ROOM_WARP='1',OF_QUEST_VARS='1',
        OF_QUEST_RANGE='1',OF_QUEST_RANGE_FALLBACK='1',OF_DUTY='1',OF_QUEST_BATTLE='instance',
        OF_QB_PROMPT='1',OF_QB46='1',OF_QB47='1',OF_QB48='1')


def talk(f,q,site):
    return scenes(f.on_talk((1<<32)|site,q))


def ret(f,q,scene,*args):
    return f.on_scene_return(q,scene,0,[*args,0,0])


def make(q,zone,seq=0,done=(66047,)):
    return flow(zone,seq,done,20,q)


def rescue(q,case):
    _,_,_,zone,row,site,scene,battle,_=ROUTES[q]
    f=make(q,zone,2)
    sent=[]
    b=SimpleNamespace(evflow=f,lock=RLock(),a=SimpleNamespace(territory=zone),in_world=True,zoning=False,
                      link=SimpleNamespace(send=lambda **m:sent.append(m)),L=lambda s:None,
                      c=SimpleNamespace(ipc=lambda *a,**k:None),_events_rules=lambda m:f.on_rules(m))
    assert not talk(f,q,site)
    pos=next(r['centre'] for r in rg.RangeTable.load().rows if r['levelRow']==row and r['questId']==q)
    rg.on_pos(b,(0,0,0),1)
    assert not sent
    if case=='yes':
        rg.on_client(b,434,struct.pack('<II3f',row,q,*pos)+bytes(4))
        assert len(sent)==1 and sent[0]['source']=='client'
        bf.BridgeConn.r_quest_result(b,dict(type='quest-result',questId=q,ctx=0,op='range',accepted=False))
        sent.clear()
    for now in (2,4,6):
        rg.on_pos(b,pos,now)
    assert sent==[dict(type='quest-op',questId=q,op='range',seq=2,ctx=0,levelRow=row,source='server-pos')],sent
    assert not talk(f,q,site)
    credit=entry(2,q)
    credit['vars'][1]=16
    f.on_rules(dict(type='quest-result',op='range',ctx=0,questId=q,accepted=True,entry=credit))
    rg.on_pos(b,pos,9)
    assert len(sent)==1
    sent.clear()
    assert talk(f,q,site)==[scene],(q,case)
    if case!='unchecked':
        payload=struct.pack('<H2x5I',9003,1,11 if case=='wrong' else 10,battle,0,0)
        assert qb.on_client_trigger(b,payload)
        if case=='wrong':
            assert not sent and not f.open
            return
        check,=sent
        assert (check['op'],check['questId'],check['seq'],check['scene'],check['instance'],check['questBattleId'])==(
            'battle-check',q,2,scene,site,battle)
        assert qb.on_client_trigger(b,payload) and len(sent)==1
        assert qb.on_rules(b,dict(type='quest-result',op='battle-check',ctx=check['ctx'],accepted=case!='refused'))
    if case=='stale':
        f.mirror.apply_entry(entry(2,q))
    step=ret(f,q,scene,int(case!='cancel'))
    if case!='yes':
        assert not step.rules and not f.open,(q,case)
        return
    op,=step.rules
    assert (op['op'],op['questId'],op['seq'],op['npc'],op['instance'],op['scene'],op['questBattleId'])==(
        'battle-enter',q,2,check['npc'],site,scene,battle)
    assert f.mirror.active[q]['seq']==2


def test():
    for key in ('OF_QUEST_TRIAL','OF_ROOM_WARP','OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_RANGE',
                'OF_QUEST_RANGE_FALLBACK','OF_DUTY','OF_QUEST_BATTLE','OF_QB_PROMPT'):
        with patch.dict(os.environ,{key:'off'}):
            assert all(not make(q,212).plans.get(q) for q in ROUTES),key
    for q,(issuer,city,office,zone,row,site,scene,battle,report) in ROUTES.items():
        for change in ({'OF_QB%d'%battle:'0'},dict(OF_QB_BIND='strict'),dict(OF_QB_WIRE='seq=early'),dict(OF_QB_WIRE='noenemies')):
            with patch.dict(os.environ,change):
                assert not make(q,212).plans.get(q),(q,change)
        binding=st.instance_quests()[q]
        for field in ('scriptAllies','enemies','scriptWaves','promptActors','requestKind','levelSync'):
            assert not qb.battle_entry_served({k:v for k,v in binding.items() if k!=field}),field
        party=binding['scriptAllies']
        for i in range(3):
            assert not qb.battle_entry_served(dict(binding,scriptAllies=party[:i]+party[i+1:]))
        for change in (dict(role='damage'),dict(bnpcNameId=1),dict(wave=2),dict(position=[0,0,float('nan')])):
            assert not qb.battle_entry_served(dict(binding,scriptAllies=[dict(party[0],**change),*party[1:]]))
        assert not talk(make(q,212,done=()),q,issuer)
        f=make(q,212)
        assert qb.quest_served(q) and f.plans.get(q),q
        for other in ROUTES:
            if other!=q:
                assert not talk(f,q,ROUTES[other][0])
        assert talk(f,q,issuer)==[0] and not ret(f,q,0,0).rules
        assert talk(f,q,issuer)==[0]
        op,=ret(f,q,0,1).rules
        assert (op['op'],op['instance'],op['scene'],op['seq'])==('accept',issuer,0,0)
        f.on_rules(dict(type='quest-result',ctx=op['ctx'],accepted=True,questId=q,op='accept',entry=entry(1,q)))
        assert not any(ev._available(f.plans,f.mirror,r) for r in ROUTES)
        f=make(q,city,1)
        assert talk(f,q,office)==[1]
        op,=ret(f,q,1).rules
        assert (op['op'],op['instance'],op['seq'],op['scene'])==('talk',office,1,1)
        for case in ('unchecked','wrong','refused','cancel','stale','yes'):
            rescue(q,case)
        f=make(q,city,255)
        assert talk(f,q,office)==[report] and not ret(f,q,report,0).rules
        assert talk(f,q,office)==[report]
        op,=ret(f,q,report,1).rules
        assert (op['op'],op['instance'],op['scene'],op['choice'])==('complete',office,report,-1)
        f.on_rules(dict(type='quest-result',ctx=op['ctx'],questId=q,op='complete',accepted=True,cleared=True,completeFlag=True))
        assert not any(ev._available(f.plans,f.mirror,r) for r in ROUTES)
        assert [r+3 for r in ROUTES if ev._available(f.plans,f.mirror,r+3)]==[q+3]
        assert talk(f,q+3,office)==[0]
        assert ret(f,q+3,0,1).rules[0]['op']=='accept'
        print('PASS company',q,'range',row,'QB',battle,'report and next',q+3)


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True),patch.object(qb,'TIMERS',False),patch.object(rg,'TIMERS',False):
        test()
