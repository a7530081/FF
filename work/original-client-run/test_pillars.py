"""65899 offline only. CFC 59/60/61 history belongs to the rules host."""
import os
from unittest.mock import patch

import event_flow as ev
from test_sastasha_quest import entry,flow,scenes
from test_companies import talk,ret
from test_beacon import ack

Q,GIVER,FIRST,REPORT=65899,4725177,5580789,5572612
SW=dict(OF_PILLARS='1',OF_QUEST_TRIAL=str(Q),OF_SCENES_NEW='1',OF_QUEST_VARS='1')


def make(seq=0):
    return flow(145 if seq==255 else 351,seq,[65625],50,Q)


def offer():
    assert not talk(flow(351,0,[],50,Q),Q,GIVER)
    assert not talk(flow(351,0,[65625],49,Q),Q,GIVER)
    f=make()
    assert not talk(f,Q,FIRST)
    for args in ((),(0,),(2,),(1,0),(True,)):
        assert talk(f,Q,GIVER)==[0]
        step=ret(f,Q,0,*args)
        assert not scenes(step) and not step.rules and not f.open
    assert talk(f,Q,GIVER)==[0] and not ret(f,Q,1).rules and not f.open
    for status,raw in ((0x32,[0,0]),(0,[]),(0,[1,0,0])):
        assert talk(f,Q,GIVER)==[0]
        start=ret(f,Q,0,1)
        assert scenes(start)==[1] and not start.rules
        assert not f.on_scene_return(Q,1,status,raw).rules and not f.open
    for granted in (False,True):
        assert talk(f,Q,GIVER)==[0] and scenes(ret(f,Q,0,1))==[1]
        op,=ret(f,Q,1).rules
        assert op['raw']==[1]
        assert (op['op'],op['seq'],op['previousScene'],op['scene'],op['npc'],op['instance'],op['result'])==(
            'accept',0,0,1,1008969,GIVER,1)
        assert not ret(f,Q,1).rules
        assert not scenes(ack(f,op,entry(1,Q),granted)) and not f.open
        assert (Q in f.mirror.active)==granted


def conversation():
    f=make(1)
    assert not talk(f,Q,GIVER) and not talk(f,Q,REPORT)
    assert talk(f,Q,FIRST)==[3] and not ret(f,Q,3,1).rules and not f.open
    assert talk(f,Q,FIRST)==[3]
    op,=ret(f,Q,3).rules
    assert (op['op'],op['seq'],op['scene'],op['npc'],op['instance'],op['result'])==(
        'talk',1,3,1010844,FIRST,1)
    assert not scenes(ack(f,op,entry(255,Q))) and f.mirror.active[Q]['seq']==255


def report():
    f=make(255)
    for args in ((),(1,),(0,0),(1,1),(1,0xffffffff),(1,0,0)):
        assert talk(f,Q,REPORT)==[6]
        step=ret(f,Q,6,*args)
        assert not step.rules and not scenes(step) and not f.open
    assert talk(f,Q,REPORT)==[6]
    f.mirror.apply_entry(entry(1,Q))
    assert not ret(f,Q,6,1,0).rules and not f.open
    f=make(255)
    assert talk(f,Q,REPORT)==[6]
    op,=ret(f,Q,6,1,0).rules
    assert (op['op'],op['seq'],op['scene'],op['npc'],op['instance'],op['raw'],op['choice'],op['result'])==(
        'complete',255,6,1010845,REPORT,[1,0],-1,1)
    assert not ret(f,Q,6,1,0).rules
    ack(f,op)
    assert Q in f.mirror.completed and not talk(f,Q,REPORT)


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        for key in (*SW,'OF_QUEST_VARS_SEED','OF_QUEST_VARS_COMPLETE'):
            with patch.dict(os.environ,{key:{'OF_QUEST_VARS_SEED':'off','OF_QUEST_VARS_COMPLETE':'first'}.get(key,'0')}):
                assert not make().plans.get(Q),key
        assert make().plans.get(Q)
        for seq,site in ((0,GIVER),(1,FIRST),(255,REPORT)):
            assert not talk(make(seq),Q,site)
        # Only this synthetic host provides duty history. Production keeps both gates.
        with patch.object(ev,'_PILLARS_OFFLINE_ONLY',False), patch.object(ev,'SUPPORTED_CAPABILITIES',ev.SUPPORTED_CAPABILITIES|{'instance-duty'}):
            offer()
            conversation()
            report()
        print('PASS 65899 offline offer after 694, talk, reward. Prerequisite semantics and fade OPEN.')
