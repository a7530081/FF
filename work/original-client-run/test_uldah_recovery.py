"""Offline recovery trial. No native dialogue is inferred for the three bodies."""
from itertools import permutations
import os
from unittest.mock import patch

import event_flow as ev
import quest_trial as qt
import station_flow as st
from test_uldah_stone import DATA, scenes

Q=66154
NPC=3967311
SW=dict.fromkeys(('OF_SCENES_NEW','OF_QUEST_EVENT_ENEMIES','OF_QUEST_ALLOW_HANDOVER','OF_QUEST_REPORT_TRADE'),'1')
SW['OF_QUEST_TRIAL']=str(Q)


def entry(seq,sites=(),bh=None):
    n=len(sites)
    if bh is None:
        bh=3 if seq==255 else int(2 in sites)
    return dict(slot=0,quest=Q,seq=seq,vars=[n*16+int(1 in sites),bh*16+int(0 in sites),n*16,0,0,0])


def flow(seq=0,sites=(),bh=None,done=(66046,)):
    plans=ev.QuestPlans.load(DATA/'quests/playable.json')
    qt.apply(plans)
    st.apply(plans,ev.served_capabilities())
    m=ev.QuestMirror()
    m.level,m.completed=17,set(done)
    if seq:
        m.apply_entry(entry(seq,sites,bh))
    return ev.EventFlow(ev.NpcTable.load(DATA/'npcs/145.json'),plans,m,
                        scene_docs=qt.scene_docs(ev.sf.SceneDocs(DATA/'quests/scenes')))


def click(f):
    return scenes(f.on_talk((1<<32)|NPC,Q))


def ret(f,n,yes):
    step=f.on_scene_return(Q,n,0,[yes,0,0])
    scenes(step)
    return step


def reply(f,op,e):
    result=f.on_rules(dict(type='quest-result',ctx=op['ctx'],op=op['op'],questId=Q,accepted=e is not None,
                           entry=e,cleared=False,updated=[]))
    assert not result.rules
    return scenes(result)


def test():
    for key in SW:
        with patch.dict(os.environ,{key:'0'}):
            assert not flow().plans.get(Q),key
    assert not click(flow(done=()))
    f=flow()
    assert click(f)==[0] and not ret(f,0,0).rules and not f.open
    assert click(f)==[0]
    op,=ret(f,0,1).rules
    assert (op['op'],op['npc'],op['seq'],op['instance'],op['scene'])==('accept',1003929,0,NPC,0)
    assert reply(f,op,entry(1))==[1] and not ret(f,1,1).rules and not f.open
    for order in permutations(range(3)):
        for n,i in enumerate(order):
            f=flow(1,order[:n])
            for fake in (3975203,1003942+i,NPC,*(3975199+j for j in order[:n])):
                assert not f.on_talk((1<<32)|fake,Q).rules and not f.open
            site=3975199+i
            f.table.spawned[745]=('npc',f.table.by_instance[site])
            for target,accept in [(745,False),((1<<32)|site,True)]:
                step=f.on_talk(target,Q)
                assert not scenes(step),step.notes
                op,=step.rules
                assert (op['op'],op['npc'],op['seq'],op['instance'])==('talk',1003942+i,1,site)
                assert 'scene' not in op
                assert not reply(f,op,entry(255 if n==2 else 1,order[:n+1]) if accept else None) and not f.open
    assert not click(flow(255,bh=2))
    f=flow(255)
    assert click(f)==[19] and not ret(f,19,0).rules and not f.open
    for bh in (None,3,0):
        f=flow(255)
        assert click(f)==[19]
        op,=ret(f,19,1).rules
        assert (op['op'],op['scene'],op['instance'],op['raw'])==('hand-over',19,NPC,[1])
        assert [(it['eventItemId'],it['count']) for it in op['items']]==[(2000399,3)]
        assert reply(f,op,None if bh is None else entry(255,bh=bh))==([20] if bh==0 else [])
        if bh==0:
            assert not ret(f,20,0).rules and not f.open
            f=flow(255,bh=0)
            assert click(f)==[20]
            claim,=ret(f,20,1).rules
            assert (claim['op'],claim['scene'],claim['instance'],claim['seq'])==('complete',20,NPC,255)
    print('PASS 66154 six recovery orders, wrong sites, duplicate after reload, trade confirmation and reward retry')


def camp_reports():
    from test_sastasha_quest import flow as visit
    def play(f,q,site):
        return scenes(f.on_talk((1<<32)|site,q))
    def answer(f,q,scene,*params):
        return f.on_scene_return(q,scene,0,[*params,0,0]).rules
    for q,zone,site,scene,items in ((66045,212,4147225,3,(3550,3552,3547,5824)),
                                   (66155,145,3967311,8,(2697,2685,5824))):
        for pick in (*range(len(items)),*items):
            f=visit(zone,255,(),18,q)
            for values in ((0,), (1,), (1,len(items)), (1,99999)):
                assert play(f,q,site)==[scene], (q,values)
                assert not answer(f,q,scene,*values) and not f.open, (q,values)
            assert play(f,q,site)==[scene]
            op,=answer(f,q,scene,1,pick)
            assert (op['op'],op['choice'])==('complete',pick)
    f=visit(212,1,(66045,),18,66046)
    assert play(f,66046,4170096)==[2]
    assert not answer(f,66046,2) and not f.open
    assert play(f,66046,4148852)==[1]
    op,=answer(f,66046,1)
    assert (op['op'],op['npc'])==('talk',1005015)
    f=visit(145,255,(66045,),18,66046)
    assert play(f,66046,3967311)==[3]
    assert answer(f,66046,3,1)[0]['op']=='complete'
    print('PASS camp report choices, reminder and no-choice completion')


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        test()
        camp_reports()
        os.environ.update(OF_QUEST_VARS='1',OF_QUEST_TRADE_MULTI='1')
        test()
