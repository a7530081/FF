'''Offline ManSea009 equipment, banquet, guide and report checks.'''
import os
from pathlib import Path
import struct
from unittest.mock import patch

import bridge_front as bf
import event_flow as ev
import quest_trial as qt
import station_flow as st

DATA = Path(__file__).resolve().parents[2] / 'data' / 'original-client'
Q = 66081
SW = dict(OF_QUEST_TRIAL=str(Q),OF_ROOM_WARP='1',OF_SCENES_NEW='1',OF_QUEST_VARS='1')


def flow(seq=None, zone=129, done=(66226,)):
    plans = ev.QuestPlans.load(DATA/'quests/playable.json')
    qt.apply(plans)
    st.apply(plans, ev.served_capabilities())
    docs = qt.scene_docs(ev.sf.SceneDocs(DATA/'quests/scenes'))
    mirror = ev.QuestMirror()
    mirror.level, mirror.completed = 14, set(done)
    if seq is not None:
        mirror.apply_entry(dict(slot=0, quest=Q, seq=seq, vars=[0]*6))
    f = ev.EventFlow(ev.NpcTable.load(DATA/f'npcs/{zone}.json'), plans, mirror, scene_docs=docs)
    bag = bf.flow.InventoryMirror(dict(slots=[dict(c=0,s=7,item=3760)]))
    f.equipped_item = lambda slot: bag.slots.get((1000,slot),{}).get('item',0)
    f.equip = lambda item: bag.apply([dict(c=1000,s=7,item=item)])
    return f


def scenes(step):
    assert not any('flow error' in n for n in step.notes), step.notes
    return [struct.unpack_from('<H',p,12)[0] for k,_,p in step.packets if k=='EventPlay']


def talk(f, site=4054953):
    return scenes(f.on_talk((1<<32)|site,Q))


def reply(f, scene, *args):
    return f.on_scene_return(Q,scene,0,[*args,0,0])


def test():
    for gate in SW:
        with patch.dict(os.environ,{gate:'0'}):
            assert Q not in flow().plans.quests,gate
    assert not talk(flow(zone=128,done=()),1673081)
    for take in (0,1):
        f=flow(zone=128)
        assert talk(f,1673081)==[0]
        assert [m['op'] for m in reply(f,0,take).rules]==['accept']*take
    f=flow(1)
    assert talk(f,4146187)==[6]
    assert not reply(f,6).rules and not f.open
    for item in (0,3759,3760):
        f.equip(item)
        assert talk(f)==[2]
        step=reply(f,2)
        assert not step.rules
        if item!=3760:
            assert scenes(step)==[5] and not reply(f,5).rules and not f.open
        else:
            assert scenes(step)==[3] and scenes(reply(f,3))==[4]
            op,=reply(f,4).rules
            assert (op['op'],op['questId'],op['seq'],op['npc'])==('talk',Q,1,1001029)
            receipt=dict(type='quest-result',ctx=op['ctx'],op='talk',questId=Q,accepted=True,slot=0,
                         cleared=False,updated=[],entry=dict(quest=Q,seq=255,slot=0,vars=[0]*6))
            for change in (dict(ctx=op['ctx']+1),dict(op='accept'),dict(accepted=1),dict(slot=1),
                           dict(entry=dict(receipt['entry'],seq=1)),dict(cleared=True)):
                rejected=f.on_rules(dict(receipt,**change))
                assert f.mirror.active[Q]['seq']==1 and f.open and not rejected.rules, change
            f.on_rules(receipt)
            assert f.mirror.active[Q]['seq']==255 and not f.open
            f.on_rules(dict(receipt,entry=dict(receipt['entry'],seq=1)))
            assert f.mirror.active[Q]['seq']==255
    f=flow(1)
    f.equip(3760)
    assert talk(f)==[2] and scenes(reply(f,2))==[3] and scenes(reply(f,3))==[4]
    f.equip(0)
    assert not reply(f,4).rules and not f.open
    f=flow(1)
    f.mirror.active[Q]['vars'][0]=1
    assert not talk(f)
    for choice in ([],[0],[1],[2]):
        f=flow(255)
        assert talk(f)==[8]
        moves=reply(f,8,*choice).rules
        assert moves==[dict(type='command-room-entry',questId=Q,scene=8)]*(choice==[1]) and not f.open
    f=flow(255)
    assert talk(f)==[8]
    f.mirror.active.clear()
    assert not reply(f,8,1).rules
    for take in (0,1):
        f=flow(255,198)
        assert talk(f,4087076)==[7]
        assert [(m['op'],m['npc']) for m in reply(f,7,take).rules]==[('complete',1002694)]*take
    print('PASS 66081 boots in bag vs equipped, reminder, banquet, stale replies, guide and report')


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        test()
