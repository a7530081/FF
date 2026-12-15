"""65588 replay. Opening scene ends in FadeOut and stays blocked outside this isolated test."""
import os
from unittest.mock import patch
import event_flow as ev
from test_beacon import ack
from test_companies import talk,ret
from test_sastasha_quest import entry,flow,scenes

Q=65588
SW=dict(OF_QUEST_TRIAL=str(Q),OF_SCRIBE='1',OF_SCENES_NEW='1',OF_QUEST_VARS='1')
OFFER,FIRST,SECOND,BYSTANDER,REPORT=4725177,5033980,5041518,5041519,4620906


def make(seq=0,done=(66996,),level=50):
    return flow(130 if seq==255 else 351,seq,done,level,Q)


def offer():
    f=make()
    assert f.plans.get(Q)
    denied=f.on_talk((1<<32)|OFFER,Q)
    assert not denied.rules and not scenes(denied) and not f.open
    assert any('scene 1:' in n and 'FadeOut' in n for n in denied.notes)
    with patch.object(ev,'_UNVERIFIED_TERMINAL_FADE',frozenset()):
        assert not talk(make(done=[]),Q,OFFER) and not talk(make(level=49),Q,OFFER)
        for ok in (False,True):
            f=make()
            assert talk(f,Q,OFFER)==[0] and not ret(f,Q,0,0).rules
            assert talk(f,Q,OFFER)==[0]
            op,=ret(f,Q,0,1).rules
            assert (op['op'],op['seq'],op['npc'],op['instance'],op['scene'],op['result'])==(
                'accept',0,1008969,OFFER,0,1)
            assert scenes(ack(f,op,entry(1,Q),ok))==([1] if ok else [])
            if ok:
                assert not ret(f,Q,1).rules and not f.open


def visit(seq,site,npc,head,nxt):
    f=make(seq)
    assert not talk(f,Q,BYSTANDER) and not talk(f,Q,FIRST if seq==2 else SECOND)
    assert talk(f,Q,site)==[head] and not f.on_scene_return(Q,head,53,[0,0]).rules
    assert talk(f,Q,site)==[head] and not ret(f,Q,head,1).rules
    assert talk(f,Q,site)==[head]
    f.mirror.apply_entry(entry(nxt,Q))
    assert not ret(f,Q,head).rules
    for ok in (False,True):
        f=make(seq)
        assert talk(f,Q,site)==[head]
        if seq==2:
            assert f.using_cutscene_hold()
        op,=ret(f,Q,head).rules
        assert (op['op'],op['seq'],op['npc'],op['instance'],op['scene'],op['result'])==('talk',seq,npc,site,head,1)
        assert not ret(f,Q,head).rules
        assert not scenes(ack(f,op,entry(nxt,Q),ok))
        assert not f.open and f.mirror.active[Q]['seq']==(nxt if ok else seq)


def report():
    for choice in range(4):
        f=make(255)
        for args in ((),(0,),(1,),(1,4),(1,0xffffffff)):
            assert talk(f,Q,REPORT)==[9] and not ret(f,Q,9,*args).rules
        assert talk(f,Q,REPORT)==[9] and f.using_cutscene_hold()
        op,=ret(f,Q,9,1,choice).rules
        assert (op['op'],op['seq'],op['npc'],op['instance'],op['scene'],op['choice'],op['result'])==(
            'complete',255,1008700,REPORT,9,choice,1)
        assert not ret(f,Q,9,1,choice).rules
        ack(f,op)
        assert Q in f.mirror.completed


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        for key in (*SW,'OF_QUEST_VARS_SEED','OF_QUEST_VARS_COMPLETE'):
            with patch.dict(os.environ,{key:{'OF_QUEST_VARS_SEED':'off','OF_QUEST_VARS_COMPLETE':'first'}.get(key,'0')}):
                assert not make().plans.get(Q),key
        offer()
        visit(1,FIRST,1010078,2,2)
        visit(2,SECOND,1009959,6,255)
        report()
        print('PASS 65588: 0->1 replay only, 2, 6/606, 9/607, refusal, reload, four choices')
