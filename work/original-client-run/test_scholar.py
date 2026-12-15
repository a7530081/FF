"""65618. Only the offline fixture assumes recovery between 15 and 16."""
import os
from types import SimpleNamespace
from unittest.mock import patch
import event_flow as ev
import station_flow as st
from test_sastasha_quest import entry,flow,scenes
from test_companies import talk,ret
from test_beacon import ack,accept

Q,GIVER,SITE,ALLY=65618,5034809,5035253,5035260
SW=dict.fromkeys(('OF_SCHOLAR','OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN'),'1')
SW['OF_QUEST_TRIAL']=str(Q)


def make(seq=0):
    return flow(156 if seq in (1,2) else 351,seq,[69423],50,Q)


def waiting():
    f=make(1)
    f.mirror.active[Q]['vars'][0]=1
    assert not talk(f,Q,SITE) and not f.open
    f=make(1)
    assert not talk(f,Q,SITE)
    stale=f.open[Q]
    f.mirror.apply_entry(entry(2,Q))
    assert not scenes(st.cast_finish(f,stale)) and not f.open
    f=make(1)
    b=SimpleNamespace(evflow=f,in_world=True,zoning=False,a=SimpleNamespace(territory=156),
                      free=[1,2,3],next_id=0x40000001,c=SimpleNamespace(ipc=lambda *a,**kw:None),
                      L=lambda _:None,send=lambda *a,**kw:None)
    assert st.spawn_objects(b)==1 and not st.spawn_objects(b)
    assert not talk(f,Q,ALLY) and not talk(f,Q,5033626) and not f.open
    for bad in (True,False):
        start=f.on_talk(f.table.entity_of['eobj',SITE],Q)
        assert not scenes(start) and st.cast_packet(12,True) in start.packets,start.notes
        s=f.open[Q]
        assert s.waiting=='cast' and s.ctx['stationCast']['secs']==5 and not ret(f,Q,3).rules
        assert scenes(st.cast_finish(f,s))==[3]
        if bad:
            assert not ret(f,Q,3,1).rules and not f.open
            continue
        op,=ret(f,Q,3).rules
        assert (op['op'],op['seq'],op['scene'],op['npc'],op['eobj'],op['instance'],op['eventAction'],op['result'])==(
            'interact',1,3,0,2004661,SITE,12,1)
        assert not ret(f,Q,3).rules and not scenes(ack(f,op,entry(2,Q)))
    assert not st.spawn_objects(b) and ('eobj',SITE) not in f.table.entity_of
    f=make(2)
    assert talk(f,Q,ALLY)==[9]
    op,=ret(f,Q,9).rules
    assert (op['op'],op['scene'],op['instance'],op['result'])==('talk',9,ALLY,1)
    assert not scenes(ack(f,op,entry(255,Q)))


def report():
    f=make(255)
    assert not talk(f,Q,GIVER) and not f.open
    original=ev.scene_interaction
    def recovered(docs,qid,step,base=None):
        if qid==Q and step['seq']==255:
            it=docs.interaction(qid,255,actor_id=base or 1010147)
            assert it['scenes'][0]['fadeOutWithoutFadeIn']
            return dict(it,scenes=[dict(sc,fadeOutWithoutFadeIn=False) for sc in it['scenes']])
        return original(docs,qid,step,base)
    with patch.object(ev,'_UNVERIFIED_TERMINAL_FADE',frozenset()),patch.object(ev,'scene_interaction',recovered):
        accept(make(),Q,GIVER,entry(1,Q))
        for scene,status,raw in ((16,0,[1,0,0]),(15,0,[1,0,0]),(15,0,[]),(15,0x32,[0,0])):
            assert talk(f,Q,GIVER)==[15]
            out=f.on_scene_return(Q,scene,status,raw)
            assert not out.rules and not scenes(out) and not f.open
        for args in ((),(0,),(1,1)):
            assert talk(f,Q,GIVER)==[15] and scenes(ret(f,Q,15))==[16]
            assert not ret(f,Q,16,*args).rules and not f.open
        f=make(255)
        assert talk(f,Q,GIVER)==[15]
        end=ret(f,Q,15)
        assert scenes(end)==[16] and not end.rules
        op,=ret(f,Q,16,1).rules
        assert (op['op'],op['scene'],op['previousScene'],op['instance'],op['choice'])==('complete',16,15,GIVER,-1)
        assert not ret(f,Q,16,1).rules
        ack(f,op)
        assert Q in f.mirror.completed


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        for key in (*SW,'OF_QUEST_VARS_SEED','OF_QUEST_VARS_COMPLETE'):
            with patch.dict(os.environ,{key:{'OF_QUEST_VARS_SEED':'off','OF_QUEST_VARS_COMPLETE':'first'}.get(key,'0')}):
                assert not make().plans.get(Q),key
        assert not talk(make(),Q,GIVER)  # The blocked last step also prevents a live offer.
        waiting()
        report()
        print('PASS 65618 wait, 619, talk, 620 before reward. Timing and 15->16 recovery OPEN.')
