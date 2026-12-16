"""Sastasha 65781. All steps use local tables and isolated event state, never a running game."""
import os
import struct
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import duty_finder as df
import event_flow as ev
import quest_trial as qt
import station_flow as st

Q = 65781
DATA = Path(__file__).resolve().parents[2] / 'data' / 'original-client'
SW = dict(OF_QUEST_TRIAL=str(Q), OF_DUTY='1', OF_SCENES_NEW='1')


def entry(seq,quest=Q):
    return dict(quest=quest,slot=0,seq=seq,vars=[0]*6)


def flow(area,seq=0,done=(66209,),level=15,quest=Q):
    plans=ev.QuestPlans.load(DATA/'quests/playable.json')
    qt.apply(plans)
    st.apply(plans,ev.served_capabilities())
    docs=qt.scene_docs(ev.sf.SceneDocs(DATA/'quests/scenes'))
    mirror=ev.QuestMirror()
    mirror.level,mirror.completed=level,set(done)
    if seq:
        mirror.apply_entry(entry(seq,quest))
    return ev.EventFlow(ev.NpcTable.load(DATA/f'npcs/{area}.json'),plans,mirror,scene_docs=docs)


def scenes(step):
    assert not any('flow error' in n for n in step.notes),step.notes
    return [struct.unpack_from('<H',p,12)[0] for k,_,p in step.packets if k=='EventPlay']


def talk(f,site):
    return scenes(f.on_talk((1<<32)|site,Q))


def ret(f,scene,*args):
    return f.on_scene_return(Q,scene,0,[*args,0,0])


def test():
    for key in (*SW,'OF_DUTY_COMBAT'):
        with patch.dict(os.environ,{key:'0'}):
            assert not flow(128).plans.get(Q),key
    assert not talk(flow(128,done=()),1673081)
    assert not talk(flow(128,level=14),1673081)
    for prior in (66209,66210):
        f=flow(128,done=(prior,))
        assert talk(f,1673081)==[0],prior
        assert not ret(f,0,0).rules and not f.open
        assert talk(f,1673081)==[0]
        op,=ret(f,0,1).rules
        assert (op['op'],op['npc'],op['instance'])==('accept',1000972,1673081)
        assert scenes(f.on_rules(dict(type='quest-result',ctx=op['ctx'],questId=Q,op='accept',accepted=True,
                                    entry=entry(1),cleared=False,updated=[])))==[1]
        assert not ret(f,1).rules and not f.open
    for seq,zone,site,npc,scene in [(1,129,4203677,1003621,2),(2,138,6238941,1017075,3),
                                    (3,138,4082815,1004472,5),(255,128,1673081,1000972,21)]:
        f=flow(zone,seq)
        assert not talk(f,site+1)
        assert talk(f,site)==[scene],seq
        f.mirror.apply_entry(entry(4))
        assert not ret(f,scene,1).rules and not f.open
        f=flow(zone,seq)
        if seq==255:
            assert talk(f,site)==[scene] and not ret(f,scene,0).rules
        assert talk(f,site)==[scene]
        op,=ret(f,scene,1).rules
        assert op['op']==('complete' if seq==255 else 'talk')
        assert (op['npc'],op['instance'],op['seq'],op['scene'])==(npc,site,seq,scene)
        if seq != 255:
            receipt=dict(type='quest-result',ctx=op['ctx'],questId=Q,op='talk',accepted=True,
                         entry=entry(seq+1),slot=0,cleared=False,updated=[])
            for change in (dict(ctx=op['ctx']+1),dict(questId=66213),dict(slot=2),
                           dict(entry=entry(255)),dict(accepted=1),dict(op='accept')):
                r=f.on_rules(dict(receipt,**change))
                assert f.mirror.active[Q]['seq']==seq and f.open and not r.rules, change
            f.on_rules(receipt)
            assert f.mirror.active[Q]['seq']==seq+1
            f.on_rules(dict(receipt,entry=entry(seq)))
            assert f.mirror.active[Q]['seq']==seq+1
            if seq==3:
                # OriginalFront emits each updated entry separately after a duty award.
                f.on_rules(dict(type='quest-update',entry=entry(255)))
                assert f.mirror.active[Q]['seq']==255
    reminders=[(2,129,4203677,4),(3,138,6238941,6),(3,129,4203677,13),(4,138,4082815,20)]
    for seq,first in ((3,7),(4,14)):
        for n,site in enumerate([4082876,4082878,4082920,4082923,4082962,4082963]):
            reminders.append((seq,138,site,first+n))
    for seq,zone,site,scene in reminders:
        f=flow(zone,seq)
        assert talk(f,site)==[scene],(seq,site)
        assert not ret(f,scene).rules and not f.open
    assert not talk(flow(128,4),1673081)
    # Native EObj 2002696 has distinct guides for content rows 4 and 28.
    def guide(f,handler=1900548,site=4374460):
        return f.on_talk((1<<32)|site,handler).rules
    f=flow(138,4)
    for handler in (852725,1900605,721668):
        assert not guide(f,handler)
    assert not guide(f,site=4374461) and not guide(flow(138,3)) and not guide(flow(129,4))
    assert guide(f)==[dict(type='trial-duty-guide',cfc=4)] and not f.open
    sent=[]
    bridge=SimpleNamespace(link=SimpleNamespace(send=lambda **msg:sent.append(msg)))
    for tokens in (set(),{'finder','finder-auto'}):
        assert not df.register_guide(bridge,4,tokens)
    assert df.register_guide(bridge,4,{'finder'}) and not df.register_guide(bridge,4,{'finder'})
    assert len(sent)==1 and sent[0]['op']=='register' and sent[0]['cfc']==4
    assert f.mirror.active[Q]['seq']==4
    print('PASS 65781 both prerequisites, 21 NPC interactions, wrong guide and stale rejection, manual CFC4 registration only')


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        test()
