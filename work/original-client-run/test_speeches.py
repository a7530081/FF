"""66047 offline trial. All six orders, fresh mirrors after every speech, no services."""
import os
from itertools import permutations
from types import SimpleNamespace
from unittest.mock import patch

import station_flow as st
from test_sastasha_quest import flow,scenes

Q=66047
SW=dict(OF_QUEST_TRIAL=str(Q),OF_SCENES_NEW='1',OF_ROOM_WARP='1',OF_QUEST_VARS='1',
        OF_QUEST_EOBJ='1',OF_QUEST_EOBJ_SPAWN='1')
SITES={133:(2001690,4106969,7),131:(2001691,4106943,9),129:(1001029,4054953,10)}


def entry(seq,done=()):
    return dict(quest=Q,slot=0,seq=seq,vars=[int(129 in done),16*int(133 in done)+int(131 in done),0,0,0,0])


def make(zone,seq=0,done=(),previous=(65879,),level=20):
    f=flow(zone,0,previous,level,Q)
    if seq:
        f.mirror.apply_sync(dict(level=level,completed=list(previous),active=[entry(seq,done)]))
    return f


def talk(f,site):
    return scenes(f.on_talk((1<<32)|site,Q))


def ret(f,scene,*args,status=0):
    return f.on_scene_return(Q,scene,status,[*args,0,0])


def spawn(f):
    b=SimpleNamespace(evflow=f,free=[8],next_id=50001,a=SimpleNamespace(territory=f.table.territory),
                      in_world=True,zoning=False,c=SimpleNamespace(ipc=lambda *args,**kw:None),L=lambda s:None)
    count=st.spawn_objects(b)
    assert st.spawn_objects(b)==0
    return count


def visible(f):
    return {n['instanceId'] for n in f.table.visible(f.mirror,f.plans)} & {4170055,4170056}


def test():
    for key in [*SW,'OF_QUEST_VARS_COMPLETE']:
        with patch.dict(os.environ,{key:'first' if key=='OF_QUEST_VARS_COMPLETE' else 'off'}):
            assert not make(212).plans.get(Q),key
    assert not talk(make(212,previous=()),4170055) and not talk(make(212,level=19),4170055)
    f=make(212)
    assert visible(f)=={4170055} and not talk(f,4170056)
    assert talk(f,4170055)==[0] and not ret(f,0,0).rules
    assert talk(f,4170055)==[0]
    op,=ret(f,0,1).rules
    assert (op['op'],op['instance'],op['seq'],op['scene'])==('accept',4170055,0,0)
    ack=f.on_rules(dict(type='quest-result',op='accept',accepted=True,questId=Q,ctx=op['ctx'],entry=entry(1)))
    assert scenes(ack)==[1] and not ret(f,1).rules
    f=make(140,1)
    assert talk(f,3985698)==[2]
    op,=ret(f,2).rules
    assert (op['op'],op['npc'],op['instance'],op['scene'])==('talk',1003785,3985698,2)
    for zone,(actor,site,head) in SITES.items():
        f=make(zone,2)
        assert not talk(f,site+1)
        assert not talk(make(212,2),site)
        assert talk(f,site)==[head],zone
        assert not ret(f,head,1,status=53).rules and not f.open
        if zone==129:
            for args in ([],[0],[1,1]):
                assert talk(f,site)==[10]
                no=ret(f,10,*args)
                assert not scenes(no) and not no.rules and not f.open
        else:
            assert talk(f,site)==[head] and not ret(f,head,1).rules
        assert talk(f,site)==[head]
        if zone==129:
            assert scenes(ret(f,10,1))==[11]
        f.mirror.apply_entry(entry(2,[zone]))
        assert not ret(f,11 if zone==129 else head).rules and not f.open
    for order in permutations(SITES):
        done=set()
        for zone in order:
            actor,site,head=SITES[zone]
            f=make(zone,2,done)
            if zone==129:
                assert talk(f,site)==[10]
                yes=ret(f,10,1)
                assert scenes(yes)==[11] and not yes.rules
                step=ret(f,11)
            else:
                assert spawn(f)==1,zone
                obj=f.table.spawned[50001][1]
                assert (obj['eobjBaseId'],obj['instanceId'])==(actor,site)
                if zone==133:
                    assert not any(e['instanceId']==site for e in f.table.doc['eobjs'])
                    assert [round(x,3) for x in obj['position']]==[-49.755,7.021,-114.816]
                assert scenes(f.on_talk(50001,Q))==[head]
                step=ret(f,head)
            assert len(step.rules)==1,(zone,step.notes)
            op,=step.rules
            assert (op['seq'],op['instance'],op['scene'],op['result'])==(2,site,head,1)
            assert (op['op'],op.get('npc') or op.get('eobj'))==('talk' if zone==129 else 'interact',actor)
            done.add(zone)
            seq=255 if len(done)==3 else 2
            f.on_rules(dict(type='quest-result',op=op['op'],accepted=True,questId=Q,ctx=op['ctx'],entry=entry(seq,done)))
            assert not talk(f,site)
            relog=make(zone,seq,done)
            assert not spawn(relog) and not talk(relog,site)
    f=make(212,255)
    assert visible(f)=={4170056} and not talk(f,4170055)
    assert talk(f,4170056)==[33] and not ret(f,33,0).rules
    assert talk(f,4170056)==[33]
    op,=ret(f,33,1).rules
    assert (op['op'],op['npc'],op['instance'],op['scene'],op['choice'])==('complete',1005122,4170056,33,-1)
    print('PASS speeches: six orders, Level-only site, Limsa yes/no, cancellation, relog, duplicates and phased report')


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        test()
