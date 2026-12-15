"""Offline Claxio candidate gate, checked prompt, reload and follow-up."""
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


Q=66260
ELDER,SPEAKER,CLAXIO=1146516,3775547,3853930
SW=dict(OF_QUEST_TRIAL=str(Q),OF_QUEST_BATTLE='instance',OF_DUTY='1',OF_QB_PROMPT='1',
        OF_QB57='1',OF_QB57_NAMES='candidate',OF_SCENES_NEW='1')


def make(seq=0):
    return flow(152,seq,[66255],22,Q)


def ack(f,op,seq):
    update=dict(entry=entry(seq,op['questId'])) if seq else dict(cleared=True,completeFlag=True)
    return f.on_rules(dict(type='quest-result',questId=op['questId'],ctx=op['ctx'],op=op['op'],accepted=True,**update))


def prompt(case):
    f=make(3)
    sent=[]
    b=SimpleNamespace(evflow=f,lock=RLock(),a=SimpleNamespace(territory=152),in_world=True,zoning=False,
                      link=SimpleNamespace(send=lambda **m:sent.append(m)),L=lambda s:None,
                      c=SimpleNamespace(ipc=lambda *a,**k:None),_events_rules=lambda m:f.on_rules(m))
    assert not talk(f,Q,ELDER)
    assert talk(f,Q,CLAXIO)==[4]
    if case!='unchecked':
        packet=struct.pack('<H2x5I',9003,1,11 if case=='wrong' else 10,57,0,0)
        assert qb.on_client_trigger(b,packet)
        if case=='wrong':
            assert not sent and not f.open
            return
        check,=sent
        assert (check['op'],check['questId'],check['seq'],check['scene'],check['instance'],check['questBattleId'],
                check['npc'])==('battle-check',Q,3,4,CLAXIO,57,1002998)
        assert qb.on_client_trigger(b,packet) and len(sent)==1
        assert qb.on_rules(b,dict(type='quest-result',op='battle-check',ctx=check['ctx'],accepted=case!='refused'))
    if case=='stale':
        f.mirror.apply_entry(entry(2,Q))
    step=ret(f,Q,4,int(case!='cancel'))
    if case not in ('lost','won'):
        assert not step.rules and not f.open,case
        return
    op,=step.rules
    assert (op['op'],op['questId'],op['seq'],op['npc'],op['instance'],op['scene'],op['questBattleId'])==(
        'battle-enter',Q,3,1002998,CLAXIO,4,57)
    assert not ret(f,Q,4,1).rules and not scenes(ack(f,op,3))
    assert f.mirror.active[Q]['seq']==3 and not f.open
    if case=='won':
        f.on_rules(dict(type='quest-update',entry=entry(255,Q)))
    restored=make(f.mirror.active[Q]['seq'])
    if case=='lost':
        assert not talk(restored,Q,ELDER) and talk(restored,Q,CLAXIO)==[4]
        return
    assert not talk(restored,Q,CLAXIO)
    assert talk(restored,Q,ELDER)==[11] and not ret(restored,Q,11,0).rules
    assert talk(restored,Q,ELDER)==[11]
    op,=ret(restored,Q,11,1,0).rules
    assert (op['op'],op['instance'],op['scene'],op['choice'])==('complete',ELDER,11,-1)
    assert not ret(restored,Q,11,1,0).rules
    ack(restored,op,0)
    assert not talk(restored,Q,ELDER) and ev._available(restored.plans,restored.mirror,66261)


def follow():
    q=66261
    assert not talk(flow(152,0,[66255],22,q),q,ELDER)
    for zone,seq,site,head,action,nxt in [(152,0,ELDER,0,'accept',1),(132,1,1141151,2,'talk',2),
                                         (148,2,1317444,3,'talk',255),(153,255,1146551,4,'complete',0)]:
        f=flow(zone,seq,[Q],22,q)
        assert talk(f,q,site)==[head],(zone,site,seq)
        op,=ret(f,q,head,*([1] if seq in (0,255) else [])).rules
        assert op['op']==action
        assert scenes(ack(f,op,nxt))==([1] if not seq else [])
        if not seq:
            assert not ret(f,q,1).rules
        if not nxt:
            assert q in f.mirror.completed and not f.open
    print('PASS 66261 follow-up through four areas')


def test():
    follow()
    for key in SW:
        with patch.dict(os.environ,{key:'off'}):
            assert not make().plans.get(Q),key
    for change in [dict(OF_QB_BIND='strict'),dict(OF_QB_WIRE='seq=early'),dict(OF_QB_WIRE='noenemies'),
                   dict(OF_QB_WIRE='names=candidate',OF_QB57_NAMES='')]:
        with patch.dict(os.environ,change):
            assert not make().plans.get(Q),change
    b=st.instance_quests()[Q]
    assert qb.battle_entry_served(b)
    for field in ('start','enemies','scriptAllies','scriptWaves','promptActors','requestKind','levelSync'):
        assert not qb.battle_entry_served({k:v for k,v in b.items() if k!=field}),field
    assert not qb.battle_entry_served(dict(b,start=dict(b['start'],yaw=float('nan'))))
    assert not qb.battle_entry_served(dict(b,scriptWaves=[b['scriptWaves'][0][::-1],*b['scriptWaves'][1:]]))
    assert not qb.battle_entry_served(dict(b,enemies=b['enemies'][:-1]+[
        dict(b['enemies'][-1],candidate=dict(b['enemies'][-1]['candidate'],bnpcNameId=68))]))
    f=make()
    assert not talk(flow(152,0,[],22,Q),Q,ELDER)
    assert talk(f,Q,ELDER)==[0] and not ret(f,Q,0,0).rules
    assert talk(f,Q,ELDER)==[0]
    op,=ret(f,Q,0,1).rules
    assert (op['op'],op['seq'],op['instance'],op['scene'])==('accept',0,ELDER,0)
    assert scenes(ack(f,op,1))==[90] and not ret(f,Q,90).rules
    for seq,site in [(1,SPEAKER),(2,ELDER)]:
        assert not talk(f,Q,CLAXIO)
        assert talk(f,Q,site)==[seq+1]
        op,=ret(f,Q,seq+1).rules
        assert (op['op'],op['seq'],op['instance'],op['scene'])==('talk',seq,site,seq+1)
        assert not scenes(ack(f,op,seq+1))
    for case in ('unchecked','wrong','stale','cancel','refused','lost','won'):
        prompt(case)
    print('PASS 66260 candidate-only QB57, prompt checks, retry, reload and report')


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True),patch.object(qb,'TIMERS',False):
        test()
