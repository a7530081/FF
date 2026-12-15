"""Two field ambushes, one letter and 24 interview orders. No live connection."""
import os
from itertools import permutations
from unittest.mock import patch
from test_companies import talk,ret
from test_sastasha_quest import entry,flow,scenes

SW=dict.fromkeys(('OF_AMBUSH','OF_QUEST_VARS','OF_QUEST_EVENT_ENEMIES','OF_SCENES_NEW',
                  'OF_QUEST_ALLOW_HANDOVER','OF_QUEST_REPORT_TRADE'),'1')
SW['OF_QUEST_TRIAL']='66311,66314'
GIVER,HOST,SCOUT=2366523,4251866,4251868


def make(q,e=None):
    zone=153 if q==66311 or (q==66312 and not e) else 146
    f=flow(zone,0,[q-1],27,q)
    if e:
        f.mirror.apply_entry(e)
    return f


def ack(f,op,e=None,ok=True):
    update=dict(entry=e) if e else dict(cleared=True,completeFlag=True)
    return f.on_rules(dict(type='quest-result',questId=op['questId'],ctx=op['ctx'],op=op['op'],accepted=ok,**update))


def offer(q,site,e):
    f=make(q)
    assert talk(f,q,site)==[0] and not ret(f,q,0,0).rules
    assert talk(f,q,site)==[0]
    op,=ret(f,q,0,1).rules
    assert op['op']=='accept'
    if q!=66313:
        assert (op['instance'],op['scene'])==(site,0)
    assert scenes(ack(f,op,e))==([] if q==66311 else [1])
    if q!=66311:
        assert not ret(f,q,1).rules
    return f


def state(q,started=0,mask=0):
    return dict(entry(3 if q==66311 else 1,q),counters=dict(ambushStarted=started,ambushMask=mask))


def ambush(q,site,head,seq,recipient,count):
    f=offer(q,GIVER if q==66311 else SCOUT,entry(1,q) if q==66311 else state(q))
    if q==66311:
        for i,npc in ((1,4255714),(2,GIVER)):
            assert talk(f,q,npc)==[i]
            op,=ret(f,q,i).rules
            assert (op['op'],op['scene'],op['instance'])==('talk',i,npc)
            ack(f,op,entry(2,q) if i==1 else state(q))
    assert talk(f,q,site)==[head] and not ret(f,q,head,1).rules
    assert talk(f,q,site)==[head] and not f.on_scene_return(q,head,53,[0,0]).rules
    assert talk(f,q,site)==[head]
    f.mirror.apply_entry(state(q,1))
    assert not ret(f,q,head).rules and not f.open
    f=make(q,state(q))
    assert talk(f,q,site)==[head]
    op,=ret(f,q,head).rules
    assert (op['op'],op['seq'],op['scene'],op['instance'],op['result'])==('talk',seq,head,site,1)
    assert not ret(f,q,head).rules
    ack(f,op,state(q,1))
    assert not talk(f,q,site)
    for mask in ((0,) if q==66311 else (1,2)):
        f=make(q,state(q,1,mask))
        assert not talk(f,q,site) and not talk(f,q,recipient)
        f.on_rules(dict(type='quest-update',entry=entry(seq+1,q)))
        assert talk(f,q,site)==[head+1]
        op,=ret(f,q,head+1).rules
        assert (op['op'],op['seq'],op['scene'],op['instance'])==('talk',seq+1,head+1,site)
        ack(f,op,entry(255,q))
    for choice in range(count):
        f=make(q,entry(255,q))
        for args in ((),(0,),(1,),(1,count)):
            assert talk(f,q,recipient)==[head+2] and not ret(f,q,head+2,*args).rules
        assert talk(f,q,recipient)==[head+2]
        op,=ret(f,q,head+2,1,choice).rules
        assert (op['op'],op['choice'],op['instance'])==('complete',choice,recipient)
        ack(f,op)
        assert q in f.mirror.completed


def letter():
    q=66312
    ready=dict(entry(255,q),vars=[0,16,0,0,0,0])
    paid=dict(entry(255,q),reportTradeConfirmed=1006215)
    offer(q,GIVER,ready)
    f=make(q,ready)
    assert talk(f,q,HOST)==[2] and not ret(f,q,2,0).rules
    assert talk(f,q,HOST)==[2]
    op,=ret(f,q,2,1).rules
    assert op['items']==[dict(eventItemId=2000614,count=1)]
    assert (op['op'],op['eventItem'],op['instance'],op['result'])==('hand-over',2000614,HOST,1)
    assert not scenes(ack(f,op,ready,False))
    assert talk(f,q,HOST)==[2] and scenes(ack(f,ret(f,q,2,1).rules[0],paid))==[3]
    assert not ret(f,q,3,0).rules
    f=make(q,paid)
    assert talk(f,q,HOST)==[3]
    op,=ret(f,q,3,1).rules
    assert (op['op'],op['choice'],op['instance'])==('complete',-1,HOST)
    ack(f,op)
    assert q in f.mirror.completed


def interviews():
    q=66313
    offer(q,HOST,entry(1,q))
    for order in permutations(range(4)):
        f=make(q,entry(1,q))
        done=set()
        for i in order:
            site=(4251884,4251887,4251956,4251957)[i]
            assert talk(f,q,site)==[2+i]
            op,=ret(f,q,2+i).rules
            assert (op['op'],op['npc'])==('talk',1006221+i)
            done.add(i)
            e=entry(255 if len(done)==4 else 1,q)
            if len(done)<4:
                e['vars'][:3]=[16*len(done)+int(0 in done),16*int(1 in done)+int(2 in done),16*int(3 in done)]
            ack(f,op,e)
            if len(done)<4:
                assert not talk(f,q,site)
        assert talk(f,q,HOST)==[6]
        op,=ret(f,q,6,1,order[0]%3).rules
        assert op['op']=='complete'
        ack(f,op)
        assert q in f.mirror.completed


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        for key in (*SW,'OF_QUEST_VARS_SEED','OF_QUEST_VARS_COMPLETE'):
            with patch.dict(os.environ,{key:'first' if key=='OF_QUEST_VARS_COMPLETE' else 'off'}):
                assert not make(66311).plans.get(66311) and not make(66314).plans.get(66314)
        ambush(66311,4255747,3,3,GIVER,3)
        letter()
        interviews()
        ambush(66314,4253223,2,1,HOST,4)
        print('PASS ambushes 66311/66314, reload, 66312 single letter and 24 interviews')
