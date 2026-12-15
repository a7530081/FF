"""66196 manual duty entry and dialogue. Reuse the isolated Sastasha front fixture."""
import os
from types import SimpleNamespace
from unittest.mock import patch

import duty_finder as df
from test_sastasha_quest import entry, flow, scenes

Q=66196
SW=dict(OF_QUEST_TRIAL=str(Q),OF_SCENES_NEW='1',OF_DUTY='1',OF_QUEST_BATTLE='instance',OF_QB_PROMPT='1',OF_QB44='1')


def make(area,seq=0,done=(66214,),level=17):
    return flow(area,seq,done,level,Q)


def talk(f,site):
    return scenes(f.on_talk((1<<32)|site,Q))


def ret(f,scene,ok=1):
    return f.on_scene_return(Q,scene,0,[ok,0,0])


def guide(f,handler=1900547,site=4374438):
    return f.on_talk((1<<32)|site,handler).rules


def test():
    for key in (*SW,'OF_DUTY_COMBAT'):
        with patch.dict(os.environ,{key:'0'}):
            assert not make(130).plans.get(Q),key
    assert not talk(make(130,done=(65781,)),3146810)
    assert not talk(make(130,level=16),3146810)
    f=make(130)
    assert talk(f,3146810)==[0] and not ret(f,0,0).rules and not f.open
    assert talk(f,3146810)==[0]
    op,=ret(f,0).rules
    assert (op['op'],op['npc'],op['instance'],op['seq'],op['scene'])==('accept',1001353,3146810,0,0)
    assert scenes(f.on_rules(dict(type='quest-result',ctx=op['ctx'],questId=Q,op='accept',accepted=True,
                                  entry=entry(1,Q),cleared=False,updated=[])))==[1]
    assert not ret(f,1).rules and not f.open
    for seq,area,npc,site,scene in [(1,130,1004621,4088929,2),(2,140,1002285,3921235,3),(255,130,1001353,3146810,13)]:
        f=make(area,seq)
        assert not talk(f,site+1)
        assert talk(f,site)==[scene]
        f.mirror.apply_entry(entry(3,Q))
        assert not ret(f,scene).rules and not f.open
        f=make(area,seq)
        if seq==255:
            assert talk(f,site)==[scene] and not ret(f,scene,0).rules
        assert talk(f,site)==[scene]
        op,=ret(f,scene).rules
        assert op['op']==('complete' if seq==255 else 'talk')
        assert (op['npc'],op['instance'],op['seq'],op['scene'])==(npc,site,seq,scene)
    with patch.dict(os.environ,{'OF_QB_BIND':'strict'}):
        assert not make(130).plans.get(Q)
    for seq,area,site,scene in [(2,140,4088938,4),(2,140,4088939,5),(2,130,4088929,6),
                                (3,140,4088938,7),(3,140,4088939,8),(3,140,3921235,9)]:
        f=make(area,seq)
        assert talk(f,site)==[scene],(seq,site)
        result=ret(f,scene)
        assert not scenes(result) and not result.rules and not f.open
    assert not talk(make(130,3),4088929)
    assert not talk(make(140,4),3921235)
    assert not talk(make(130,5),4088929)
    f=make(130,4)
    assert talk(f,4088929)==[10]
    assert not ret(f,10).rules  # A bare scene return cannot enter or credit the battle.
    f=make(140,3)
    for handler in (852467,1900575,721668,1900546):
        assert not guide(f,handler)
    assert not guide(f,site=4374439) and not guide(make(140,2)) and not guide(make(130,3))
    assert guide(f)==[dict(type='trial-duty-guide',cfc=3)] and not f.open
    sent=[]
    b=SimpleNamespace(link=SimpleNamespace(send=lambda **msg:sent.append(msg)))
    for tokens in (set(),{'finder','finder-auto'}):
        assert not df.register_guide(b,3,tokens)
    assert df.register_guide(b,3,{'finder'}) and not df.register_guide(b,3,{'finder'})
    assert len(sent)==1 and sent[0]['op']=='register' and sent[0]['cfc']==3
    assert f.mirror.active[Q]['seq']==3
    print('PASS 66196: 11 interactions, 12 scenes, reminders isolated from QB44, manual CFC3 guide only')


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        test()
