"""65610: two host waves, event-action search and one parchment. Scene 22 offline only."""
import os
from threading import RLock
from types import SimpleNamespace
from unittest.mock import patch
import bridge_front as bf
import event_flow as ev
import station_flow as st
import range_flow as rg
from test_sastasha_quest import entry,flow,scenes
from test_beacon import accept,ack
from test_companies import talk,ret

Q,GIVER,SITE=65610,4261568,5391928
SW=dict.fromkeys(('OF_STRIKE','OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_RANGE','OF_QUEST_RANGE_FALLBACK',
                  'OF_QUEST_EVENT_ENEMIES','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN','OF_QUEST_ALLOW_HANDOVER',
                  'OF_QUEST_REPORT_TRADE'),'1')
SW['OF_QUEST_TRIAL']=str(Q)


def state(seq,kills=None,paid=False):
    e=entry(seq,Q)
    if seq==1:
        started=int(kills is not None)
        e['counters']=dict(strikeStarted=started,strikeWave=2 if (kills or 0)>=3 else started,strikeKills=kills or 0)
    if seq==255:
        e['vars'][1]=0 if paid else 16
        e['reportTradeConfirmed']=1006444 if paid else 0
    return e


def make(seq=0,kills=None,paid=False):
    f=flow(155,0,(65605,),50,Q)
    if seq:
        f.mirror.apply_entry(state(seq,kills,paid))
    return f


def ambush(f):
    sent,posted=[],[]
    b=SimpleNamespace(evflow=f,lock=RLock(),in_world=True,zoning=False,a=SimpleNamespace(territory=155),
                      link=SimpleNamespace(send=lambda **kw:sent.append(kw)),_events_apply=posted.append,
                      L=lambda _:None,_events_rules=lambda msg:b.evflow.on_rules(msg))
    pos=(-382.315,230.827,306.416)
    rg.on_pos(b,(pos[0]+100,pos[1],pos[2]),0)
    assert not sent
    rg.on_pos(b,pos,2)
    rg.on_pos(b,pos,3)
    assert sent==[dict(type='quest-op',op='range',questId=Q,seq=1,levelRow=5099943,listener=5000000,
                       instance=5099943,scene=2,npc=0,result=1,source='server-pos',ctx=0)],sent
    response=dict(type='quest-result',questId=Q,ctx=0,op='range',accepted=False)
    bf.BridgeConn.r_quest_result(b,response)
    assert not posted
    rg.on_pos(b,pos,4)
    assert len(sent)==2
    response.update(accepted=True,entry=state(1,0))
    bf.BridgeConn.r_quest_result(b,response)
    bf.BridgeConn.r_quest_result(b,response)
    assert len(posted)==1 and scenes(posted[0])==[2] and not ret(f,Q,2).rules
    for n in range(5):
        b.evflow=f=make(1,n)
        rg.on_pos(b,pos,5+n)
        assert len(sent)==2 and not talk(f,Q,SITE) and not f.open
        assert f.mirror.active[Q]['strikeWave']==(1 if n<3 else 2) and not f.mirror.active[Q]['vars'][0]
        nxt=state(2) if n==4 else state(1,n+1)
        assert not scenes(f.on_rules(dict(type='quest-update',entry=nxt)))
        assert f.mirror.active[Q]['seq']==nxt['seq']


def search():
    f=make(2)
    b=SimpleNamespace(evflow=f,in_world=True,zoning=False,a=SimpleNamespace(territory=155),
                      free=[1,2,3],next_id=0x40000001,c=SimpleNamespace(ipc=lambda *a,**kw:None),
                      L=lambda _:None,send=lambda *a,**kw:None)
    assert st.spawn_objects(b)==1 and not st.spawn_objects(b)
    assert not talk(f,Q,GIVER) and not talk(f,Q,5033631) and not f.open
    for bad in (True,False):
        start=f.on_talk(f.table.entity_of['eobj',SITE],Q)
        assert not scenes(start) and st.cast_packet(1,True) in start.packets,start.notes
        s=f.open[Q]
        assert s.waiting=='cast' and s.ctx['stationCast']['secs']==2 and not ret(f,Q,19).rules
        assert scenes(st.cast_finish(f,s))==[19]
        if bad:
            assert not ret(f,Q,19,1).rules and not f.open
            continue
        op,=ret(f,Q,19).rules
        assert (op['op'],op['seq'],op['scene'],op['npc'],op['eobj'],op['instance'],op['eventAction'],op['result'])==(
            'interact',2,19,0,2005002,SITE,1,1)
        assert not ret(f,Q,19).rules and not scenes(ack(f,op,state(255)))
    assert not st.spawn_objects(b) and ('eobj',SITE) not in f.table.entity_of


def deliver():
    f=make(255)
    for args in ((),(0,),(1,0)):
        assert talk(f,Q,GIVER)==[21] and not ret(f,Q,21,*args).rules
    for paid in (False,True):
        assert talk(f,Q,GIVER)==[21]
        op,=ret(f,Q,21,1).rules
        assert (op['op'],op['scene'],op['eventItem'],op['raw'])==('hand-over',21,2001470,[1])
        assert op['items']==[dict(eventItemId=2001470,count=1)]
        assert not ret(f,Q,21,1).rules
        assert scenes(ack(f,op,state(255,paid=paid)))==([22] if paid else [])
    assert not ret(f,Q,22,0).rules
    f=make(255,paid=True)
    assert talk(f,Q,GIVER)==[22]
    op,=ret(f,Q,22,1).rules
    assert (op['op'],op['scene'],op['instance'],op['choice'])==('complete',22,GIVER,-1)
    assert not ret(f,Q,22,1).rules
    ack(f,op)
    assert Q in f.mirror.completed


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        for key in (*SW,'OF_QUEST_VARS_SEED','OF_QUEST_VARS_COMPLETE'):
            with patch.dict(os.environ,{key:{'OF_QUEST_VARS_SEED':'off','OF_QUEST_VARS_COMPLETE':'first'}.get(key,'0')}):
                assert not make().plans.get(Q),key
        f=make()
        accept(f,Q,GIVER,state(1))
        ambush(f)
        search()
        for paid in (False,True):
            assert not talk(make(255,paid=paid),Q,GIVER)
        with patch.object(ev,'_UNVERIFIED_TERMINAL_FADE',frozenset()):
            deliver()
        print('PASS 65610 range, two waves, search, one trade, reload and report. Scene 22 recovery OPEN.')
