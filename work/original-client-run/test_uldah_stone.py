"""Offline malachite interactions with the three local placements and the report NPC."""
import os
import struct
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import event_flow as ev
import quest_trial as qt
import station_flow as st

DATA=Path(__file__).resolve().parents[2]/'data'/'original-client'
Q=66039
NPC=3629834
SITES=[(2001368,3951891,2),(2001369,3951893,5),(2001735,4161181,8)]
SW=dict.fromkeys(('OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN',
                  'OF_QUEST_EVENT_ENEMIES','OF_QUEST_ALLOW_HANDOVER','OF_QUEST_REPORT_TRADE'),'1')
SW['OF_QUEST_TRIAL']=str(Q)


def entry(seq,bh=0):
    return dict(slot=0,quest=Q,seq=seq,vars=[0,bh<<4,0,0,0,0],counters=dict(UI8BH=bh))


def flow(seq=1,bh=0,done=(65864,)):
    plans=ev.QuestPlans.load(DATA/'quests/playable.json')
    qt.apply(plans)
    st.apply(plans,ev.served_capabilities())
    m=ev.QuestMirror()
    m.level,m.completed=10,set(done)
    if seq:
        m.apply_entry(entry(seq,bh))
    return ev.EventFlow(ev.NpcTable.load(DATA/'npcs/140.json'),plans,m,
                        scene_docs=qt.scene_docs(ev.sf.SceneDocs(DATA/'quests/scenes')))


def scenes(step):
    assert not any('flow error' in n for n in step.notes),step.notes
    return [struct.unpack_from('<H',p,12)[0] for k,_,p in step.packets if k=='EventPlay']


def click(f,site=NPC):
    return scenes(f.on_talk((1<<32)|site,Q))


def ret(f,n,*values,status=0):
    step=f.on_scene_return(Q,n,status,[*values,0,0])
    scenes(step)
    return step


def test():
    for key in [*SW,'OF_QUEST_VARS_SEED']:
        with patch.dict(os.environ,{key:'off' if key=='OF_QUEST_VARS_SEED' else '0'}):
            assert not flow(0).plans.get(Q),key
    assert not click(flow(0,done=()))
    for yes in (0,1):
        f=flow(0)
        assert click(f)==[0]
        assert [r['op'] for r in ret(f,0,yes).rules]==['accept']*yes
    assert not click(flow())
    for obj,site,scene in SITES:
        f=flow()
        assert click(f,site)==[scene]
        assert not ret(f,scene,status=53).rules and not f.open
        assert click(f,site)==[scene]
        f.mirror.apply_entry(entry(255,3))
        assert not ret(f,scene).rules and not f.open
        f=flow()
        front=SimpleNamespace(evflow=f,in_world=True,zoning=False,a=SimpleNamespace(territory=140),
                              free=[1,2,3],next_id=0x40000001,c=SimpleNamespace(ipc=lambda *a,**kw:None),
                              L=lambda _:None)
        assert st.spawn_objects(front)==3 and st.spawn_objects(front)==0
        aid=f.table.entity_of['eobj',site]
        assert scenes(f.on_talk(aid,Q))==[scene]
        op,=ret(f,scene).rules
        assert (op['op'],op['seq'],op['scene'],op['eobj'],op['instance'])==('interact',1,scene,obj,site)
        assert 'eventItem' not in op and 'result' not in op and not ret(f,scene).rules
        reply=f.on_rules(dict(type='quest-result',ctx=op['ctx'],op='interact',questId=Q,accepted=True,
                              entry=entry(1),cleared=False,updated=[]))
        assert not reply.rules and not scenes(reply) and not f.open and f.mirror.active[Q]['seq']==1
    for n in (1,2,4):
        assert not click(flow(255,n))
    f=flow(255,3)
    assert click(f)==[10]
    assert not ret(f,10,0).rules and not f.open
    for ok,bh in [(False,3),(True,3),(True,0)]:
        f=flow(255,3)
        assert click(f)==[10]
        step=ret(f,10,1)
        assert not scenes(step)
        op,=step.rules
        assert (op['op'],op['seq'],op['scene'],op['npc'],op['instance'],op['raw'])==(
            'hand-over',255,10,1002061,NPC,[1])
        assert [(it['eventItemId'],it['count']) for it in op['items']]==[(2000369,3)]
        reply=f.on_rules(dict(type='quest-result',ctx=op['ctx'],op='hand-over',questId=Q,accepted=ok,
                              entry=entry(255,bh) if ok else None,cleared=False,updated=[]))
        assert scenes(reply)==([11] if ok and not bh else []), reply.notes
        if ok and not bh:
            assert not ret(f,11,0).rules and not f.open
            assert click(f)==[11]
            claim,=ret(f,11,1,0).rules
            assert (claim['op'],claim['npc'],claim['choice'])==('complete',1002061,0)
            assert not ret(f,11,1,0).rules
        else:
            assert not f.open
    print('PASS 66039 three searches, cancellation, confirmed three-stone handover and reward retry')


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        test()
