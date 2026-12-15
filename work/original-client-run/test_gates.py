"""66895 offline only. Alternative routes and the end of scene 1 await live evidence."""
import os
from threading import RLock
from types import SimpleNamespace
from unittest.mock import patch
import bridge_front as bf
import range_flow as rg
import event_flow as ev
from test_sastasha_quest import entry,flow,scenes
from test_beacon import accept,ack
from test_companies import talk,ret

Q=66895
HOST,CONTACT,REPORT=4266613,4628697,4629167
SW=dict.fromkeys(('OF_GATES','OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_RANGE','OF_QUEST_RANGE_FALLBACK',
                  'OF_QUEST_EVENT_ENEMIES'),'1')
SW['OF_QUEST_TRIAL']=str(Q)


def state(seq,site=0,kills=0):
    e=entry(seq,Q)
    if seq in (1,2,3):
        e['counters']=dict(gateRange=site,gateKills=kills)
    return e


def make(seq=0,site=0,kills=0,done=(66894,),level=50):
    f=flow(138,0,done,level,Q)
    if seq:
        f.mirror.apply_entry(state(seq,site,kills))
    return f


def approach(seq,site,scene,total):
    f=make(seq)
    sent,posted=[],[]
    b=SimpleNamespace(evflow=f,lock=RLock(),in_world=True,zoning=False,a=SimpleNamespace(territory=138),
                      link=SimpleNamespace(send=lambda **kw:sent.append(kw)),_events_apply=posted.append,
                      L=lambda _:None,_events_rules=lambda msg:b.evflow.on_rules(msg))
    points={r['levelRow']:r['centre'] for r in rg.armed(rg.RangeTable.load(),f.mirror,138) if r['questId']==Q}
    pos=points[site]
    assert not talk(f,Q,CONTACT)
    rg.on_pos(b,(pos[0],pos[1]+4,pos[2]),1)
    assert not sent
    rg.on_pos(b,pos,2)
    for p in points.values():
        rg.on_pos(b,p,3)
    assert sent==[dict(type='quest-op',op='range',questId=Q,seq=seq,levelRow=site,listener=5000000,
                       instance=site,scene=scene,npc=0,result=1,source='server-pos',ctx=0)]
    response=dict(type='quest-result',questId=Q,ctx=0,op='range',accepted=False)
    bf.BridgeConn.r_quest_result(b,response)
    assert not posted
    rg.on_pos(b,pos,4)
    assert len(sent)==2
    response.update(accepted=True,entry=state(seq,site))
    bf.BridgeConn.r_quest_result(b,response)
    bf.BridgeConn.r_quest_result(b,response)
    assert len(posted)==1 and scenes(posted[0])==[scene] and not ret(f,Q,scene).rules
    for n in range(total):
        b.evflow=f=make(seq,site,n)
        assert f.mirror.active[Q]['gateKills']==n
        for p in points.values():
            rg.on_pos(b,p,5+n)
        assert len(sent)==2 and not talk(f,Q,CONTACT)
        nxt=state(seq+1) if n==total-1 else state(seq,site,n+1)
        f.on_rules(dict(type='quest-update',entry=nxt))
        assert f.mirror.active[Q]['seq']==nxt['seq']


def dialogue():
    assert not talk(make(),Q,HOST)
    with patch.object(ev,'_UNVERIFIED_TERMINAL_FADE',frozenset()):
        assert not talk(make(done=[]),Q,HOST) and not talk(make(level=49),Q,HOST)
        accept(make(),Q,HOST,state(1))
    f=make(4)
    assert not talk(f,Q,4628701) and not talk(f,Q,REPORT)
    assert talk(f,Q,CONTACT)==[43] and not f.on_scene_return(Q,43,53,[0,0]).rules
    assert talk(f,Q,CONTACT)==[43]
    op,=ret(f,Q,43).rules
    assert (op['op'],op['seq'],op['scene'],op['instance'],op['result'])==('talk',4,43,CONTACT,1)
    assert not ret(f,Q,43).rules and not scenes(ack(f,op,state(255)))
    for choice in range(3):
        f=make(255)
        for args in ((),(0,),(1,),(1,3),(1,0xffffffff)):
            assert talk(f,Q,REPORT)==[50] and not ret(f,Q,50,*args).rules
        assert talk(f,Q,REPORT)==[50]
        op,=ret(f,Q,50,1,choice).rules
        assert (op['op'],op['scene'],op['instance'],op['choice'])==('complete',50,REPORT,choice)
        assert not ret(f,Q,50,1,choice).rules
        ack(f,op)
        assert Q in f.mirror.completed


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        for key in (*SW,'OF_QUEST_VARS_SEED','OF_QUEST_VARS_COMPLETE'):
            with patch.dict(os.environ,{key:{'OF_QUEST_VARS_SEED':'off','OF_QUEST_VARS_COMPLETE':'first'}.get(key,'0')}):
                assert not make().plans.get(Q),key
        assert make().plans.get(Q)
        dialogue()
        for case in ((1,4628666,2,2),(1,4628667,5,2),(2,4628668,15,4),(2,4628669,20,4),(3,4628672,32,3)):
            approach(*case)
        print('PASS 66895 five approaches, alternative locks, retry, reload, three choices. Scene 1 replay only; 44 excluded.')
