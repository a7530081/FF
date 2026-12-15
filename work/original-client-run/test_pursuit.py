"""Offline 69398 pursuit, ambush and QB13 retry."""
import os
import struct
from threading import RLock
from types import SimpleNamespace
from unittest.mock import patch

import event_flow as ev
import qb_prompt as qb
import station_flow as st
from test_companies import talk,ret
from test_sastasha_quest import entry,flow,scenes


Q=69398
BAR,FIRST,AMBUSH,LAST=1146551,4250806,4250811,4250774
SW=dict(OF_QUEST_TRIAL=str(Q),OF_QUEST_BATTLE='instance',OF_DUTY='1',OF_QB_PROMPT='1',
        OF_QB13='1',OF_QUEST_VARS='1',OF_QUEST_EVENT_ENEMIES='1',OF_SCENES_NEW='1')


def make(seq=0):
    return flow(153,seq,[66274],23,Q)


def ack(f,op,seq):
    update=dict(entry=entry(seq,op['questId'])) if seq else dict(cleared=True,completeFlag=True)
    return f.on_rules(dict(type='quest-result',questId=op['questId'],ctx=op['ctx'],op=op['op'],accepted=True,**update))


def prompt(case):
    f=make(4)
    sent=[]
    b=SimpleNamespace(evflow=f,lock=RLock(),a=SimpleNamespace(territory=153),in_world=True,zoning=False,
                      link=SimpleNamespace(send=lambda **m:sent.append(m)),L=lambda s:None,
                      c=SimpleNamespace(ipc=lambda *a,**k:None),_events_rules=lambda m:f.on_rules(m))
    assert not talk(f,Q,BAR)
    assert talk(f,Q,LAST)==[8]
    if case!='unchecked':
        packet=struct.pack('<H2x5I',9003,1,11 if case=='wrong' else 10,13,0,0)
        assert qb.on_client_trigger(b,packet)
        if case=='wrong':
            assert not sent and not f.open
            return
        check,=sent
        assert (check['op'],check['questId'],check['seq'],check['scene'],check['instance'],check['questBattleId'],
                check['npc'])==('battle-check',Q,4,8,LAST,13,1006203)
        assert qb.on_client_trigger(b,packet) and len(sent)==1
        assert qb.on_rules(b,dict(type='quest-result',op='battle-check',ctx=check['ctx'],accepted=case!='refused'))
    if case=='stale':
        f.mirror.apply_entry(entry(2,Q))
    step=ret(f,Q,8,int(case!='cancel'))
    if case not in ('lost','won'):
        assert not step.rules and not f.open,case
        return
    op,=step.rules
    assert (op['op'],op['questId'],op['seq'],op['npc'],op['instance'],op['scene'],op['questBattleId'])==(
        'battle-enter',Q,4,1006203,LAST,8,13)
    assert not ret(f,Q,8,1).rules and not scenes(ack(f,op,4))
    assert f.mirror.active[Q]['seq']==4 and not f.open
    if case=='won':
        f.on_rules(dict(type='quest-update',entry=entry(255,Q)))
    restored=make(f.mirror.active[Q]['seq'])
    if case=='lost':
        assert not talk(restored,Q,BAR) and talk(restored,Q,LAST)==[8]
        return
    assert not talk(restored,Q,LAST)
    assert talk(restored,Q,BAR)==[11] and not ret(restored,Q,11,0).rules
    assert talk(restored,Q,BAR)==[11]
    op,=ret(restored,Q,11,1,0).rules
    assert (op['op'],op['instance'],op['scene'],op['choice'])==('complete',BAR,11,-1)
    assert not ret(restored,Q,11,1,0).rules
    ack(restored,op,0)
    assert not talk(restored,Q,BAR) and Q in restored.mirror.completed



def hunt(started):
    return dict(entry(2,Q),counters=dict(pursuitStarted=started))


def test():
    for key in SW:
        with patch.dict(os.environ,{key:'off'}):
            assert not make().plans.get(Q),key
    for change in [dict(OF_QB_BIND='strict'),dict(OF_QB_WIRE='seq=early'),dict(OF_QB_WIRE='noenemies'),
                   dict(OF_QUEST_VARS_SEED='off')]:
        with patch.dict(os.environ,change):
            assert not make().plans.get(Q),change
    b=st.instance_quests()[Q]
    assert qb.battle_entry_served(b)
    for field in ('start','enemies','scriptAllies','scriptWaves','promptActors','requestKind','levelSync'):
        assert not qb.battle_entry_served({k:v for k,v in b.items() if k!=field}),field
    assert not qb.battle_entry_served(dict(b,scriptWaves=[b['scriptWaves'][0][::-1],b['scriptWaves'][1]]))
    allies=b['scriptAllies']
    for key,value in [('wave',1),('bnpcNameId',80),('param','wrong'),('position',[0,0,float('nan')])]:
        assert not qb.battle_entry_served(dict(b,scriptAllies=[*allies[:2],dict(allies[2],**{key:value}),*allies[3:]]))
    assert not qb.battle_entry_served(dict(b,scriptAllies=allies[:2]))
    f=make()
    f.mirror.completed.add(66276)
    assert ev._available(f.plans,f.mirror,Q)
    f.mirror.apply_entry(entry(1,66276))
    assert not talk(f,Q,BAR)
    f=make()
    assert talk(f,Q,BAR)==[0] and not ret(f,Q,0,0).rules
    assert talk(f,Q,BAR)==[0]
    op,=ret(f,Q,0,1).rules
    assert (op['op'],op['instance'],op['scene'])==('accept',BAR,0)
    assert scenes(ack(f,op,1))==[1] and not ret(f,Q,1).rules
    assert talk(f,Q,FIRST)==[2]
    op,=ret(f,Q,2).rules
    assert (op['op'],op['instance'],op['scene'])==('talk',FIRST,2)
    f.on_rules(dict(type='quest-result',questId=Q,ctx=op['ctx'],accepted=True,op='talk',entry=hunt(0)))
    assert not talk(f,Q,LAST)
    assert talk(f,Q,AMBUSH)==[3] and not ret(f,Q,3,1).rules
    assert talk(f,Q,AMBUSH)==[3]
    op,=ret(f,Q,3).rules
    assert (op['op'],op['seq'],op['instance'],op['scene'],op['result'])==('talk',2,AMBUSH,3,1)
    f.on_rules(dict(type='quest-result',questId=Q,ctx=op['ctx'],accepted=True,op='talk',entry=hunt(1)))
    assert not talk(f,Q,AMBUSH)
    f=make()
    f.mirror.apply_entry(hunt(1))
    assert not talk(f,Q,AMBUSH) and not talk(f,Q,LAST)
    f.on_rules(dict(type='quest-update',entry=entry(3,Q)))
    assert talk(f,Q,AMBUSH)==[6]
    op,=ret(f,Q,6).rules
    assert (op['op'],op['seq'],op['instance'],op['scene'])==('talk',3,AMBUSH,6)
    assert not scenes(ack(f,op,4)) and talk(f,Q,LAST)==[8]
    for case in ('unchecked','wrong','stale','cancel','refused','lost','won'):
        prompt(case)
    print('PASS 69398 ambush, checked prompt, reload, QB13 retry and reward')


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True),patch.object(qb,'TIMERS',False):
        test()
