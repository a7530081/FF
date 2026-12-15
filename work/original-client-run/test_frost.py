"""66995 offline. One guarded range, two enemy receipts, two meetings at the ice wall."""
import os
from threading import RLock
from types import SimpleNamespace
from unittest.mock import patch
import bridge_front as bf
import range_flow as rg
from test_sastasha_quest import entry,flow,scenes
from test_beacon import accept,ack
from test_companies import talk,ret

Q,GIVER,KNIGHT,REPORT=66995,4261335,4867906,4264514
SW=dict.fromkeys(('OF_FROST','OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_RANGE','OF_QUEST_RANGE_FALLBACK',
                  'OF_QUEST_EVENT_ENEMIES'),'1')
SW['OF_QUEST_TRIAL']=str(Q)


def state(seq,started=0,kills=0):
    e=entry(seq,Q)
    if seq==3:
        e['counters']=dict(frostStarted=started,frostKills=kills)
        e['vars'][0]=kills
    return e


def make(seq=0,started=0,kills=0,done=(66994,),level=50):
    f=flow(156 if seq==255 else 155,0,done,level,Q)
    if seq:
        f.mirror.apply_entry(state(seq,started,kills))
    return f


def ambush(f):
    sent,posted=[],[]
    b=SimpleNamespace(evflow=f,lock=RLock(),in_world=True,zoning=False,a=SimpleNamespace(territory=155),
                      link=SimpleNamespace(send=lambda **kw:sent.append(kw)),_events_apply=posted.append,
                      L=lambda _:None,_events_rules=lambda msg:b.evflow.on_rules(msg))
    assert not talk(f,Q,4867900) and not talk(f,Q,KNIGHT)
    pos=(-701.4115,224.2313,-31.6625)
    rg.on_pos(b,(pos[0],pos[1]+8,pos[2]),0)
    rg.on_pos(b,(pos[0]+8,pos[1],pos[2]),1)
    assert not sent
    rg.on_pos(b,pos,2)
    rg.on_pos(b,pos,3)
    assert sent==[dict(type='quest-op',op='range',questId=Q,seq=3,levelRow=4867918,listener=5000000,
                       instance=4867918,scene=6,npc=0,result=1,source='server-pos',ctx=0)]
    response=dict(type='quest-result',questId=Q,ctx=0,op='range',accepted=False)
    bf.BridgeConn.r_quest_result(b,response)
    assert not posted
    rg.on_pos(b,pos,4)
    assert len(sent)==2
    response.update(accepted=True,entry=state(3,1))
    bf.BridgeConn.r_quest_result(b,response)
    bf.BridgeConn.r_quest_result(b,response)
    assert len(posted)==1 and scenes(posted[0])==[6] and not ret(f,Q,6).rules
    for n in range(2):
        b.evflow=f=make(3,1,n)
        rg.on_pos(b,pos,5+n)
        assert len(sent)==2 and not talk(f,Q,KNIGHT)
        assert f.mirror.active[Q]['vars'][0]==n
        nxt=state(4) if n else state(3,1,1)
        assert not scenes(f.on_rules(dict(type='quest-update',entry=nxt)))
        assert f.mirror.active[Q]['seq']==nxt['seq']
    return f


def visit(f,seq,site,scene,nxt):
    assert talk(f,Q,site)==[scene] and not ret(f,Q,scene,1).rules
    assert talk(f,Q,site)==[scene]
    if scene==18:
        moment=ret(f,Q,18)
        assert scenes(moment)==[19] and not moment.rules
        assert not f.on_scene_return(Q,19,53,[0,0]).rules
        assert talk(f,Q,site)==[18] and scenes(ret(f,Q,18))==[19]
    final=19 if scene==18 else scene
    op,=ret(f,Q,final).rules
    assert (op['op'],op['seq'],op['instance'],op['scene'],op['result'])==('talk',seq,site,scene,1)
    assert not ret(f,Q,final).rules and not scenes(ack(f,op,state(nxt)))


def route():
    assert not talk(make(done=[]),Q,GIVER) and not talk(make(level=49),Q,GIVER)
    f=make()
    accept(f,Q,GIVER,state(1))
    visit(f,1,4261568,2,2)
    visit(f,2,4867875,4,3)
    f=ambush(f)
    visit(f,4,KNIGHT,18,5)
    f=make(5)
    assert not talk(f,Q,4867875)
    visit(f,5,KNIGHT,29,6)
    visit(f,6,4261568,39,7)
    visit(f,7,GIVER,49,255)
    assert not talk(f,Q,GIVER)
    for choice in range(4):
        f=make(255)
        assert talk(f,Q,REPORT)==[51] and not ret(f,Q,51,1,4).rules
        assert talk(f,Q,REPORT)==[51]
        op,=ret(f,Q,51,1,choice).rules
        assert (op['op'],op['scene'],op['instance'],op['choice'],op['result'])==('complete',51,REPORT,choice,1)
        assert not ret(f,Q,51,1,choice).rules
        ack(f,op)
        assert Q in f.mirror.completed


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        for key in (*SW,'OF_QUEST_VARS_SEED','OF_QUEST_VARS_COMPLETE'):
            with patch.dict(os.environ,{key:{'OF_QUEST_VARS_SEED':'off','OF_QUEST_VARS_COMPLETE':'first'}.get(key,'0')}):
                assert not make().plans.get(Q),key
        assert make().plans.get(Q)
        route()
        print('PASS 66995 range, two kill updates, reload, 18->19, second talk 29, four choices')
