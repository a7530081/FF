"""66213 manual duty entry and dialogue. Reuse the isolated Sastasha front fixture."""
import os
from types import SimpleNamespace
from unittest.mock import patch

import duty_finder as df
from test_sastasha_quest import entry, flow, scenes

Q=66213
SW=dict(OF_QUEST_TRIAL=str(Q),OF_SCENES_NEW='1',OF_DUTY='1')


def make(area,seq=0,done=(66212,),level=16):
    return flow(area,seq,done,level,Q)


def talk(f,site):
    return scenes(f.on_talk((1<<32)|site,Q))


def ret(f,scene,ok=1):
    return f.on_scene_return(Q,scene,0,[ok,0,0])


def guide(f,handler=1900546,site=4374469):
    return f.on_talk((1<<32)|site,handler).rules


def test():
    for key in (*SW,'OF_DUTY_COMBAT'):
        with patch.dict(os.environ,{key:'0'}):
            assert not make(132).plans.get(Q),key
    assert not talk(make(132,done=(65781,)),1140490)
    assert not talk(make(132,level=15),1140490)
    f=make(132)
    assert talk(f,1140490)==[0] and not ret(f,0,0).rules and not f.open
    assert talk(f,1140490)==[0]
    op,=ret(f,0).rules
    assert (op['op'],op['npc'],op['instance'],op['seq'],op['scene'])==('accept',1000100,1140490,0,0)
    assert scenes(f.on_rules(dict(type='quest-result',ctx=op['ctx'],questId=Q,op='accept',accepted=True,
                                  entry=entry(1,Q),cleared=False,updated=[])))==[1]
    assert not ret(f,1).rules and not f.open
    for seq,area,npc,site,scene in [(1,148,1004612,4084697,2),(255,132,1000100,1140490,14)]:
        f=make(area,seq)
        assert not talk(f,site+1)
        assert talk(f,site)==[scene]
        f.mirror.apply_entry(entry(2,Q))
        assert not ret(f,scene).rules and not f.open
        f=make(area,seq)
        if seq==255:
            assert talk(f,site)==[scene] and not ret(f,scene,0).rules
        assert talk(f,site)==[scene]
        op,=ret(f,scene).rules
        assert op['op']==('complete' if seq==255 else 'talk')
        assert (op['npc'],op['instance'],op['seq'],op['scene'])==(npc,site,seq,scene)
    for seq in (1,2):
        f=make(148,seq)
        for n,site in enumerate((4089310,4089311,4084782,4084784,4084785)):
            scene=(3 if seq==1 else 8)+n
            assert talk(f,site)==[scene],(seq,site)
            assert not ret(f,scene).rules and not f.open
    f=make(148,2)
    assert talk(f,4084697)==[13] and not ret(f,13).rules and not f.open
    assert not talk(make(132,2),1140490)
    for handler in (852626,1900592,721668,1900548):
        assert not guide(f,handler)
    assert not guide(f,site=4374470) and not guide(make(148,1)) and not guide(make(132,2))
    assert guide(f)==[dict(type='trial-duty-guide',cfc=2)] and not f.open
    sent=[]
    b=SimpleNamespace(link=SimpleNamespace(send=lambda **msg:sent.append(msg)))
    for tokens in (set(),{'finder','finder-auto'}):
        assert not df.register_guide(b,2,tokens)
    assert df.register_guide(b,2,{'finder'}) and not df.register_guide(b,2,{'finder'})
    assert len(sent)==1 and sent[0]['op']=='register' and sent[0]['cfc']==2
    assert f.mirror.active[Q]['seq']==2
    print('PASS 66213: 14 interactions, 15 scenes, prerequisite, stale and duplicate rejection, manual CFC2 guide only')


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        test()
