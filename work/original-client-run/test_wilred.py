"""Offline 66318. Synthetic receipt snapshots, all clue orders and QB58 replay."""
import os
import struct
from itertools import permutations
from threading import RLock
from types import SimpleNamespace
from unittest.mock import patch

import qb_prompt as qb
import station_flow as st
from test_companies import talk,ret
from test_sastasha_quest import entry,flow,scenes

Q=66318
GIVER,LEADER=4251866,4253834
SITES=(4253205,4322405,4322409,4272326,4272327)
SW=dict.fromkeys(('OF_QB58','OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN',
                  'OF_QUEST_ALLOW_HANDOVER','OF_DUTY','OF_QB_PROMPT'),'1')
SW.update(OF_QUEST_TRIAL=str(Q),OF_QB58_NAMES='candidate',OF_QUEST_BATTLE='instance')


def state(seq,mask=0):
    e=entry(seq,Q)
    if seq==1:
        e['counters']=dict(wilredMask=mask)
        flags=[int(bool(mask&(1<<i))) for i in range(5)]
        e['vars'][:4]=[16*sum(flags)+flags[0],16*flags[1]+flags[2],
                      16*flags[3]+flags[4],16*flags[4]+flags[3]]
    if seq==2:
        e['vars'][1]=17
    return e


def make(seq=0,mask=0):
    f=flow(146,0,[66314],27,Q)
    if seq:
        f.mirror.apply_entry(state(seq,mask))
    return f


def ack(f,op,e=None,ok=True):
    update=dict(entry=e) if e else dict(cleared=True,completeFlag=True)
    return f.on_rules(dict(type='quest-result',questId=Q,ctx=op['ctx'],op=op['op'],accepted=ok,**update))


def prompt(case):
    f=make(3)
    sent=[]
    b=SimpleNamespace(evflow=f,lock=RLock(),a=SimpleNamespace(territory=146),in_world=True,zoning=False,
                      link=SimpleNamespace(send=lambda **m:sent.append(m)),L=lambda s:None,
                      c=SimpleNamespace(ipc=lambda *a,**k:None),_events_rules=lambda m:f.on_rules(m))
    assert not talk(f,Q,GIVER) and talk(f,Q,LEADER)==[13]
    if case!='unchecked':
        packet=struct.pack('<H2x5I',9003,1,11 if case=='wrong' else 10,58,0,0)
        assert qb.on_client_trigger(b,packet)
        if case=='wrong':
            assert not sent and not f.open
            return
        check,=sent
        assert (check['op'],check['questId'],check['seq'],check['scene'],check['instance'],check['questBattleId'],
                check['npc'])==('battle-check',Q,3,13,LEADER,58,1006230)
        assert qb.on_client_trigger(b,packet) and len(sent)==1
        assert qb.on_rules(b,dict(type='quest-result',op='battle-check',ctx=check['ctx'],accepted=case!='refused'))
    if case=='stale':
        f.mirror.apply_entry(state(2))
    step=ret(f,Q,13,int(case!='cancel'))
    if case not in ('lost','won'):
        assert not step.rules and not f.open,case
        return
    op,=step.rules
    assert (op['op'],op['questId'],op['seq'],op['npc'],op['instance'],op['scene'],op['questBattleId'])==(
        'battle-enter',Q,3,1006230,LEADER,13,58)
    assert not ret(f,Q,13,1).rules and not scenes(ack(f,op,state(3)))
    if case=='won':
        f.on_rules(dict(type='quest-update',entry=state(255)))
    restored=make(f.mirror.active[Q]['seq'])
    if case=='lost':
        assert not talk(restored,Q,GIVER) and talk(restored,Q,LEADER)==[13]
        return
    assert not talk(restored,Q,LEADER)
    assert talk(restored,Q,GIVER)==[22] and not ret(restored,Q,22,0).rules
    for i in range(4):
        f=make(255)
        for args in ((1,),(1,4)):
            assert talk(f,Q,GIVER)==[22] and not ret(f,Q,22,*args).rules
        assert talk(f,Q,GIVER)==[22]
        op,=ret(f,Q,22,1,i).rules
        assert (op['op'],op['instance'],op['scene'],op['choice'])==('complete',GIVER,22,i)
        assert not ret(f,Q,22,1,i).rules
        ack(f,op)
        assert Q in f.mirror.completed


def clues():
    f=make()
    assert talk(f,Q,GIVER)==[0] and not ret(f,Q,0,0).rules
    assert talk(f,Q,GIVER)==[0]
    op,=ret(f,Q,0,1).rules
    assert (op['op'],op['instance'],op['scene'])==('accept',GIVER,0)
    assert scenes(ack(f,op,state(1)))==[90] and not ret(f,Q,90).rules
    for order in permutations(range(5)):
        f.mirror.apply_entry(state(1))
        mask=0
        for i in order:
            assert not talk(f,Q,GIVER)
            assert talk(f,Q,SITES[i])==[i+2],(order,i)
            op,=ret(f,Q,i+2).rules
            assert (op['op'],op['scene'],op['instance'],op['result'])==(
                'talk' if i<3 else 'interact',i+2,SITES[i],1)
            assert not op.get('eventItem')
            mask|=1<<i
            assert not scenes(ack(f,op,state(2) if mask==31 else state(1,mask)))
            assert not talk(f,Q,SITES[i])
        assert talk(f,Q,GIVER)==[10] and not ret(f,Q,10,0).rules
    f=make(1,8)
    removed=[]
    b=SimpleNamespace(evflow=f,in_world=True,zoning=False,a=SimpleNamespace(territory=146),
                      free=[1,2,3],next_id=0x40000001,c=SimpleNamespace(ipc=lambda *a,**kw:None),
                      L=lambda _:None,send=lambda name,payload,src:removed.append((name,src)))
    assert st.spawn_objects(b)==1 and not st.spawn_objects(b)
    aid=f.table.entity_of['eobj',SITES[4]]
    assert scenes(f.on_talk(aid,Q))==[6]
    f.mirror.apply_entry(state(1,24))
    assert not ret(f,Q,6).rules and not st.spawn_objects(b) and removed==[('DeleteActor',aid)]
    f=make(2)
    assert not talk(f,Q,LEADER)
    for args in ((),(1,0),(0,)):
        assert talk(f,Q,GIVER)==[10] and not ret(f,Q,10,*args).rules
    assert talk(f,Q,GIVER)==[10] and not scenes(ack(f,ret(f,Q,10,1).rules[0],state(2),False))
    assert talk(f,Q,GIVER)==[10]
    op,=ret(f,Q,10,1).rules
    assert op['items']==[dict(eventItemId=n,count=1) for n in (2000974,2000973)]
    assert (op['op'],op['raw'],op['result'],op['instance'],op['scene'])==('hand-over',[1],1,GIVER,10)
    assert not ret(f,Q,10,1).rules
    assert scenes(ack(f,op,state(3)))==[11] and not ret(f,Q,11).rules
    assert not talk(f,Q,GIVER)


def run():
    for key in SW:
        with patch.dict(os.environ,{key:'off'}):
            assert not make().plans.get(Q),key
    for change in [dict(OF_QB_BIND='strict'),dict(OF_QB_WIRE='seq=early'),dict(OF_QB_WIRE='noenemies'),
                   dict(OF_QUEST_VARS_COMPLETE='first'),dict(OF_QUEST_VARS_SEED='off'),
                   dict(OF_QB_WIRE='names=candidate',OF_QB58_NAMES='')]:
        with patch.dict(os.environ,change):
            assert not make().plans.get(Q),change
    b=st.instance_quests()[Q]
    assert qb.battle_entry_served(b)
    for key in ('start','scriptAllies','protectedAllyLevelRow','scriptWaves','promptActors','enemies'):
        assert not qb.battle_entry_served({k:v for k,v in b.items() if k!=key})
    assert not qb.battle_entry_served(dict(b,scriptWaves=[b['scriptWaves'][0][::-1],*b['scriptWaves'][1:]]))
    assert not qb.battle_entry_served(dict(b,enemies=b['enemies'][:-1]+[dict(b['enemies'][-1],status='bound')]))
    clues()
    for case in ('unchecked','wrong','stale','cancel','refused','lost','won'):
        prompt(case)
    print('PASS 66318 120 clue orders, map and dagger, QB58 checks, defeat, reload and four rewards')


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True),patch.object(qb,'TIMERS',False):
        run()
