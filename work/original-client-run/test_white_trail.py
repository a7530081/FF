"""66728 offline. Scene 4 simulation only. No measured fade recovery on this NPC."""
import os
from threading import RLock
from types import SimpleNamespace
from unittest.mock import patch
import bridge_front as bf
import range_flow as rg
from test_sastasha_quest import flow,entry,scenes
from test_beacon import accept,ack
from test_companies import talk,ret
from test_floating import report

Q=66728
SW=dict.fromkeys(('OF_WHITE_TRAIL','OF_QUEST_RANGE','OF_QUEST_EVENT_ENEMIES','OF_SCENES_NEW','OF_QUEST_VARS'),'1')
SW['OF_QUEST_TRIAL']=str(Q)
RANGES={2:(4502916,4,0),3:(4502918,9,3),4:(4502919,14,1),5:(4502920,19,2),6:(4502921,24,4)}


def state(seq,started=0,kills=0):
    e=entry(seq,Q)
    if 3<=seq<=6:
        e['counters']=dict(trailStarted=started,trailKills=kills)
    return e


def make(seq=0,started=0,kills=0,done=(66727,),level=50):
    f=flow(140 if 2<=seq<=7 else 212,0,done,level,Q)
    if seq:
        f.mirror.apply_entry(state(seq,started,kills))
    return f


def bridge(f):
    sent,posted,notes=[],[],[]
    b=SimpleNamespace(evflow=f,lock=RLock(),in_world=True,zoning=False,a=SimpleNamespace(territory=140),
                      link=SimpleNamespace(send=lambda **kw:sent.append(kw)),_events_apply=posted.append,
                      L=notes.append,_events_rules=lambda msg:b.evflow.on_rules(msg),content_requests=[])
    # Use the real content gate. This actor has no live Finder subscription.
    b._refresh_content=lambda:bf.BridgeConn._refresh_content(b)
    b.link.request_content=b.content_requests.append
    return b,sent,posted,notes


def visit(f,seq,site,head,nxt):
    assert talk(f,Q,site)==[head] and not ret(f,Q,head,1).rules
    assert talk(f,Q,site)==[head]
    op,=ret(f,Q,head).rules
    assert (op['op'],op['seq'],op['instance'],op['scene'],op['result'])==('talk',seq,site,head,1)
    assert not ret(f,Q,head).rules
    assert not scenes(ack(f,op,state(nxt)))


def cylinder(f,seq):
    rows=rg.armed(rg.RangeTable.load(),f.mirror,140)
    point,=[r for r in rows if rg.key_of(r)==(Q,seq,RANGES[seq][0])]
    return rows,point['centre']


def first():
    f=make(2)
    b,sent,posted,notes=bridge(f)
    rows,pos=cylinder(f,2)
    assert not talk(f,Q,4502880)
    rg.on_pos(b,pos,0)
    rg.on_pos(b,pos,100)
    assert not sent and not posted and not f.open and any('FadeOut' in n for n in notes)
    assert not rg._white_trail(b,rows,(0,0,0),offline=True)
    assert scenes(rg._white_trail(b,rows,pos,offline=True))==[4]
    assert not f.on_scene_return(Q,4,53,[0,0]).rules
    assert scenes(rg._white_trail(b,rows,pos,offline=True))==[4]
    assert not ret(f,Q,4,1).rules
    assert scenes(rg._white_trail(b,rows,pos,offline=True))==[4]
    op,=ret(f,Q,4).rules
    assert (op['op'],op['seq'],op['scene'],op['levelRow'],op['listener'],op['result'])==('range',2,4,4502916,5000000,1)
    assert not ret(f,Q,4).rules
    assert not scenes(ack(f,op,state(3))) and not f.open


def raid(seq):
    site,scene,total=RANGES[seq]
    f=make(seq)
    b,sent,posted,notes=bridge(f)
    rows,pos=cylinder(f,seq)
    assert not talk(f,Q,4504923)
    rg.on_pos(b,(pos[0],pos[1]+10,pos[2]),0)
    assert not sent
    rg.on_pos(b,pos,1)
    rg.on_pos(b,pos,2)
    assert sent==[dict(type='quest-op',op='range',questId=Q,seq=seq,levelRow=site,instance=site,listener=5000000,
                       npc=0,result=1,scene=scene,source='server-pos',ctx=0)],(sent,notes)
    reply=dict(type='quest-result',questId=Q,ctx=0,op='range',accepted=False)
    bf.BridgeConn.r_quest_result(b,reply)
    assert not posted and not b.content_requests and len(sent)==1
    rg.on_pos(b,pos,3)
    assert len(sent)==2
    reply.update(accepted=True,entry=state(seq,1))
    bf.BridgeConn.r_quest_result(b,reply)
    bf.BridgeConn.r_quest_result(b,reply)
    assert not b.content_requests and len(sent)==2
    assert len(posted)==1 and scenes(posted[0])==[scene] and not ret(f,Q,scene).rules
    for n in range(total):
        b.evflow=f=make(seq,1,n)
        rg.on_pos(b,pos,4+n)
        assert len(sent)==2 and not talk(f,Q,4504923)
        f.on_rules(dict(type='quest-update',entry=state(seq+1) if n+1==total else state(seq,1,n+1)))
        assert f.mirror.active[Q]['seq']==(seq+1 if n+1==total else seq)


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        for key in (*SW,'OF_QUEST_VARS_SEED','OF_QUEST_VARS_COMPLETE','OF_QUEST_RANGE_FALLBACK'):
            with patch.dict(os.environ,{key:{'OF_QUEST_VARS_SEED':'off','OF_QUEST_VARS_COMPLETE':'first'}.get(key,'0')}):
                assert not make().plans.get(Q),key
        assert not talk(make(done=[]),Q,4497337) and not talk(make(level=49),Q,4497337)
        f=make()
        accept(f,Q,4497337,state(1))
        visit(f,1,4330030,2,2)
        first()
        for seq in range(3,7):
            raid(seq)
        visit(make(7),7,4504923,30,255)
        report(make(255),Q,4497337,34)
        print('PASS 66728 five ranges, 3/1/2/4 kill updates, re-login and reward. Scene 4 replay only.')
