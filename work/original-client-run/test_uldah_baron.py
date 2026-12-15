"""Offline Ul'dah stations 11-16. Host replies, territory changes and kill credits are synthetic."""
import os
import struct
from pathlib import Path
from unittest.mock import patch

import event_flow as ev
import quest_trial as qt
import station_flow as st

DATA=Path(__file__).resolve().parents[2]/'data'/'original-client'
SW=dict.fromkeys(('OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_EVENT_ENEMIES',
                  'OF_QUEST_ALLOW_HANDOVER','OF_QUEST_REPORT_TRADE'),'1')
SW['OF_QUEST_TRIAL']='69389'


def entry(q,seq,bh=0):
    return dict(slot=0,quest=q,seq=seq,vars=[0,bh<<4,0,0,0,0],counters=dict(UI8BH=bh))


def scenes(step):
    assert not any('flow error' in n for n in step.notes),step.notes
    return [struct.unpack_from('<H',p,12)[0] for k,_,p in step.packets if k=='EventPlay']


def test():
    plans=ev.QuestPlans.load(DATA/'quests/playable.json')
    qt.apply(plans)
    st.apply(plans,ev.served_capabilities())
    mirror=ev.QuestMirror()
    mirror.level,mirror.completed=10,{66039}
    flows={zone:ev.EventFlow(ev.NpcTable.load(DATA/f'npcs/{zone}.json'),plans,mirror,
                            scene_docs=qt.scene_docs(ev.sf.SceneDocs(DATA/'quests/scenes'))) for zone in (140,141)}
    def click(site):
        return scenes(f.on_talk((1<<32)|site,q))

    def ret(scene,*values,status=0):
        step=f.on_scene_return(q,scene,status,[*values,0,0])
        scenes(step)
        return step

    def answer(op,state=None,ok=True):
        done=ok and op['op']=='complete'
        assert op['questId']==q
        step=f.on_rules(dict(type='quest-result',ctx=op['ctx'],op=op['op'],questId=q,accepted=ok,
                             entry=state if ok else None,cleared=done,completeFlag=done,updated=[]))
        assert not step.rules
        return scenes(step)

    for q,start,issuer,end,receiver,reward,initial in [
            (65865,140,3629834,140,3629823,1,1),(65866,140,3629823,141,3955852,4,1),
            (69389,141,3955852,141,3955852,5,1),(65868,141,3955852,140,3629823,2,255),
            (65869,140,3629823,140,3629896,1,255),(65870,140,3629897,140,3629898,1,255)]:
        f=flows[start]
        assert ev._available(plans,mirror,q),q
        assert click(issuer)==[0],q
        assert not ret(0,0).rules and not f.open
        assert click(issuer)==[0]
        accept,=ret(0,1).rules
        assert accept['op']=='accept'
        assert answer(accept,entry(q,initial,int(q==65868)))==([1] if q==69389 else [])
        if q==69389:
            assert not ret(1).rules
        assert not f.open
        f=flows[end]
        if q in (65865,69389):
            assert reward not in click(receiver) and not f.open
            f.on_rules(dict(type='quest-update',entry=entry(q,255),questId=q))
        if q==65866:
            assert not click(receiver)
            assert click(3929701)==[1]
            talk,=ret(1).rules
            assert talk['op']=='talk' and talk['npc']==1001604
            assert not answer(talk,entry(q,255,1))
        if q in (65866,65868):
            trade=reward-1
            item=2000377 if q==65866 else 2000381
            mirror.apply_entry(entry(q,255,2))
            assert not click(receiver)
            mirror.apply_entry(entry(q,255,1))
            assert click(receiver)==[trade]
            assert not ret(trade,0).rules and not f.open
            assert click(receiver)==[trade]
            assert not ret(trade,1,status=53).rules and not f.open
            assert click(receiver)==[trade]
            mirror.apply_entry(entry(q,255,0))
            assert not ret(trade,1).rules and not f.open
            mirror.apply_entry(entry(q,255,1))
            for ok,left in [(False,1),(True,1),(True,0)]:
                assert click(receiver)==[trade]
                step=ret(trade,1)
                assert not scenes(step)
                give,=step.rules
                assert (give['op'],give['seq'],give['scene'],give['instance'],give['result'],give['raw'])==(
                    'hand-over',255,trade,receiver,1,[1])
                assert give['items']==[dict(eventItemId=item,count=1)]
                assert answer(give,entry(q,255,left),ok)==([reward] if ok and not left else [])
            assert not ret(reward,0).rules and not f.open
        assert click(receiver)==[reward],q
        complete,=ret(reward,1,0).rules
        assert complete['op']=='complete'
        assert not answer(complete) and not f.open and q in mirror.completed
        assert not click(receiver)
        print('PASS',q,'offer, report, single completion')


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        test()
