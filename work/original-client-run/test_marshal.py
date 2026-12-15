"""65624: strictly synthetic QB101 prompt and host-provided post-battle state."""
import os
from unittest.mock import patch
import event_flow as ev
from test_sastasha_quest import entry,flow,scenes
from test_companies import talk,ret
from test_beacon import ack,accept

Q,GIVER,FIRST,CAMP,FIELD,REPORT=65624,4725177,5041832,5110417,5041818,5041822
SW=dict(OF_MARSHAL='1',OF_QUEST_TRIAL=str(Q),OF_SCENES_NEW='1',OF_QUEST_VARS='1')


def make(seq=0):
    return flow(351 if seq<2 else 147,seq,[65623],50,Q)


def conversations():
    f=make()
    accept(f,Q,GIVER,entry(1,Q))
    for seq,site,scene,npc in ((1,FIRST,2,1010045),(2,CAMP,5,1010533)):
        f=make(seq)
        assert not talk(f,Q,FIELD)
        assert talk(f,Q,site)==[scene] and not ret(f,Q,scene,1).rules
        assert talk(f,Q,site)==[scene]
        op,=ret(f,Q,scene).rules
        assert (op['op'],op['seq'],op['scene'],op['npc'],op['instance'],op['result'])==(
            'talk',seq,scene,npc,site,1)
        assert not scenes(ack(f,op,entry(seq+1,Q)))


def prompt():
    f=make(3)
    assert not talk(f,Q,CAMP) and not talk(f,Q,REPORT)
    for status,raw in ((0,[0,0,0]),(0,[0,0]),(0,[1]),(0,[1,0,0,0]),(0x32,[1,0,0]),(0x51,[1,0,0])):
        assert talk(f,Q,FIELD)==[6]
        denied=f.on_scene_return(Q,6,status,raw)
        assert not denied.rules and not scenes(denied) and not f.open
    assert talk(f,Q,FIELD)==[6]
    op,=ret(f,Q,6,1).rules
    assert (op['op'],op['seq'],op['scene'],op['npc'],op['instance'],op['questBattleId'],op['raw'],op['result'])==(
        'battle-check',3,6,1010046,FIELD,101,[1],1)
    assert not ret(f,Q,6,1).rules
    refusal=ack(f,op,entry(3,Q),False)
    assert not scenes(refusal) and not refusal.rules and not f.open
    assert f.mirror.active[Q]['seq']==3 and not talk(f,Q,REPORT)
    assert not ret(f,Q,11,1,0).rules and not ret(f,Q,12).rules
    assert not talk(make(3),Q,REPORT)


def post_battle_fixture():
    f=make(255)
    for args in ((),(1,),(0,0),(1,1),(1,0,0)):
        assert talk(f,Q,REPORT)==[11]
        step=ret(f,Q,11,*args)
        assert not step.rules and not scenes(step) and not f.open
    assert talk(f,Q,REPORT)==[11] and not ret(f,Q,12).rules and not f.open
    for status,raw in ((0x32,[0,0]),(0,[1,0,0]),(0,[])):
        assert talk(f,Q,REPORT)==[11]
        reward=ret(f,Q,11,1,0)
        assert scenes(reward)==[12] and not reward.rules
        assert not f.on_scene_return(Q,12,status,raw).rules and not f.open and Q not in f.mirror.completed
    assert talk(f,Q,REPORT)==[11] and scenes(ret(f,Q,11,1,0))==[12]
    f.mirror.apply_entry(entry(3,Q))
    assert not ret(f,Q,12).rules
    f=make(255)
    assert talk(f,Q,REPORT)==[11] and scenes(ret(f,Q,11,1,0))==[12]
    op,=ret(f,Q,12).rules
    assert (op['op'],op['seq'],op['scene'],op['previousScene'],op['npc'],op['instance'],op['raw'],op['choice'])==(
        'complete',255,12,11,1010063,REPORT,[1,0],-1)
    assert not ret(f,Q,12).rules
    ack(f,op)
    assert Q in f.mirror.completed


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        for key in (*SW,'OF_QUEST_VARS_SEED','OF_QUEST_VARS_COMPLETE'):
            with patch.dict(os.environ,{key:{'OF_QUEST_VARS_SEED':'off','OF_QUEST_VARS_COMPLETE':'first'}.get(key,'0')}):
                assert not make().plans.get(Q),key
        assert make().plans.get(Q)
        for seq,site in ((0,GIVER),(1,FIRST),(2,CAMP),(3,FIELD),(255,REPORT)):
            assert not talk(make(seq),Q,site)
        with patch.object(ev,'_MARSHAL_OFFLINE_ONLY',False):
            conversations()
            prompt()
            post_battle_fixture()
        print('PASS 65624 offline dialogue, denied QB101, synthetic post-battle reward after 626. Battle OPEN.')
