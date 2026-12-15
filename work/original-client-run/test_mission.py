"""69415 ordinary SceneRun, synthetic local host replies only."""
import os
from unittest.mock import patch
from test_beacon import ack
from test_companies import talk,ret
from test_sastasha_quest import entry,flow,scenes

Q=69415
SW=dict(OF_QUEST_TRIAL=str(Q),OF_SCENES_NEW='1')
OFFER,FIRST,SECOND,REPORT=4498513,4620020,3629823,4620221


def make(seq=0,done=(69414,),level=50):
    return flow(140 if seq else 351,seq,done,level,Q)


def run():
    for key in SW:
        with patch.dict(os.environ,{key:'0'}):
            assert not make().plans.get(Q)
    assert not talk(make(done=[]),Q,OFFER) and not talk(make(level=49),Q,OFFER)
    f=make()
    f.mirror.apply_entry(entry(1,66881))
    assert not talk(f,Q,OFFER)
    f=make()
    assert talk(f,Q,OFFER)==[0]
    f.mirror.apply_entry(entry(1,66881))
    assert not ret(f,Q,0,1).rules
    f=make()
    for args in ((),(0,),(1,0)):
        assert talk(f,Q,OFFER)==[0] and not ret(f,Q,0,*args).rules
    for ok in (False,True):
        assert talk(f,Q,OFFER)==[0]
        op,=ret(f,Q,0,1).rules
        assert (op['op'],op['seq'],op['scene'],op['npc'],op['instance'],op['result'])==(
            'accept',0,0,1007724,OFFER,1)
        assert not ret(f,Q,0,1).rules
        assert scenes(ack(f,op,entry(1,Q) if ok else None,ok))==([1] if ok else [])
        if not ok:
            f=make()
    assert not ret(f,Q,1).rules and not talk(f,Q,OFFER)
    for seq,site,npc,head,nxt in [(1,FIRST,1008595,2,2),(2,SECOND,1002058,4,255)]:
        f=make(seq)
        assert not talk(f,Q,REPORT)
        assert talk(f,Q,site)==[head] and not f.on_scene_return(Q,head,53,[0,0]).rules
        assert talk(f,Q,site)==[head] and not ret(f,Q,head,1).rules
        assert talk(f,Q,site)==[head]
        f.mirror.apply_entry(entry(nxt,Q))
        assert not ret(f,Q,head).rules
        f=make(seq)
        assert talk(f,Q,site)==[head]
        op,=ret(f,Q,head).rules
        assert (op['op'],op['seq'],op['scene'],op['npc'],op['instance'],op['result'])==(
            'talk',seq,head,npc,site,1)
        assert not ret(f,Q,head).rules
        assert not scenes(ack(f,op,entry(nxt,Q))) and not f.open
        assert not talk(f,Q,site)
    for choice in range(4):
        f=make(255)
        for args in ((),(0,),(1,),(1,4),(1,0xffffffff),(1,1,1)):
            assert talk(f,Q,REPORT)==[7] and not ret(f,Q,7,*args).rules
        assert talk(f,Q,REPORT)==[7]
        op,=ret(f,Q,7,1,choice).rules
        assert (op['op'],op['seq'],op['scene'],op['npc'],op['instance'],op['result'],op['choice'])==(
            'complete',255,7,1008597,REPORT,1,choice)
        assert not ret(f,Q,7,1,choice).rules
        ack(f,op)
        assert Q in f.mirror.completed and not talk(f,Q,REPORT)


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        run()
        print('PASS 69415 conflict, offer, talks 2/4, reload, cancel, duplicate and four choices. Scenes 5/6 OPEN.')
