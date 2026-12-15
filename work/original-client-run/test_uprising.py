"""69419 offline. The first talk starts combat and cannot credit any of the seven defeats."""
import os
from unittest.mock import patch
from test_sastasha_quest import entry,flow,scenes
from test_companies import talk,ret
from test_beacon import accept,ack

Q,GIVER,MAN=69419,4841545,4841623
SW=dict.fromkeys(('OF_UPRISING','OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_EVENT_ENEMIES'),'1')
SW['OF_QUEST_TRIAL']=str(Q)


def state(started=0,kills=0):
    return dict(entry(1,Q),counters=dict(uprisingStarted=started,uprisingKills=kills))


def make(e=None,done=(66979,),level=50):
    f=flow(141,0,done,level,Q)
    if e:
        f.mirror.apply_entry(e)
    return f


def battle():
    assert not talk(make(done=[]),Q,GIVER) and not talk(make(level=49),Q,GIVER)
    assert not talk(make(entry(1,66980)),Q,GIVER)
    f=make()
    accept(f,Q,GIVER,state())
    assert not talk(f,Q,GIVER)
    assert talk(f,Q,MAN)==[2] and not f.on_scene_return(Q,2,53,[0,0]).rules
    assert talk(f,Q,MAN)==[2] and not ret(f,Q,2,1).rules
    for ok in (False,True):
        assert talk(f,Q,MAN)==[2]
        op,=ret(f,Q,2).rules
        assert (op['op'],op['seq'],op['scene'],op['instance'],op['npc'],op['result'])==('talk',1,2,MAN,1009050,1)
        assert not ret(f,Q,2).rules and not scenes(ack(f,op,state(int(ok)),ok))
    assert not talk(f,Q,MAN)
    stale=make(state())
    assert talk(stale,Q,MAN)==[2]
    stale.mirror.apply_entry(state(1))
    assert not ret(stale,Q,2).rules
    for e in (state(0,1),state(0,7),entry(1,Q)):
        assert not talk(make(e),Q,MAN)
    for n in range(7):
        f=make(state(1,n))
        assert not talk(f,Q,MAN) and not talk(f,Q,GIVER)
        active=f.mirror.active[Q]
        assert active['uprisingKills']==n and active['vars'][0]==0
        nxt=state(1,n+1) if n<6 else entry(2,Q)
        assert not scenes(f.on_rules(dict(type='quest-update',entry=nxt)))
        assert f.mirror.active[Q]['seq']==nxt['seq']
    f=make(entry(2,Q))
    assert not talk(f,Q,GIVER)
    assert talk(f,Q,MAN)==[15] and not ret(f,Q,15,1).rules
    assert talk(f,Q,MAN)==[15]
    op,=ret(f,Q,15).rules
    assert (op['op'],op['seq'],op['scene'],op['instance'],op['npc'],op['result'])==('talk',2,15,MAN,1009050,1)
    assert not ret(f,Q,15).rules and not scenes(ack(f,op,entry(255,Q)))


def reward():
    for choice in range(3):
        f=make(entry(255,Q))
        assert not talk(f,Q,MAN)
        for args in ((),(0,),(1,),(1,3),(1,0xffffffff)):
            assert talk(f,Q,GIVER)==[21] and not ret(f,Q,21,*args).rules
        assert talk(f,Q,GIVER)==[21]
        op,=ret(f,Q,21,1,choice).rules
        assert (op['op'],op['instance'],op['scene'],op['choice'],op['result'])==('complete',GIVER,21,choice,1)
        assert not ret(f,Q,21,1,choice).rules
        ack(f,op)
        assert Q in f.mirror.completed


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        for key in (*SW,'OF_QUEST_VARS_SEED','OF_QUEST_VARS_COMPLETE'):
            with patch.dict(os.environ,{key:{'OF_QUEST_VARS_SEED':'off','OF_QUEST_VARS_COMPLETE':'first'}.get(key,'0')}):
                assert not make().plans.get(Q),key
        assert make().plans.get(Q)
        battle()
        reward()
        print('PASS 69419 old quest exclusion, single trigger, seven defeat updates, relog, scene 15 and three choices')
