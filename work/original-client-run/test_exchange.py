"""Offline 65808 opt-in exchange. Synthetic mirrors, no saves or network."""
import json
import os
import struct
from pathlib import Path
from unittest.mock import patch

import event_flow as ev
import quest_trial as qt

Q=65808
DATA=Path(__file__).resolve().parents[2]/'data/original-client'
SW=dict.fromkeys(('OF_QUEST_EXCHANGE','OF_QUEST_VARS','OF_SCENES_NEW','OF_QUEST_REPORT_TRADE',
                  'OF_QUEST_ALLOW_HANDOVER'),'1')
MINFILIA=4170055
MUTAMIX=2465082


def entry(seq,items,receipt=0):
    return dict(quest=Q,slot=0,seq=seq,vars=[0,items,0,0,0,0],reportTradeConfirmed=receipt)


def flow(seq=0,items=0,receipt=0,zone=None):
    plans=ev.QuestPlans.load(DATA/'quests/playable.json')
    m=ev.QuestMirror()
    m.apply_sync(dict(level=20,completed=[66110],active=[entry(seq,items,receipt)] if seq else []))
    zone=zone or (141 if seq==1 else 212)
    docs=ev.sf.SceneDocs(DATA/'quests/scenes')
    if qt.enabled():
        qt.apply(plans)
        docs=qt.scene_docs(docs)
    return ev.EventFlow(ev.NpcTable.load(DATA/f'npcs/{zone}.json'),plans,m,scene_docs=docs)


def scenes(step):
    assert not any('flow error' in n for n in step.notes),step.notes
    return [struct.unpack_from('<H',p,12)[0] for k,_,p in step.packets if k=='EventPlay']


def talk(f,site):
    return scenes(f.on_talk((1<<32)|site,Q))


def ret(f,scene,*args,status=0):
    return f.on_scene_return(Q,scene,status,[*args,0,0])


def ack(f,op,e,accepted=True):
    return f.on_rules(dict(type='quest-result',questId=Q,ctx=op['ctx'],op=op['op'],accepted=accepted,entry=e))


def test():
    with patch.dict(os.environ,{'OF_QUEST_EXCHANGE':'0'}):
        f=flow()
        assert f.scene_docs.get(Q)==json.loads((DATA/'quests/scenes/65808.json').read_text(encoding='utf8'))
        assert not f.plans.get(Q).get('trial')
    for key in [*SW,'OF_QUEST_VARS_SEED']:
        if key!='OF_QUEST_EXCHANGE':
            with patch.dict(os.environ,{key:'off'}):
                f=flow()
                assert not ev._available(f.plans,f.mirror,Q),key
                assert not talk(f,MINFILIA)
    f=flow()
    assert ev._available(f.plans,f.mirror,Q)
    assert talk(f,MINFILIA)==[0] and not ret(f,0,0).rules
    assert talk(f,MINFILIA)==[0]
    op=ret(f,0,1).rules[0]
    assert (op['op'],op['seq'],op['npc'],op['instance'],op['scene'])==('accept',0,1005116,MINFILIA,0)
    assert not scenes(ack(f,op,entry(1,16))) and not f.open
    for seq,items,npc,site,head,item,next_entry in [
        (1,16,1001425,MUTAMIX,1,2000461,entry(255,1)),
        (255,1,1005116,MINFILIA,3,2000462,entry(255,0,1005116))]:
        f=flow(seq,items)
        for args in [[],[0],[1,0]]:
            assert talk(f,site)==[head]
            assert not ret(f,head,*args).rules and not f.open
        assert talk(f,site)==[head]
        assert not ret(f,head,1,status=53).rules and not f.open
        assert talk(f,site)==[head]
        refusal=ack(f,ret(f,head,1).rules[0],next_entry,False)
        assert not scenes(refusal) and not f.open
        assert talk(f,site)==[head]
        r=ret(f,head,1)
        assert not scenes(r) and len(r.rules)==1,(seq,r.notes,r.rules)
        op=r.rules[0]
        assert (op['op'],op['seq'],op['npc'],op['instance'],op['scene'])==('hand-over',seq,npc,site,head)
        assert op['raw']==[1] and op['items']==[dict(eventItemId=item,count=1)]
        assert not ret(f,head,1).rules
        result=ack(f,op,next_entry)
        assert scenes(result)==[head+1],result.notes
        assert not ret(f,head+1,0).rules and not f.open
        if seq==255:
            assert talk(f,MINFILIA)==[4]
            assert not ret(f,4,1,status=53).rules
        else:
            assert not talk(f,MUTAMIX)
    for items,receipt in [(0,0),(1,1005116),(16,0),(0,1001425)]:
        assert not talk(flow(255,items,receipt),MINFILIA)
    assert not talk(flow(1,1),MUTAMIX)
    assert not talk(flow(1,16,zone=212),MINFILIA)
    f=flow(255,1)
    assert talk(f,MINFILIA)==[3]
    assert not scenes(ack(f,ret(f,3,1).rules[0],entry(255,0))) and not f.open
    f=flow(255,0,1005116)
    assert talk(f,MINFILIA)==[4]
    op=ret(f,4,1).rules[0]
    assert (op['op'],op['seq'],op['npc'],op['instance'],op['scene'],op['choice'])==('complete',255,1005116,MINFILIA,4,-1)
    assert not ret(f,4,1).rules
    print('PASS exchange: official default, gates, scene 1/2 and 3/4, refusal, cancel, retry, relog, receipt')


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        test()
        with patch.dict(os.environ,{'OF_QUEST_TRIAL':'66110','OF_ROOM_WARP':'1','OF_QUEST_TRADE_MULTI':'1'}):
            test()
