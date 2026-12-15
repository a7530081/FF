"""Offline 65843 crevice: inventory selection and placement receipt do not grant kills."""
import os
import struct
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import event_flow as ev
import quest_trial as qt
import station_flow as st

DATA=Path(__file__).resolve().parents[2]/'data'/'original-client'
Q=65843
SW=dict.fromkeys(('OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN',
                  'OF_QUEST_EVENT_ENEMIES'),'1')
SW['OF_QUEST_TRIAL']=str(Q)


def entry(bh,al=0):
    return dict(slot=0,quest=Q,seq=1,vars=[al,bh<<4,0,0,0,0],counters=dict(UI8BH=bh,UI8AL=al))


def flow(seq=1,bh=1,al=0,done=(69388,)):
    plans=ev.QuestPlans.load(DATA/'quests/playable.json')
    qt.apply(plans)
    st.apply(plans,ev.served_capabilities())
    m=ev.QuestMirror()
    m.level,m.completed=4,set(done)
    if seq:
        m.apply_entry(dict(entry(bh,al),seq=seq))
    return ev.EventFlow(ev.NpcTable.load(DATA/'npcs/141.json'),plans,m,
                        scene_docs=qt.scene_docs(ev.sf.SceneDocs(DATA/'quests/scenes')))


def scenes(step):
    assert not any('flow error' in n for n in step.notes),step.notes
    return [struct.unpack_from('<H',p,12)[0] for k,_,p in step.packets if k=='EventPlay']


def click(f,site=3505674):
    return scenes(f.on_talk((1<<32)|site,Q))


def ret(f,n,*values,status=0):
    return f.on_scene_return(Q,n,status,[*values,0,0])


def test():
    for key in [*SW,'OF_QUEST_VARS_SEED']:
        with patch.dict(os.environ,{key:'off' if key=='OF_QUEST_VARS_SEED' else '0'}):
            assert not flow(0).plans.get(Q),key
    assert not click(flow(0,done=()),2464318)
    for yes in (0,1):
        f=flow(0)
        assert click(f,2464318)==[0]
        assert [r['op'] for r in ret(f,0,yes).rules]==['accept']*yes
    for values,status in [((),0),((1,),0),((2000211,),0),((2000212,1),0),((2000212,),53)]:
        f=flow()
        assert click(f)==[1]
        assert not ret(f,1,*values,status=status).rules and not f.open
    f=flow()
    assert click(f)==[1]
    f.mirror.apply_entry(entry(0))
    assert not ret(f,1,2000212).rules and not f.open
    assert not click(flow(bh=0)) and not click(flow(al=1))
    for ok,bh in [(False,1),(True,1),(True,0)]:
        f=flow()
        front=SimpleNamespace(evflow=f,in_world=True,zoning=False,a=SimpleNamespace(territory=141),
                              free=[1,2,3],next_id=0x40000001,c=SimpleNamespace(ipc=lambda *a,**kw:None),
                              L=lambda _:None)
        assert st.spawn_objects(front)==1 and st.spawn_objects(front)==0
        aid=f.table.entity_of['eobj',3505674]
        assert scenes(f.on_talk(aid,Q))==[1]
        op,=ret(f,1,2000212).rules
        assert (op['op'],op['seq'],op['scene'],op['eobj'],op['instance'],op['eventItem'],op['result'])==(
            'interact',1,1,2000268,3505674,2000212,1)
        assert not ret(f,1,2000212).rules
        msg=dict(type='quest-result',ctx=op['ctx'],op='interact',questId=Q,accepted=ok,
                 entry=entry(bh) if ok else None,cleared=False,updated=[])
        reply=f.on_rules(msg)
        assert not reply.rules and scenes(reply)==([2] if ok and not bh else []),reply.notes
        if ok and not bh:
            assert not ret(f,2,1).rules and not click(f)
        assert not f.open and not scenes(f.on_rules(msg)) and f.mirror.active[Q]['seq']==1
    for choice in (None,0,1,2,3):
        f=flow(255,0)
        assert click(f,2464318)==[13]
        operations=ret(f,13,*([0] if choice is None else [1,choice])).rules
        assert [(m['op'],m['choice']) for m in operations]==([] if choice is None else [('complete',choice)])
    print('PASS 65843 crevice, strict ore selection, placement receipt, notice and four reward choices')


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        test()
