"""65589. Synthetic host receipts for the rescue and every order of three camps."""
import os
from itertools import permutations
from threading import RLock
from types import SimpleNamespace
from unittest.mock import patch
import bridge_front as bf
import event_flow as ev
import range_flow as rg
from test_sastasha_quest import entry,flow,scenes
from test_beacon import accept,ack
from test_companies import talk,ret

Q,GIVER,REPORT,RESCUE=65589,5046210,5033980,5045552
SW=dict.fromkeys(('OF_FOURTH','OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_RANGE','OF_QUEST_RANGE_FALLBACK',
                  'OF_QUEST_EVENT_ENEMIES'),'1')
SW['OF_QUEST_TRIAL']=str(Q)
SITES=(5045803,5045922,5046024,5046034)
SCENES=(10,17,21,25)
TOTAL=(3,3,3,5)


def state(seq,site=0,kills=0,mask=0):
    e=entry(seq,Q)
    if seq in (3,4):
        e['counters']=dict(fourthRange=site,fourthKills=kills,fourthMask=mask)
        e['vars'][0]=kills if seq==3 else 16*mask.bit_count()
    return e


def make(seq=0,site=0,kills=0,mask=0,done=(65588,),level=50):
    f=flow(130 if not seq else 351 if seq in (1,255) else 156,0,done,level,Q)
    if seq:
        f.mirror.apply_entry(state(seq,site,kills,mask))
    return f


def encounter(f,index,mask):
    seq=3 if not index else 4
    site,scene,count=SITES[index],SCENES[index],TOTAL[index]
    sent,posted=[],[]
    b=SimpleNamespace(evflow=f,lock=RLock(),in_world=True,zoning=False,a=SimpleNamespace(territory=156),
                      link=SimpleNamespace(send=lambda **kw:sent.append(kw)),_events_apply=posted.append,
                      L=lambda _:None,_events_rules=lambda msg:b.evflow.on_rules(msg))
    points={r['levelRow']:r['centre'] for r in rg.armed(rg.RangeTable.load(),f.mirror,156) if r['questId']==Q}
    pos=points[site]
    rg.on_pos(b,(pos[0],pos[1]+5,pos[2]),0)
    for bit,level in enumerate(SITES[1:]):
        if mask & (1<<bit):
            rg.on_pos(b,points[level],1)
    assert not sent
    rg.on_pos(b,pos,2)
    for p in points.values():
        rg.on_pos(b,p,3)
    assert sent==[dict(type='quest-op',op='range',questId=Q,seq=seq,levelRow=site,listener=5000000,
                       instance=site,scene=scene,npc=0,result=1,source='server-pos',ctx=0)]
    reply=dict(type='quest-result',questId=Q,ctx=0,op='range',accepted=False)
    bf.BridgeConn.r_quest_result(b,reply)
    assert not posted
    rg.on_pos(b,pos,4)
    assert len(sent)==2
    if index:
        wrong=next(k for k in points if k!=site)
        bf.BridgeConn.r_quest_result(b,dict(reply,accepted=True,entry=state(seq,wrong,0,mask)))
        assert not posted and f.mirror.active[Q]['fourthRange']==0
    reply.update(accepted=True,entry=state(seq,site,0,mask))
    bf.BridgeConn.r_quest_result(b,reply)
    bf.BridgeConn.r_quest_result(b,reply)
    assert len(posted)==1 and scenes(posted[0])==[scene] and not ret(f,Q,scene).rules
    for n in range(count):
        if n:
            b.evflow=f=make(seq,site,n,mask)
        for p in points.values():
            rg.on_pos(b,p,5+n)
        assert len(sent)==2 and not talk(f,Q,RESCUE) and not talk(f,Q,5404448)
        if n==count-1 and index:
            mask|=1<<(index-1)
            nxt=state(5) if mask==7 else state(4,mask=mask)
        else:
            nxt=state(seq,site,n+1,mask)
        assert not scenes(f.on_rules(dict(type='quest-update',entry=nxt)))
        bf.BridgeConn.r_quest_result(b,reply)
        assert f.mirror.active[Q]['seq']==nxt['seq'] and f.mirror.active[Q]['vars']==nxt['vars']
        if nxt['seq'] in (3,4):
            assert f.mirror.active[Q]['fourthKills']==nxt['counters']['fourthKills']
    return f,mask


def visit(f,seq,site,head,nxt):
    assert talk(f,Q,site)==[head] and not f.on_scene_return(Q,head,53,[0,0]).rules
    assert talk(f,Q,site)==[head]
    op,=ret(f,Q,head).rules
    assert (op['op'],op['seq'],op['instance'],op['scene'],op['result'])==('talk',seq,site,head,1)
    assert not ret(f,Q,head).rules and not scenes(ack(f,op,state(nxt)))


def route():
    assert not talk(make(done=[]),Q,GIVER) and not talk(make(level=49),Q,GIVER)
    accept(make(),Q,GIVER,state(1))
    assert not talk(make(1),Q,REPORT)
    with patch.object(ev,'_UNVERIFIED_TERMINAL_FADE',frozenset()):
        visit(make(1),1,REPORT,2,2)
    f=make(2)
    assert not talk(f,Q,5045514)
    visit(f,2,5045511,4,3)
    f,_=encounter(f,0,0)
    assert not talk(f,Q,RESCUE)
    with patch.object(ev,'_UNVERIFIED_TERMINAL_FADE',frozenset()):
        assert not talk(make(3,SITES[0],2),Q,RESCUE)
        visit(make(3,SITES[0],3),3,RESCUE,12,4)
    for order in permutations((1,2,3)):
        f,mask=make(4),0
        for i in order:
            f,mask=encounter(f,i,mask)
        assert mask==7
        visit(f,5,5404448,39,255)
    assert not talk(make(255),Q,REPORT)
    with patch.object(ev,'_UNVERIFIED_TERMINAL_FADE',frozenset()):
        for choice in range(4):
            f=make(255)
            assert talk(f,Q,REPORT)==[40] and not ret(f,Q,40,1,4).rules
            assert talk(f,Q,REPORT)==[40]
            op,=ret(f,Q,40,1,choice).rules
            assert (op['op'],op['instance'],op['scene'],op['choice'],op['result'])==('complete',REPORT,40,choice,1)
            ack(f,op)
            assert Q in f.mirror.completed


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        for key in (*SW,'OF_QUEST_VARS_SEED','OF_QUEST_VARS_COMPLETE'):
            with patch.dict(os.environ,{key:{'OF_QUEST_VARS_SEED':'off','OF_QUEST_VARS_COMPLETE':'first'}.get(key,'0')}):
                assert not make().plans.get(Q),key
        assert make().plans.get(Q)
        route()
        print('PASS 65589 rescue, six camp orders, single battle, reload, stale receipt, four choices. Scenes 2/12/40 replay only.')
