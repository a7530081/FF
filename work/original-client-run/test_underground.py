"""66898. Exercise scene 3 only in isolated offline replay."""
import os
from unittest.mock import patch
import event_flow as ev
from test_sastasha_quest import flow,scenes
from test_companies import talk,ret
from test_beacon import ack,state

Q,GIVER,HOST,NPC=66898,4054953,4629228,1008694
SW=dict.fromkeys(('OF_UNDERGROUND','OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_ALLOW_HANDOVER','OF_QUEST_REPORT_TRADE'),'1')


def make(e=None,done=(66897,),level=50):
    f=flow(129,0,done,level,Q)
    if e:
        f.mirror.apply_entry(e)
    return f


def accept():
    assert not talk(make(done=[]),Q,GIVER) and not talk(make(level=49),Q,GIVER)
    f=make()
    assert not talk(f,Q,HOST)
    assert talk(f,Q,GIVER)==[0] and not ret(f,Q,0,0).rules
    assert talk(f,Q,GIVER)==[0]
    op,=ret(f,Q,0,1).rules
    assert (op['op'],op['seq'],op['npc'],op['instance'],op['scene'],op['result'])==('accept',0,1001029,GIVER,0,1)
    assert scenes(ack(f,op,state(Q,255,16)))==[1] and not ret(f,Q,1).rules
    assert not talk(f,Q,HOST) and not f.open
    assert not talk(make(state(Q,255,0,NPC)),Q,HOST)


def letter():
    ready=state(Q,255,16)
    paid=state(Q,255,0,NPC)
    for wrong in (state(Q,255,0),state(Q,255,32),state(Q,255,16,NPC),state(Q,255,0,1008695)):
        assert not talk(make(wrong),Q,HOST)
    f=make(ready)
    assert not talk(f,Q,4629229)
    for args in ((),(0,),(1,1)):
        assert talk(f,Q,HOST)==[2] and not ret(f,Q,2,*args).rules
    for ok,e in ((False,ready),(True,state(Q,255,0)),(True,paid)):
        f=make(ready)
        assert talk(f,Q,HOST)==[2]
        op,=ret(f,Q,2,1).rules
        assert (op['op'],op['seq'],op['npc'],op['instance'],op['scene'],op['result'])==('hand-over',255,NPC,HOST,2,1)
        assert op['eventItem']==2001216 and op['items']==[dict(eventItemId=2001216,count=1)] and op['raw']==[1]
        assert not ret(f,Q,2,1).rules
        assert scenes(ack(f,op,e,ok))==([3] if e==paid else [])
    assert not ret(f,Q,3,0).rules
    for args in ((1,),(1,0),(1,0xffffffff)):
        f=make(paid)
        assert talk(f,Q,HOST)==[3] and not ret(f,Q,3,1,2).rules
        assert talk(f,Q,HOST)==[3]
        op,=ret(f,Q,3,*args).rules
        assert (op['op'],op['seq'],op['npc'],op['instance'],op['scene'],op['result'])==('complete',255,NPC,HOST,3,1)
        assert op['choice']==-1 and 'eventItem' not in op
        assert not ret(f,Q,3,*args).rules
        ack(f,op)
        assert Q in f.mirror.completed


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        with patch.dict(os.environ,OF_UNDERGROUND='0'):
            assert not ev._report_enabled(make().plans,Q)
        for key in (*SW,'OF_QUEST_VARS_SEED'):
            if key!='OF_UNDERGROUND':
                with patch.dict(os.environ,{key:'off' if key=='OF_QUEST_VARS_SEED' else '0'}):
                    assert not talk(make(),Q,GIVER),key
        accept()
        with patch.object(ev,'_UNVERIFIED_TERMINAL_FADE',frozenset()):
            letter()
        print('PASS 66898 one letter, receipt required, retry and re-login. Scene 3 replay only.')
