"""Offline 66110. Synthetic rules receipts and inventory, no live services."""
import os
import struct
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import event_flow as ev
import quest_trial as qt
import inventory_flow as inv
import bridge_front as bridge

Q=66110
DATA=Path(__file__).resolve().parents[2]/'data/original-client'
SW=dict(OF_QUEST_TRIAL='66110',OF_QUEST_VARS='1',OF_SCENES_NEW='1',OF_ROOM_WARP='1')
PEOPLE=[(3994670,2),(4102245,5),(4102248,8),(4091628,11),(4092796,14)]


def entry(seq,mask=0):
    return dict(quest=Q,slot=0,seq=seq,vars=[mask.bit_count(),0,0,0,0,0],counters={'campTalkMask':mask})


def flow(seq=0,mask=0):
    plans=ev.QuestPlans.load(DATA/'quests/playable.json')
    qt.apply(plans)
    m=ev.QuestMirror()
    m.apply_sync(dict(level=20,completed=[66158],active=[entry(seq,mask)] if seq else []))
    zone=212 if seq==255 else 145
    f=ev.EventFlow(ev.NpcTable.load(DATA/f'npcs/{zone}.json'),plans,m,
                   scene_docs=qt.scene_docs(ev.sf.SceneDocs(DATA/'quests/scenes')))
    f.bag=inv.InventoryMirror({})
    f.equipped_item=lambda slot:f.bag.slots.get((1000,slot),{}).get('item',0)
    return f


def dress(f,body=2995,legs=3306):
    f.bag.apply([dict(c=1000,s=3,item=body,qty=1),dict(c=1000,s=6,item=legs,qty=1)])


def talk(f,site):
    return f.on_talk((1<<32)|site,Q)


def scenes(step):
    assert not any('flow error' in n for n in step.notes),step.notes
    return [struct.unpack_from('<H',p,12)[0] for k,_,p in step.packets if k=='EventPlay']


def ret(f,scene,*args):
    return f.on_scene_return(Q,scene,0,[*args,0,0])


def test():
    for key in [*SW,'OF_QUEST_VARS_COMPLETE']:
        with patch.dict(os.environ,{key:'first' if key=='OF_QUEST_VARS_COMPLETE' else 'off'}):
            f=flow()
            assert not ev._available(f.plans,f.mirror,Q),key
    f=flow()
    assert ev._available(f.plans,f.mirror,Q),(f.plans.get(Q) or {}).get('requirements')
    assert scenes(talk(f,3967311))==[0]
    assert not ret(f,0,0).rules and not f.open
    assert scenes(talk(f,3967311))==[0]
    accept=ret(f,0,1).rules[0]
    assert (accept['op'],accept['scene'],accept['instance'],accept['seq'])==('accept',0,3967311,0)
    f.bag.item_level=17
    loot=dict(itemLevel=0,changed=[dict(c=0,s=i,item=item,qty=1) for i,item in enumerate((2995,3306))])
    steps=[]
    b=SimpleNamespace(evflow=f,inv_mirror=f.bag,_events_apply=steps.append,_events_spawn=lambda:None)
    bridge.BridgeConn._events_rules(b,dict(type='quest-result',questId=Q,op='accept',accepted=True,
                                         ctx=accept['ctx'],entry=entry(1),reward=dict(loot=loot)))
    assert f.bag.item_level==17
    assert scenes(steps[0])==[1] and not ret(f,1).rules
    assert sum(k=='UpdateInventorySlot' for k,_,_ in steps[0].packets)==2
    assert [f.bag.slots[0,i]['item'] for i in range(2)]==[2995,3306]
    for site,head in PEOPLE+[(4102255,20)]:
        seq=3 if head==20 else 1
        f=flow(seq)
        for gear in [(0,0),(2995,0),(0,3306),(3306,2995)]:
            dress(f,*gear)
            assert scenes(talk(f,site))==[head],site
            assert scenes(ret(f,head))==[head+2]
            assert not ret(f,head+2).rules and not f.open
        dress(f)
        assert scenes(talk(f,site))==[head]
        assert scenes(ret(f,head))==[head+1]
        dress(f,0,0)
        assert not ret(f,head+1).rules and not f.open
    f=flow(1)
    dress(f)
    mask=0
    for index in (4,0,3,2,1):
        site,head=PEOPLE[index]
        assert scenes(talk(f,site))==[head]
        assert scenes(ret(f,head))==[head+1]
        op=ret(f,head+1).rules[0]
        assert (op['op'],op['instance'],op['seq'],op['scene'])==('talk',site,1,head)
        mask|=1<<index
        f.on_rules(dict(type='quest-result',questId=Q,ctx=op['ctx'],op='talk',accepted=True,
                        entry=entry(1 if mask!=31 else 2,mask)))
        assert not scenes(talk(f,site))
        assert not scenes(talk(flow(1,mask),site))
    assert f.mirror.active[Q]['seq']==2
    dress(f,0,0)
    assert scenes(talk(f,4102241))==[19]
    assert ret(f,19).rules[0]['scene']==19
    f=flow(3)
    dress(f)
    assert scenes(talk(f,4102255))==[20]
    assert scenes(ret(f,20))==[21]
    assert ret(f,21).rules[0]['scene']==20
    f=flow(255)
    assert scenes(talk(f,4170055))==[24]
    assert not ret(f,24,0).rules
    assert scenes(talk(f,4170055))==[24]
    op=ret(f,24,1).rules[0]
    assert (op['scene'],op['instance'],op['op'],op['choice'])==(24,4170055,'complete',-1)
    print('PASS disguise grant, partial gear reminders, live swaps, five credits, relog, follow-up, reward')


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        test()
