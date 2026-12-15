"""66993 offline recruitment. Test every order in each city without a live session."""
import os
from itertools import permutations
from unittest.mock import patch
import event_flow as ev
from test_sastasha_quest import entry,flow,scenes
from test_beacon import accept,ack
from test_companies import talk,ret

Q,GIVER=66993,4853161
SW=dict(OF_RECRUITMENT='1',OF_SCENES_NEW='1',OF_QUEST_VARS='1',OF_QUEST_TRIAL=str(Q))
CITIES={
    2:(128,[(1009133,4867562,3),(1003282,4102426,4),(1000915,4055708,6),(1000918,1904987,8),(1001000,1673111,10)]),
    5:(133,[(1009138,4867579,14),(1009139,4867576,15),(1000248,1141267,17),(1006263,4258824,19)]),
    8:(131,[(1009135,4867584,26),(1009136,4867585,27),(1001679,3862196,29),(1001657,2654303,31),(1001691,2682191,33)]),
}


def state(seq,mask=0):
    e=entry(seq,Q)
    if seq in CITIES:
        e.update(counters=dict(recruitmentMask=mask))
        e['vars'][0]=mask.bit_count()
    return e


def make(zone=351,seq=0,done=(66992,),level=50):
    f=flow(zone,0,done,level,Q)
    if seq:
        f.mirror.apply_entry(state(seq))
    return f


def visit(f,seq,site,scene,nxt):
    assert talk(f,Q,site)==[scene],(seq,site,scene)
    op,=ret(f,Q,scene).rules
    assert (op['op'],op['seq'],op['scene'],op['instance'],op['result'])==('talk',seq,scene,site,1)
    assert not ret(f,Q,scene).rules
    assert not scenes(ack(f,op,nxt)) and not f.open
    assert f.mirror.active[Q]['seq']==nxt['seq']
    return op['npc']


def interviews(seq):
    zone,actors=CITIES[seq]
    f=make(zone,seq)
    n=len(actors)
    if seq==5:
        assert not talk(f,Q,4867577)  # present only
    _,site,scene=actors[0]
    for bad in (entry(seq,Q),state(seq,1<<n),state(seq,(1<<n)-1),dict(state(seq,0),vars=[1]*6)):
        f.mirror.apply_entry(bad)
        assert not talk(f,Q,site)
    f.mirror.apply_entry(state(seq))
    assert talk(f,Q,site)==[scene] and not f.on_scene_return(Q,scene,53,[0,0]).rules
    assert talk(f,Q,site)==[scene] and not ret(f,Q,scene,1).rules
    assert talk(f,Q,site)==[scene]
    f.mirror.apply_entry(state(seq,1))
    assert not ret(f,Q,scene).rules
    for mask in range(1,(1<<n)-1):
        reloaded=ev.EventFlow(f.table,f.plans,ev.QuestMirror(),scene_docs=f.scene_docs)
        reloaded.mirror.apply_entry(state(seq,mask))
        for i,(_,level,head) in enumerate(actors):
            assert talk(reloaded,Q,level)==([] if mask & (1<<i) else [head])
            if reloaded.open:
                assert not reloaded.on_scene_return(Q,head,53,[0,0]).rules
    count=0
    for order in permutations(range(n)):
        f.mirror.apply_entry(state(seq))
        mask=0
        for i in order:
            base,level,head=actors[i]
            mask|=1<<i
            last=mask==(1<<n)-1
            assert visit(f,seq,level,head,state(seq+1) if last else state(seq,mask))==base
            assert not talk(f,Q,level)
        count+=1
    return count


def route():
    assert not talk(make(),Q,GIVER)
    assert not talk(make(131,9),Q,4867567)
    with patch.object(ev,'_UNVERIFIED_TERMINAL_FADE',frozenset()):
        assert not talk(make(done=[]),Q,GIVER) and not talk(make(level=49),Q,GIVER)
        accept(make(),Q,GIVER,state(1))
        for seq,zone,level,scene in [(1,129,4867564,2),(3,128,4867563,12),(4,133,4867572,13),
                                     (6,132,4867571,22),(7,131,4867567,25),(9,131,4867567,35)]:
            visit(make(zone,seq),seq,level,scene,state(255 if seq==9 else seq+1))
    f=make(351,255)
    assert talk(f,Q,GIVER)==[38] and not ret(f,Q,38,0).rules
    assert talk(f,Q,GIVER)==[38]
    op,=ret(f,Q,38,1).rules
    assert (op['op'],op['scene'],op['instance'],op['choice'],op['result'])==('complete',38,GIVER,-1,1)
    ack(f,op)
    assert Q in f.mirror.completed


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        for key in (*SW,'OF_QUEST_VARS_SEED','OF_QUEST_VARS_COMPLETE'):
            with patch.dict(os.environ,{key:{'OF_QUEST_VARS_SEED':'off','OF_QUEST_VARS_COMPLETE':'first'}.get(key,'0')}):
                assert not make().plans.get(Q),key
        assert make().plans.get(Q)
        route()
        assert [interviews(seq) for seq in (2,5,8)]==[120,24,120]
        print('PASS 66993: 264 city orders, all partial reload masks, duplicates, stale replies, reward. Scenes 1/35 offline only; 36 OPEN.')
