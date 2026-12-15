"""65613 offline only: both fade tails are blocked in live routing."""
import os
from threading import RLock
from types import SimpleNamespace
from unittest.mock import patch
import bridge_front as bf
import event_flow as ev
import station_flow as st
import range_flow as rg
from test_beacon import ack
from test_sastasha_quest import entry,flow,scenes
from test_companies import talk,ret

Q,GIVER,SITE,REPORT=65613,5036018,5040259,5040743
SW=dict.fromkeys(('OF_HARRIERS','OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_RANGE','OF_QUEST_RANGE_FALLBACK',
                  'OF_QUEST_EVENT_ENEMIES','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN'),'1')
SW['OF_QUEST_TRIAL']=str(Q)


def state(seq,kills=None):
    e=entry(seq,Q)
    if seq==5:
        e['counters']=dict(harriersStarted=int(kills is not None),harriersKills=kills or 0)
    return e


def make(seq=0,kills=None):
    f=flow(155,0,(65611,),50,Q)
    if seq:
        f.mirror.apply_entry(state(seq,kills))
    return f


def ambush(f):
    sent,posted=[],[]
    b=SimpleNamespace(evflow=f,lock=RLock(),in_world=True,zoning=False,a=SimpleNamespace(territory=155),
                      link=SimpleNamespace(send=lambda **kw:sent.append(kw)),_events_apply=posted.append,
                      L=lambda _:None,_events_rules=lambda msg:b.evflow.on_rules(msg))
    pos=(-190.051,220.832,438.956)
    rg.on_pos(b,(pos[0]+100,pos[1],pos[2]),0)
    assert not sent
    rg.on_pos(b,pos,2)
    rg.on_pos(b,pos,3)
    assert sent==[dict(type='quest-op',op='range',questId=Q,seq=5,levelRow=5040702,listener=5000000,
                       instance=5040702,scene=25,npc=0,result=1,source='server-pos',ctx=0)],sent
    response=dict(type='quest-result',questId=Q,ctx=0,op='range',accepted=False)
    bf.BridgeConn.r_quest_result(b,response)
    assert not posted
    rg.on_pos(b,pos,4)
    assert len(sent)==2
    response.update(accepted=True,entry=state(5,0))
    bf.BridgeConn.r_quest_result(b,response)
    bf.BridgeConn.r_quest_result(b,response)
    assert len(posted)==1 and scenes(posted[0])==[25] and not ret(f,Q,25).rules
    for n in range(2):
        b.evflow=f=make(5,n)
        rg.on_pos(b,pos,5+n)
        assert len(sent)==2 and not talk(f,Q,5040289) and not talk(f,Q,SITE) and not f.open
        assert f.mirror.active[Q]['harriersKills']==n and not f.mirror.active[Q]['vars'][0]
        nxt=state(6) if n else state(5,1)
        assert not scenes(f.on_rules(dict(type='quest-update',entry=nxt)))
        assert f.mirror.active[Q]['seq']==nxt['seq']


def search():
    f=make(3)
    b=SimpleNamespace(evflow=f,in_world=True,zoning=False,a=SimpleNamespace(territory=155),
                      free=[1,2,3],next_id=0x40000001,c=SimpleNamespace(ipc=lambda *a,**kw:None),
                      L=lambda _:None,send=lambda *a,**kw:None)
    assert st.spawn_objects(b)==1 and not st.spawn_objects(b)
    assert not talk(f,Q,GIVER) and not talk(f,Q,5033631) and not f.open
    for bad in (True,False):
        start=f.on_talk(f.table.entity_of['eobj',SITE],Q)
        assert not scenes(start) and st.cast_packet(1,True) in start.packets,start.notes
        s=f.open[Q]
        assert s.waiting=='cast' and s.ctx['stationCast']['secs']==2 and not ret(f,Q,12).rules
        assert scenes(st.cast_finish(f,s))==[12]
        if bad:
            assert not ret(f,Q,12,1).rules and not f.open
            continue
        op,=ret(f,Q,12).rules
        assert (op['op'],op['seq'],op['scene'],op['npc'],op['eobj'],op['instance'],op['eventAction'],op['result'])==(
            'interact',3,12,0,2004657,SITE,1,1)
        assert not ret(f,Q,12).rules and not scenes(ack(f,op,state(4)))
    assert not st.spawn_objects(b) and ('eobj',SITE) not in f.table.entity_of


def simulated_recovery(docs,qid,step,base=None):
    # Only the synthetic return path assumes recovery. Production keeps both fade guards.
    it=docs.interaction(qid,step['seq'],actor_id=base)
    if it and qid==Q and step['seq'] in (0,7):
        assert it['scenes'][-1]['scene'] in (2,36) and it['scenes'][-1]['fadeOutWithoutFadeIn']
        return dict(it,scenes=[dict(sc,fadeOutWithoutFadeIn=False) for sc in it['scenes']])
    return original(docs,qid,step,base)


original=ev.scene_interaction


def route():
    f=make()
    assert talk(f,Q,GIVER)==[0] and not ret(f,Q,0,0).rules and not f.open
    assert talk(f,Q,GIVER)==[0]
    op,=ret(f,Q,0,1).rules
    assert (op['op'],op['scene'],op['instance'])==('accept',0,GIVER)
    assert scenes(ack(f,op,state(1)))==[1]
    assert scenes(ret(f,Q,1))==[2] and not ret(f,Q,2).rules and not f.open
    for seq,site,scene in ((1,5036019,5),(2,5040252,8),(4,5040285,19),(6,5040289,33),(7,5040290,36)):
        f=make(seq)
        assert not talk(f,Q,GIVER) and not talk(f,Q,REPORT)
        assert talk(f,Q,site)==[scene] and not ret(f,Q,scene,1).rules
        assert talk(f,Q,site)==[scene]
        op,=ret(f,Q,scene).rules
        assert (op['op'],op['seq'],op['instance'],op['scene'],op['result'])==('talk',seq,site,scene,1)
        assert not ret(f,Q,scene).rules and not scenes(ack(f,op,state(seq+1 if seq<7 else 255)))
    f=make(255)
    assert talk(f,Q,REPORT)==[41] and not ret(f,Q,41,0).rules
    assert talk(f,Q,REPORT)==[41]
    op,=ret(f,Q,41,1).rules
    assert (op['op'],op['scene'],op['instance'],op['choice'])==('complete',41,REPORT,-1)
    ack(f,op)
    assert Q in f.mirror.completed


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        for key in (*SW,'OF_QUEST_VARS_SEED','OF_QUEST_VARS_COMPLETE'):
            with patch.dict(os.environ,{key:{'OF_QUEST_VARS_SEED':'off','OF_QUEST_VARS_COMPLETE':'first'}.get(key,'0')}):
                assert not make().plans.get(Q),key
        assert make().plans.get(Q)
        assert not talk(make(),Q,GIVER) and not talk(make(7),Q,5040290)
        ambush(make(5))
        search()
        with patch.object(ev,'_UNVERIFIED_TERMINAL_FADE',frozenset()), patch.object(ev,'scene_interaction',simulated_recovery):
            route()
        print('PASS 65613 search, range, two defeats, reload and report. Scenes 2/36 recovery OPEN.')
