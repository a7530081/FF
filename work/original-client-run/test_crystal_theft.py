"""66882. Isolated scene replay and mock authoritative kill receipts, no client or save."""
import os
from types import SimpleNamespace
from unittest.mock import patch
import event_flow as ev
import station_flow as st
from test_beacon import accept,ack
from test_companies import talk,ret
from test_sastasha_quest import entry,flow,scenes

Q=66882
GIVER,LEADER,POST,DECOR,CONTACT=4620221,3629823,4620227,4620228,4620226
SW=dict.fromkeys(('OF_CRYSTAL_THEFT','OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_EVENT_ENEMIES',
                  'OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN'),'1')
SW['OF_QUEST_TRIAL']=str(Q)


def state(seq,started=0,kills=0):
    e=entry(seq,Q)
    if seq==2:
        e['counters']=dict(theftStarted=started,theftKills=kills)
    return e


def make(seq=0,started=0,kills=0,done=(69415,),level=50):
    f=flow(140,0,done,level,Q)
    if seq:
        f.mirror.apply_entry(state(seq,started,kills))
    return f


def gates():
    for key in (*SW,'OF_QUEST_VARS_SEED','OF_QUEST_VARS_COMPLETE'):
        with patch.dict(os.environ,{key:{'OF_QUEST_VARS_SEED':'off','OF_QUEST_VARS_COMPLETE':'first'}.get(key,'0')}):
            assert not make().plans.get(Q),key
    assert not talk(make(done=[]),Q,GIVER) and not talk(make(level=49),Q,GIVER)
    accept(make(),Q,GIVER,state(1))
    for seq,site in [(1,LEADER),(3,CONTACT),(255,LEADER)]:
        f=make(seq)
        step=f.on_talk((1<<32)|site,Q)
        assert not scenes(step) and not step.rules and not f.open and any('FadeOut' in n for n in step.notes)


def raid():
    f=make(2)
    b=SimpleNamespace(evflow=f,in_world=True,zoning=False,a=SimpleNamespace(territory=140),
                      free=[1,2,3],next_id=0x40000001,c=SimpleNamespace(ipc=lambda *a,**kw:None),
                      L=lambda _:None,send=lambda *a,**kw:None)
    assert st.spawn_objects(b)==1 and not st.spawn_objects(b)
    assert ('eobj',DECOR) not in f.table.entity_of
    assert not talk(f,Q,DECOR) and not talk(f,Q,CONTACT)
    assert talk(f,Q,POST)==[7] and not f.on_scene_return(Q,7,53,[0,0]).rules
    assert talk(f,Q,POST)==[7] and not ret(f,Q,7,1).rules
    for ok in (False,True):
        assert scenes(f.on_talk(f.table.entity_of['eobj',POST],Q))==[7]
        op,=ret(f,Q,7).rules
        assert (op['op'],op['seq'],op['scene'],op['npc'],op['eobj'],op['instance'],op['result'])==(
            'interact',2,7,0,2003561,POST,1)
        assert not ret(f,Q,7).rules and not scenes(ack(f,op,state(2,int(ok)),ok))
    assert not st.spawn_objects(b) and ('eobj',POST) not in f.table.entity_of
    for kills in range(4):
        b.evflow=f=make(2,1,kills)
        assert not st.spawn_objects(b) and not talk(f,Q,POST) and not talk(f,Q,CONTACT)
        assert f.mirror.active[Q]['vars'][0]==0 and f.mirror.active[Q]['theftKills']==kills
        next_entry=state(3) if kills==3 else state(2,1,kills+1)
        f.on_rules(dict(type='quest-update',entry=next_entry))
        assert f.mirror.active[Q]['seq']==(3 if kills==3 else 2)
    f=make(2)
    assert talk(f,Q,POST)==[7]
    f.mirror.apply_entry(state(2,1))
    assert not ret(f,Q,7).rules


def replay():
    for seq,site,head,nxt in [(1,LEADER,3,2),(3,CONTACT,11,255)]:
        f=make(seq)
        assert talk(f,Q,site)==[head] and not f.on_scene_return(Q,head,53,[0,0]).rules
        assert talk(f,Q,site)==[head]
        op,=ret(f,Q,head).rules
        assert (op['op'],op['seq'],op['scene'],op['instance'],op['result'])==('talk',seq,head,site,1)
        assert not ret(f,Q,head).rules
        assert not scenes(ack(f,op,state(nxt)))
    for choice in range(3):
        f=make(255)
        for args in ((),(0,),(1,),(1,3),(1,0xffffffff)):
            assert talk(f,Q,LEADER)==[14] and not ret(f,Q,14,*args).rules
        assert talk(f,Q,LEADER)==[14]
        op,=ret(f,Q,14,1,choice).rules
        assert (op['op'],op['scene'],op['instance'],op['choice'])==('complete',14,LEADER,choice)
        assert not ret(f,Q,14,1,choice).rules
        ack(f,op)
        assert Q in f.mirror.completed


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        gates()
        raid()
        with patch.object(ev,'_UNVERIFIED_TERMINAL_FADE',frozenset()):
            replay()
        print('PASS 66882 lookout, four kill updates, re-login and three choices. Scenes 3/11/14 offline only.')
