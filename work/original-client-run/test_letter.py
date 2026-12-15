"""Offline sylph letter and existing merchant conversations, no services or saves."""
import os
import struct
from itertools import permutations
from types import SimpleNamespace
from unittest.mock import patch

import bridge_front as bf
import room_warp as warp
from test_companies import talk,ret
from test_sastasha_quest import entry,flow,scenes

Q,S=66280,66282
ELDER,LEADER,GUIDE,RECEIVER=1146516,1141151,3985698,4259223
SW=dict.fromkeys(('OF_SYLPH_LETTER','OF_QUEST_EMOTE','OF_SCENES_NEW','OF_QUEST_VARS',
                  'OF_QUEST_REPORT_TRADE','OF_QUEST_ALLOW_HANDOVER','OF_ROOM_WARP'),'1')
SW['OF_QUEST_TRIAL']='66280,66282'


def make(q,zone,seq=0):
    return flow(zone,seq,[{Q:66279,S:Q,66283:S,66284:66283}[q]],24,q)


def ack(f,op,e=None):
    update=dict(entry=e) if e else dict(cleared=True,completeFlag=True)
    return f.on_rules(dict(type='quest-result',questId=op['questId'],ctx=op['ctx'],op=op['op'],accepted=True,**update))


def accept(q,zone,site):
    f=make(q,zone)
    assert talk(f,q,site)==[0] and not ret(f,q,0,0).rules
    assert talk(f,q,site)==[0]
    op,=ret(f,q,0,1).rules
    assert (op['op'],op['scene'],op['instance'])==('accept',0,site)
    assert scenes(ack(f,op,entry(1,q)))==[1] and not ret(f,q,1).rules
    return f


def lookout():
    f=accept(Q,152,ELDER)
    b=object.__new__(bf.BridgeConn)
    msgs=[]
    b.evflow=f
    b.in_world,b.zoning,b.player=True,False,1
    b.L=lambda _:None
    b.send=lambda *a,**kw:None
    b.rules_id=lambda _:None
    b.link=SimpleNamespace(send=lambda **m:msgs.append(m))
    b._e19_trigger(struct.pack('<H2xIIII4xQ',500,22,0,0,0,0))
    assert msgs==[dict(type='emote',emote=22,target=None)]
    assert f.mirror.active[Q]['seq']==1 and not f.open
    ready=dict(entry(255,Q),vars=[0,16,0,0,0,0])
    update=dict(type='quest-update',entry=ready)
    assert scenes(f.on_rules(update))==[3]
    assert not f.on_client(994,struct.pack('<QIH2x',0,Q,22)).packets
    assert not ret(f,Q,3).rules and not scenes(f.on_rules(update))
    f=make(Q,132)
    f.mirror.apply_entry(ready)
    assert talk(f,Q,LEADER)==[7] and not ret(f,Q,7,0).rules
    assert talk(f,Q,LEADER)==[7]
    op,=ret(f,Q,7,1).rules
    assert (op['op'],op['scene'],op['eventItem'],op['instance'])==('hand-over',7,2000596,LEADER)
    assert op['items']==[dict(eventItemId=2000596,count=1)]
    paid=dict(entry(255,Q),reportTradeConfirmed=1000168)
    assert scenes(ack(f,op,paid))==[8] and not ret(f,Q,8,0).rules
    f=make(Q,132)
    f.mirror.apply_entry(paid)
    assert talk(f,Q,LEADER)==[8]
    op,=ret(f,Q,8,1).rules
    assert (op['op'],op['scene'],op['choice'])==('complete',8,-1)
    ack(f,op)
    assert Q in f.mirror.completed


def sands():
    accept(S,132,LEADER)
    f=make(S,140,1)
    assert talk(f,S,GUIDE)==[2]
    op,=ret(f,S,2).rules
    assert (op['op'],op['scene'],op['instance'])==('talk',2,GUIDE)
    ack(f,op,entry(2,S))
    assert not f.letter_arrival()
    for zone,site,handler,row,required in ((140,4148333,852117,131088,[]),(212,4146647,852119,131090,[66045])):
        sent=[]
        b=SimpleNamespace(a=SimpleNamespace(territory=zone),in_world=True,zoning=False,
                          link=SimpleNamespace(send=lambda **m:sent.append(m)),L=lambda _:None)
        rec,_,_=warp.lookup(warp.RoomTable.load(),zone,(1<<32)|site,handler)
        assert rec['destTerritory']==212 and rec['requiredQuestsEnforced']==required
        warp.on_client(b,766,struct.pack('<QI4x',(1<<32)|site,handler))
        assert len(sent)==1 and sent[0]['warpRow']==row
    f=make(S,212,2)
    assert scenes(f.letter_arrival())==[3] and not f.letter_arrival()
    assert not f.on_scene_return(S,3,53,[0,0]).rules
    assert talk(f,S,RECEIVER)==[3] and not ret(f,S,3,1).rules
    f=make(S,212,2)
    assert scenes(f.letter_arrival())==[3]
    op,=ret(f,S,3).rules
    assert (op['op'],op['seq'],op['scene'],op['listener'],op['instance'],op['result'])==(
            'scene-finished',2,3,5020000,96,1)
    assert not ret(f,S,3).rules
    ack(f,op,entry(255,S))
    assert not f.letter_arrival()
    assert talk(f,S,RECEIVER)==[4]
    op,=ret(f,S,4,1).rules
    assert (op['op'],op['instance'],op['choice'])==('complete',RECEIVER,-1)
    ack(f,op)
    assert S in f.mirror.completed


def merchants():
    for zone,seq,site,scene in ((212,0,RECEIVER,0),(130,1,4101490,1),(145,255,4250571,2)):
        f=make(66283,zone,seq)
        assert talk(f,66283,site)==[scene]
        op,=ret(f,66283,scene,*([1] if seq!=1 else [])).rules
        assert op['op']=={0:'accept',1:'talk',255:'complete'}[seq]
        ack(f,op,entry(1 if not seq else 255,66283) if seq!=255 else None)
    q=66284
    f=make(q,145)
    assert talk(f,q,4250571)==[0]
    op,=ret(f,q,0,1).rules
    assert scenes(ack(f,op,entry(1,q)))==[1]
    assert not ret(f,q,1).rules
    for order in permutations(range(3)):
        f=make(q,145,1)
        done=set()
        for i in order:
            site,scene=4250572+i,2+2*i
            assert talk(f,q,site)==[scene]
            op,=ret(f,q,scene).rules
            assert (op['op'],op['npc'])==('talk',1006204+i)
            done.add(i)
            e=entry(1 if len(done)<3 else 255,q)
            if len(done)<3:
                e['vars'][:2]=[len(done)*16+int(0 in done),16*int(1 in done)+int(2 in done)]
            ack(f,op,e)
            if len(done)<3:
                assert talk(f,q,site)==[scene+1] and not ret(f,q,scene+1).rules
        assert talk(f,q,4250571)==[8]
        op,=ret(f,q,8,1,0).rules
        assert op['op']=='complete'
        ack(f,op)
        assert q in f.mirror.completed


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        for key in (*SW,'OF_QUEST_VARS_SEED'):
            if key!='OF_ROOM_WARP':
                with patch.dict(os.environ,{key:'off'}):
                    assert not make(Q,152).plans.get(Q) and not make(S,132).plans.get(S)
        lookout()
        sands()
        merchants()
        print('PASS letter, lookout, room doors, arrival, re-login, 66283 and six merchant orders')
