"""66894 offline. ActionResult 953 for medicine remains a carrier hypothesis."""
import json
import os
import struct
from threading import RLock
from types import SimpleNamespace
from unittest.mock import patch
import bridge_front as bf
import range_flow as rg
from test_sastasha_quest import DATA,entry,flow,scenes
from test_beacon import accept,ack
from test_companies import talk,ret

Q=66894
HOST,PATIENT=4266613,4628572
BODIES=(4628578,4628579)
SW=dict.fromkeys(('OF_SCOUTS','OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_RANGE','OF_QUEST_RANGE_FALLBACK',
                  'OF_QUEST_EVENT_ENEMIES','OF_QUEST_ALLOW_HANDOVER','OF_QUEST_REPORT_TRADE'),'1')
SW['OF_QUEST_TRIAL']=str(Q)


def state(seq,mask=0,started=0,kills=0,paid=False):
    e=entry(seq,Q)
    if seq==1:
        e['vars'][1]=16
    if seq==2:
        e.update(counters=dict(scoutsStarted=started,scoutsKills=kills))
    if seq==3:
        e.update(counters=dict(scoutsMask=mask))
        if mask:
            e['vars'][:2]=[1,16]
    if seq==255:
        e['vars'][1]=0 if paid else 32
        e['reportTradeConfirmed']=1006614 if paid else 0
    return e


def make(e=None,done=(66892,),level=50):
    f=flow(138,0,done,level,Q)
    if e:
        f.mirror.apply_entry(e)
    return f


def use(f,site=PATIENT,item=2001214,value=1):
    return f.on_client(953,struct.pack('<QIIB7x',(1<<32)|site,Q,item,value))


def treatment():
    doc=json.loads((DATA.parent/'story/scenes/66894.json').read_bytes())
    assert not any(s.get('method') in ('FadeOut','WhiteFadeOut') for row in doc['scenes'] for s in row['steps'])
    for key in (*SW,'OF_QUEST_VARS_SEED','OF_QUEST_VARS_COMPLETE'):
        with patch.dict(os.environ,{key:{'OF_QUEST_VARS_SEED':'off','OF_QUEST_VARS_COMPLETE':'first'}.get(key,'0')}):
            assert not make().plans.get(Q),key
    assert not talk(make(done=[]),Q,HOST) and not talk(make(level=49),Q,HOST)
    f=make()
    f.mirror.apply_entry(entry(1,66893))
    assert not talk(f,Q,HOST)
    f=make()
    accept(f,Q,HOST,state(1))
    notes=[]
    b=SimpleNamespace(link=True,L=notes.append,evflow=f)
    for kind in (2,8):
        packet=struct.pack('<BBxxIHHH2xQI',0,kind,2001214,1,0,0,(1<<32)|PATIENT,0)
        assert bf.BridgeConn._item_action(b,473,packet)==(kind==2)
        assert 'SCOUTS 473 type=%d' % kind in notes[-1]
    for args in ((),(1,),(2001214,)):
        assert talk(f,Q,PATIENT)==[2] and not use(f).rules
        assert not ret(f,Q,2,*args).rules and not f.open
    assert not use(f,item=2001215).rules and not use(f,site=HOST).rules and not use(f,value=0).rules
    assert not use(make(entry(1,Q))).rules
    for ok in (False,True):
        op,=use(f).rules
        assert (op['op'],op['seq'],op['scene'],op['instance'],op['npc'],op['eventItem'],op['result'])==(
            'interact',1,3,PATIENT,1008683,2001214,1)
        assert not use(f).rules
        assert scenes(ack(f,op,state(2 if ok else 1),ok))==([3] if ok else [])
    assert not ret(f,Q,3).rules and not use(f).rules and not f.open


def ambush():
    f=make(state(2))
    sent,posted=[],[]
    b=SimpleNamespace(evflow=f,lock=RLock(),in_world=True,zoning=False,a=SimpleNamespace(territory=138),
                      link=SimpleNamespace(send=lambda **kw:sent.append(kw)),_events_apply=posted.append,
                      L=lambda _:None,_events_rules=lambda msg:b.evflow.on_rules(msg))
    assert not talk(f,Q,4628584) and not talk(f,Q,BODIES[0])
    pos=(-450.853,-41.902,-238.767)
    rg.on_pos(b,(pos[0],pos[1]+2,pos[2]),1)
    assert not sent
    rg.on_pos(b,pos,2)
    rg.on_pos(b,pos,3)
    assert sent==[dict(type='quest-op',op='range',questId=Q,seq=2,levelRow=4628585,listener=5000000,
                       instance=4628585,scene=5,npc=0,result=1,source='server-pos',ctx=0)]
    response=dict(type='quest-result',questId=Q,ctx=0,op='range',accepted=False)
    bf.BridgeConn.r_quest_result(b,response)
    assert not posted
    rg.on_pos(b,pos,4)
    assert len(sent)==2
    response.update(accepted=True,entry=state(2,started=1))
    bf.BridgeConn.r_quest_result(b,response)
    bf.BridgeConn.r_quest_result(b,response)
    assert len(posted)==1 and scenes(posted[0])==[5] and not ret(f,Q,5).rules
    for n in range(3):
        b.evflow=f=make(state(2,started=1,kills=n))
        rg.on_pos(b,pos,5+n)
        assert len(sent)==2 and not talk(f,Q,BODIES[0])
        f.on_rules(dict(type='quest-update',entry=state(3) if n==2 else state(2,started=1,kills=n+1)))


def recover():
    for first in (0,1):
        mask=0
        for i in (first,1-first):
            f=make(state(3,mask))
            if mask:
                assert not f.on_talk((1<<32)|BODIES[first],Q).rules
            for ok in (False,True):
                step=f.on_talk((1<<32)|BODIES[i],Q)
                assert not scenes(step)
                op,=step.rules
                assert (op['op'],op['seq'],op['scene'],op['instance'],op['npc'],op['result'])==(
                    'talk',3,-1,BODIES[i],1008684+i,1)
                assert not f.on_talk((1<<32)|BODIES[i],Q).rules
                nxt=state(255) if mask else state(3,1<<i)
                assert not scenes(ack(f,op,nxt if ok else state(3,mask),ok)) and not f.open
            mask|=1<<i


def deliver():
    f=make(state(255))
    for args in ((),(0,),(1,0)):
        assert talk(f,Q,HOST)==[16] and not ret(f,Q,16,*args).rules
    for paid in (False,True):
        assert talk(f,Q,HOST)==[16]
        op,=ret(f,Q,16,1).rules
        assert (op['op'],op['scene'],op['eventItem'],op['raw'])==('hand-over',16,2001215,[1])
        assert op['items']==[dict(eventItemId=2001215,count=2)]
        assert scenes(ack(f,op,state(255,paid=paid)))==([17] if paid else [])
    assert not ret(f,Q,17,0).rules
    for choice in range(4):
        f=make(state(255,paid=True))
        for args in ((1,),(1,4),(1,0xffffffff)):
            assert talk(f,Q,HOST)==[17] and not ret(f,Q,17,*args).rules
        assert talk(f,Q,HOST)==[17]
        op,=ret(f,Q,17,1,choice).rules
        assert (op['op'],op['scene'],op['instance'],op['choice'])==('complete',17,HOST,choice)
        assert not ret(f,Q,17,1,choice).rules
        ack(f,op)
        assert Q in f.mirror.completed


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        treatment()
        ambush()
        recover()
        deliver()
        print('PASS 66894 inferred 953 use, ambush, two no-scene orders, two-item trade and four choices')
