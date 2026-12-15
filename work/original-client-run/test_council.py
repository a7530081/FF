"""65614 explicit confirmation is inferred. Replay the existing two follow-ups unmodified."""
import json
import os
from unittest.mock import patch
import event_flow as ev
from test_sastasha_quest import DATA,entry,flow,scenes
from test_companies import talk,ret
from test_beacon import ack,accept

Q,GIVER,GUARD,ALLY,REPORT=65614,5040743,3854439,4867572,5054069
SW=dict(OF_COUNCIL='1',OF_QUEST_TRIAL=str(Q),OF_SCENES_NEW='1',OF_QUEST_VARS='1')


def make(seq=0):
    return flow(155 if seq<2 else 132 if seq==255 else 133,seq,[65613],50,Q)


def audit():
    for q,scene in ((Q,1),(69422,9),(69423,2)):
        doc=json.loads((DATA.parent/f'story/scenes/{q}.json').read_bytes())
        steps=next(s['steps'] for s in doc['scenes'] if s['scene']==scene)
        assert [s['method'] for s in steps if s['method'] in ('FadeIn','FadeOut')][-1]=='FadeOut'


def confirmation():
    f=make(3)
    assert not talk(f,Q,ALLY)
    for raw in ([],[1],[1,0],[0,0],[0,0,0],[2,0,0],[1,0,0,0],[True,0,0],[1,-1,0]):
        assert talk(f,Q,GUARD)==[6]
        denied=f.on_scene_return(Q,6,0,raw)
        assert not denied.rules and not scenes(denied) and not f.open
    for status in (0x32,0x35,0x51):
        assert talk(f,Q,GUARD)==[6]
        denied=f.on_scene_return(Q,6,status,[1,0,0])
        assert not denied.rules and not scenes(denied) and not f.open
    assert talk(f,Q,GUARD)==[6] and not ret(f,Q,7).rules
    assert talk(f,Q,GUARD)==[6] and scenes(ret(f,Q,6,1))==[7] and not ret(f,Q,7,1).rules
    for ok in (False,True):
        assert talk(f,Q,GUARD)==[6]
        follow=f.on_scene_return(Q,6,0,[1,11,12])
        assert scenes(follow)==[7] and not follow.rules
        op,=ret(f,Q,7).rules
        assert (op['op'],op['seq'],op['previousScene'],op['scene'],op['instance'],op['raw'],op['result'])==(
            'talk',3,6,7,GUARD,[1],1)
        assert not ret(f,Q,7).rules
        assert not scenes(ack(f,op,entry(4 if ok else 3,Q),ok))


def offer():
    assert not talk(make(),Q,GIVER)
    original=ev.scene_interaction
    def recovered(docs,qid,step,base=None):
        if qid==Q and step['seq']==0:
            it=docs.interaction(qid,0,actor_id=base)
            assert it['scenes'][1]['fadeOutWithoutFadeIn']
            return dict(it,scenes=[dict(sc,fadeOutWithoutFadeIn=False) for sc in it['scenes']])
        return original(docs,qid,step,base)
    with patch.object(ev,'_UNVERIFIED_TERMINAL_FADE',frozenset()),patch.object(ev,'scene_interaction',recovered):
        accept(make(),Q,GIVER,entry(1,Q))


def visit(f,q,site,scene,nxt):
    assert talk(f,q,site)==[scene],(q,site,scene)
    op,=ret(f,q,scene).rules
    assert op['op']=='talk' and not scenes(ack(f,op,entry(nxt,q)))


def reward(f,q,site,scene,choice):
    assert talk(f,q,site)==[scene],(q,site,scene)
    op,=ret(f,q,scene,1,choice).rules
    assert op['op']=='complete' and op.get('choice',-1)==choice
    ack(f,op)
    assert q in f.mirror.completed


def followups():
    q=69422
    f=flow(132,0,[Q],50,q)
    assert talk(f,q,REPORT)==[0]
    op,=ret(f,q,0,1).rules
    assert scenes(ack(f,op,entry(1,q)))==[1] and scenes(ret(f,q,1))==[2] and not ret(f,q,2).rules
    for seq,site,scene,nxt in ((1,5098068,4,2),(2,5098073,6,3),(3,5098082,7,255)):
        visit(f,q,site,scene,nxt)
    for choice in range(4):
        reward(flow(132,255,[Q],50,q),q,5098073,9,choice)
    q=69423
    accept(flow(132,0,[69422],50,q),q,5098073,entry(1,q))
    f=flow(152,1,[69422],50,q)
    for site,scene,nxt in ((5098215,2,2),(5098572,3,3),(5098842,5,4),(5098850,6,255)):
        visit(f,q,site,scene,nxt)
    reward(flow(351,255,[69422],50,q),q,5034809,7,-1)


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        audit()
        for key in (*SW,'OF_QUEST_VARS_SEED','OF_QUEST_VARS_COMPLETE'):
            with patch.dict(os.environ,{key:{'OF_QUEST_VARS_SEED':'off','OF_QUEST_VARS_COMPLETE':'first'}.get(key,'0')}):
                assert not make().plans.get(Q),key
        assert make().plans.get(Q)
        offer()
        visit(make(1),Q,GIVER,2,2)
        visit(make(2),Q,ALLY,4,3)
        confirmation()
        visit(make(4),Q,ALLY,10,255)
        for choice in range(4):
            reward(make(255),Q,REPORT,11,choice)
        followups()
        print('PASS 65614 strict 6 -> 7, 69422 and 69423. Consent wire and fade recovery OPEN.')
