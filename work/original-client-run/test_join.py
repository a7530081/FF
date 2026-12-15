"""66335-37 offline handoff. Synthetic authoritative updates, no live battle or duty."""
import os
from types import SimpleNamespace
from threading import RLock
from unittest.mock import patch
import range_flow as rg
import bridge_front as bf
import station_flow as st
import duty_finder as df
from test_sastasha_quest import flow,entry,scenes
from test_beacon import accept,ack
from test_companies import talk,ret
from test_floating import SW as FLOATING,report

J,T,M=66335,66336,66337
SW=dict(FLOATING,OF_QUEST_TRIAL='66337,66335,66336,66322,66323',OF_QUEST_RANGE='1',
        OF_QUEST_RANGE_FALLBACK='1',OF_DUTY_MANOR_TRIAL='1',OF_DUTY='1')


def make(zone=154,e=None,done=(66322,66323)):
    f=flow(zone,0,done,28,J)
    if e:
        f.mirror.apply_entry(e)
    return f


def item(q,seq,paid=0):
    return dict(entry(seq,q),vars=[0,0 if paid else 16,0,0,0,0],reportTradeConfirmed=paid)


def trade(f,q,site,seq,head,next_entry):
    for args in ((),(0,),(1,0)):
        assert talk(f,q,site)==[head],(q,site,head)
        assert not ret(f,q,head,*args).rules
    for ok in (False,True):
        assert talk(f,q,site)==[head]
        op,=ret(f,q,head,1).rules
        value=2000861 if q==J else 2000630
        assert (op['op'],op['scene'],op['seq'],op['instance'],op['eventItem'],op['raw'],op['result'])==(
            'hand-over',head,seq,site,value,[1],1)
        assert op['items']==[dict(eventItemId=value,count=1)]
        assert not ret(f,q,head,1).rules
        assert scenes(ack(f,op,next_entry if ok else item(q,seq),ok))==([head+1] if ok else [])
    assert not ret(f,q,head+1,*([0] if seq==255 else [])).rules


def join():
    for done in ((),(66322,),(66323,)):
        assert not talk(make(done=done),J,4256812)
    f=make()
    initial=dict(entry(1,J),counters=dict(joinStarted=0))
    accept(f,J,4256812,initial)
    assert not talk(f,J,4300021) and not talk(f,J,4311912)
    sent,posted=[],[]
    b=SimpleNamespace(evflow=f,lock=RLock(),in_world=True,zoning=False,a=SimpleNamespace(territory=154),
                      link=SimpleNamespace(send=lambda **kw:sent.append(kw)),_events_apply=posted.append,
                      L=lambda _:None,_events_rules=lambda msg:f.on_rules(msg))
    pos=(-302.319,-51.323,330.458)
    rg.on_pos(b,(0,0,0),1)
    rg.on_pos(b,(pos[0]+3.5,pos[1]+2,pos[2]),1.5)
    assert not sent
    rg.on_pos(b,pos,2)
    rg.on_pos(b,pos,3)
    assert sent==[dict(type='quest-op',op='range',questId=J,seq=1,levelRow=4299594,listener=5000000,
                       instance=4299594,scene=2,npc=0,result=1,source='server-pos',ctx=0)]
    response=dict(type='quest-result',questId=J,ctx=0,op='range',accepted=False)
    bf.BridgeConn.r_quest_result(b,response)
    assert not posted
    rg.on_pos(b,pos,4)
    assert len(sent)==2
    response.update(accepted=True,entry=dict(entry(1,J),counters=dict(joinStarted=1)))
    bf.BridgeConn.r_quest_result(b,response)
    bf.BridgeConn.r_quest_result(b,response)
    assert len(posted)==1 and scenes(posted[0])==[2] and not ret(f,J,2).rules
    assert talk(f,J,4300021)==[3]
    dead=dict(response['entry'],vars=[1,0,0,0,0,0])
    f.on_rules(dict(type='quest-update',entry=dead))
    assert not ret(f,J,3).rules
    f=make(e=dead)
    assert not talk(f,J,4311912) and talk(f,J,4300021)==[3] and not ret(f,J,3,1).rules
    assert talk(f,J,4300021)==[3]
    op,=ret(f,J,3).rules
    assert (op['op'],op['npc'],op['instance'],op['scene'],op['result'])==('talk',1007541,4300021,3,1)
    ack(f,op,item(J,255))
    assert not talk(f,J,4300021)
    paid=item(J,255,1002780)
    trade(f,J,3656535,255,7,paid)
    report(make(e=paid),J,3656535,8)


def button():
    accept(make(done=[J]),T,3656535,item(T,1))
    for zone,seq,site,head,nxt in [(132,1,1140490,2,2),(132,2,1141124,4,3),(133,3,1141267,6,255),
                                   (133,255,4258824,8,255)]:
        f=make(zone,item(T,seq),[J])
        trade(f,T,site,seq,head,item(T,nxt,1006263 if seq==255 else 0))
    report(make(133,item(T,255,1006263),[J]),T,4258824,9)


def manor():
    accept(make(133,done=[T]),M,4258824,entry(1,M))
    f=make(148,entry(1,M),[T])
    b=SimpleNamespace(evflow=f,in_world=True,zoning=False,a=SimpleNamespace(territory=148),
                      free=[1,2],next_id=0x40000001,c=SimpleNamespace(ipc=lambda *a,**kw:None),
                      L=lambda _:None,send=lambda *a,**kw:None)
    assert st.spawn_objects(b)==1 and not st.spawn_objects(b)
    assert talk(f,M,4273865)==[3] and not ret(f,M,3,1).rules
    assert scenes(f.on_talk(f.table.entity_of['eobj',4273865],M))==[3]
    op,=ret(f,M,3).rules
    assert (op['op'],op['scene'],op['eobj'],op['instance'],op['result'])==('interact',3,2001999,4273865,1)
    ack(f,op,entry(2,M))
    assert not st.spawn_objects(b) and ('eobj',4273865) not in f.table.entity_of
    assert f.plans.step(M,2)['dutyClearCfcId']==6 and not f.manor_arrival()
    sent=[]
    b.link=SimpleNamespace(send=lambda **kw:sent.append(kw))
    b.lock=RLock()
    request=bytes(26)+bytes([6])+bytes(13)
    assert df.on_client(b,df.C_QUEUE_DUTIES,request,{'finder'})
    assert not df.on_client(b,df.C_QUEUE_DUTIES,request,{'finder'})
    assert sent==[dict(type='duty-op',ctx=df.FINDER_CTX,op='register',cfc=6)]
    inside=make(133,entry(3,M),[T])
    assert not inside.manor_arrival()
    inside.table.territory=1040  # No ambient NPC table for this duty.
    assert not inside.manor_arrival()
    received=[]
    b=SimpleNamespace(evflow=None,evmirror=f.mirror,_events_on=lambda:True,_events_build=lambda:f,
                      _events_spawn=lambda:None,_events_apply=received.append,_world_gates=lambda m:None,
                      c=SimpleNamespace(ipc=lambda *a,**k:None),_patch_503=lambda payload:payload)
    for _ in range(2):
        bf.BridgeConn.r_quest_state(b,dict(active=[entry(3,M)],completed=[T],level=28))
    assert len(received)==1 and scenes(received[0])==[4]
    assert not f.on_scene_return(M,4,53,[0,0]).rules
    f=make(148,entry(3,M),[T])
    assert scenes(f.manor_arrival())==[4] and not ret(f,M,4,1).rules
    assert scenes(f.manor_arrival())==[4]
    op,=ret(f,M,4).rules
    assert (op['op'],op['scene'],op['listener'],op['instance'],op['result'])==('scene-finished',4,5020000,1040,1)
    ack(f,op,entry(4,M))
    assert not f.manor_arrival()
    f=make(133,entry(4,M),[T])
    assert talk(f,M,4258824)==[5]
    op,=ret(f,M,5).rules
    assert (op['op'],op['seq'],op['scene'],op['instance'])==('talk',4,5,4258824)
    ack(f,op,entry(255,M))
    report(make(212,entry(255,M),[T]),M,4259223,6)


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        for key in ('OF_FLOATING','OF_QUEST_RANGE','OF_QUEST_RANGE_FALLBACK','OF_QUEST_EVENT_ENEMIES'):
            with patch.dict(os.environ,{key:'0'}):
                assert not make().plans.get(J),key
        for key in ('OF_DUTY_MANOR_TRIAL','OF_DUTY','OF_DUTY_COMBAT','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN'):
            with patch.dict(os.environ,{key:'0'}):
                assert not make().plans.get(M),key
        join()
        button()
        manor()
        print('PASS 66335 dual prerequisite, range, recovery via NPC, 66336 four trades, 66337 CFC6 gate and return')
