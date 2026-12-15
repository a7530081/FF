"""65605 offline replay. Scene 3 -> 4 and 22 remain blocked in live routing."""
import os
from types import SimpleNamespace
from unittest.mock import patch

import event_flow as ev
import station_flow as st
from test_beacon import accept,ack
from test_companies import talk,ret
from test_sastasha_quest import entry,flow,scenes

Q=65605
GIVER=4261568
SW=dict.fromkeys(('OF_TRAITOR','OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN'),'1')
SW['OF_QUEST_TRIAL']=str(Q)


def make(seq=0):
    return flow(155,seq,(65598,),50,Q)


def replay(f):
    b=SimpleNamespace(evflow=f,in_world=True,zoning=False,a=SimpleNamespace(territory=155),
                      free=[1,2,3],next_id=0x40000001,c=SimpleNamespace(ipc=lambda *a,**kw:None),
                      L=lambda _:None,send=lambda *a,**kw:None)
    previous=None
    for seq,(site,chain) in enumerate(((5033626,[3,4]),(5033627,[12]),(5033628,[17]),(5033631,[22])),1):
        assert st.spawn_objects(b)==1 and not st.spawn_objects(b)
        assert ('eobj',previous) not in f.table.entity_of
        previous=site
        action,seconds=(41,10) if seq==4 else (12,5)
        assert not talk(f,Q,GIVER) and not talk(f,Q,5033628 if seq==1 else 5033626) and not f.open
        fresh=make(seq)
        assert not talk(fresh,Q,site)
        pending=fresh.open[Q]
        fresh.mirror.apply_entry(entry(255,Q))
        assert not scenes(st.cast_finish(fresh,pending)) and not fresh.open
        for bad in (True,False):
            start=f.on_talk(f.table.entity_of['eobj',site],Q)
            assert not scenes(start) and st.cast_packet(action,True) in start.packets,start.notes
            s=f.open[Q]
            assert s.waiting=='cast' and s.ctx['stationCast']['secs']==seconds
            assert not ret(f,Q,chain[0]).rules and not talk(f,Q,site) and f.open[Q] is s
            sent=st.cast_finish(f,s)
            assert st.cast_packet(action,False) in sent.packets and scenes(sent)==chain[:1],sent.notes
            assert st.cast_finish(f,s) is None
            if seq==1:
                assert scenes(ret(f,Q,3))==[4]
            if bad:
                assert not ret(f,Q,chain[-1],1).rules and not f.open
                continue
            result=ret(f,Q,chain[-1])
            assert len(result.rules)==1,result.notes
            op,=result.rules
            assert (op['op'],op['seq'],op['scene'],op['npc'],op['eobj'],op['instance'],op['eventAction'],op['result'])==(
                'interact',seq,chain[-1],0,2004651+seq,site,action,1)
            assert not ret(f,Q,chain[-1]).rules
            assert not scenes(ack(f,op,entry(255 if seq==4 else seq+1,Q))) and not f.open
    assert not st.spawn_objects(b) and ('eobj',previous) not in f.table.entity_of


def run():
    for key in (*SW,'OF_QUEST_VARS_SEED','OF_QUEST_VARS_COMPLETE'):
        with patch.dict(os.environ,{key:{'OF_QUEST_VARS_SEED':'off','OF_QUEST_VARS_COMPLETE':'first'}.get(key,'0')}):
            assert not make().plans.get(Q),key
    f=make()
    accept(f,Q,GIVER,entry(1,Q))
    for seq,site in ((1,5033626),(4,5033631)):
        locked=make(seq)
        assert not talk(locked,Q,site) and not locked.open
    with patch.object(ev,'_UNVERIFIED_TERMINAL_FADE',frozenset()):
        replay(f)
    for choice in range(4):
        f=make(255)
        for args in ((),(0,),(1,),(1,4)):
            assert talk(f,Q,GIVER)==[25] and not ret(f,Q,25,*args).rules
        assert talk(f,Q,GIVER)==[25]
        op,=ret(f,Q,25,1,choice).rules
        assert (op['op'],op['scene'],op['instance'],op['choice'])==('complete',25,GIVER,choice)
        ack(f,op)
        assert Q in f.mirror.completed


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        run()
        print('PASS 65605 waits, lookout, reload and rewards. Scene 3/22 recovery and timing OPEN.')
