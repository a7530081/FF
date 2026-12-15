"""Offline Limsa envoy checks. No flight can credit its own arrival."""
import os
import struct
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import event_flow as ev
import quest_trial as qt
import station_flow as st

DATA = Path(__file__).resolve().parents[2] / 'data' / 'original-client'
Q = 66082
SW = dict.fromkeys(('OF_ROOM_WARP','OF_SCENES_NEW','OF_QUEST_ALLOW_HANDOVER','OF_QUEST_REPORT_TRADE',
                    'OF_QUEST_EOBJ','OF_QUEST_EOBJ_SPAWN','OF_QUEST_VARS'),'1')
SW['OF_QUEST_TRIAL']='66043,66082'


def entry(seq,q=Q):
    return dict(slot=0,quest=q,seq=seq,vars=[0,17 if seq<=5 else 16,0,0,0,0])


def flow(area,seq=0,done=(66081,),q=Q):
    plans=ev.QuestPlans.load(DATA/'quests/playable.json')
    qt.apply(plans)
    st.apply(plans,ev.served_capabilities())
    docs=qt.scene_docs(ev.sf.SceneDocs(DATA/'quests/scenes'))
    m=ev.QuestMirror()
    m.level,m.completed=14,set(done)
    if seq:
        m.apply_entry(entry(seq,q))
    return ev.EventFlow(ev.NpcTable.load(DATA/f'npcs/{area}.json'),plans,m,scene_docs=docs)


def scenes(step):
    assert not any('flow error' in n for n in step.notes),step.notes
    return [struct.unpack_from('<H',p,12)[0] for k,_,p in step.packets if k=='EventPlay']


def talk(f,site):
    return scenes(f.on_talk((1<<32)|site,Q))


def ret(f,scene,*args,status=0,q=Q):
    return f.on_scene_return(q,scene,status,[*args,0,0])


def answer(f,op,seq,ok=True):
    return f.on_rules(dict(type='quest-result',ctx=op['ctx'],questId=Q,op=op['op'],
                           accepted=ok,entry=entry(seq) if ok else None,cleared=False,updated=[]))


def test():
    for key in [*SW,'OF_QUEST_VARS_SEED']:
        with patch.dict(os.environ,{key:'off' if key=='OF_QUEST_VARS_SEED' else '0'}):
            assert not flow(129).plans.get(Q),key
    assert not talk(flow(129,done=()),4054953)
    for take in (0,1):
        f=flow(129)
        assert talk(f,4054953)==[2]
        assert ret(f,2,take).rules==[dict(type='command-room-entry',questId=Q,scene=2)]*take
        f=flow(198)
        assert talk(f,4087076)==[0]
        s=ret(f,0,take)
        assert [m['op'] for m in s.rules]==['accept']*take
        if take:
            assert scenes(answer(f,s.rules[0],1))==[1]
            assert not ret(f,1).rules and not f.open
    f=flow(129)
    assert talk(f,4054953)==[2]
    f.mirror.apply_entry(entry(1))
    assert not ret(f,2,1).rules
    for seq,area,site,n in [(1,128,1673081,3),(2,128,4081477,4),(4,132,4081627,11),
                             (6,132,1141020,24),(8,130,4087565,35)]:
        for args in (([0],[1]) if seq in (2,6) else ([],)):
            f=flow(area,seq)
            assert talk(f,site)==[n],seq
            assert [m['op'] for m in ret(f,n,*args).rules]==([] if args==[0] else ['talk'])
    for q,seq,area,site,head in [(Q,3,128,4103500,7),(Q,7,132,4103572,29),
                                 (66043,3,132,4103568,7),(66043,7,128,4103502,29)]:
        for reply,status,stale in [([],0,0),([0],0,0),([1,1],0,0),([1],53,0),([1],0,1),([1],0,0)]:
            f=flow(area,seq,q=q)
            front=SimpleNamespace(evflow=f,in_world=True,zoning=False,a=SimpleNamespace(territory=area),
                                  free=[1,2,3],next_id=0x40000001,c=SimpleNamespace(ipc=lambda *a,**kw:None),
                                  L=lambda _:None)
            assert st.spawn_objects(front)==1 and st.spawn_objects(front)==0
            aid=f.table.entity_of['eobj',site]
            assert scenes(f.on_talk(aid,q))==[head]
            step=ret(f,head,*reply,q=q)
            assert not step.rules
            if reply==[1]:
                assert scenes(step)==[head+1]
                if stale:
                    f.mirror.apply_entry(entry(seq+1,q))
                moves=ret(f,head+1,status=status,q=q).rules
                assert moves==[dict(type='envoy-flight',questId=q,instance=site,scene=head+1)]*(not status and not stale)
                assert not ret(f,head+1,q=q).rules
            assert not f.open
    for seq,area,site,head,letter in [(5,133,3854439,16,2000458),(255,131,2621121,42,2000459)]:
        f=flow(area,seq)
        assert talk(f,site)==[head]
        f.mirror.active[Q]['vars'][1]=16 if seq==5 else 17
        assert not ret(f,head,1).rules and not f.open
        for reply,ok in [([0],False),([1,2],False),([1],False),([1],True)]:
            f=flow(area,seq)
            assert talk(f,site)==[head]
            s=ret(f,head,*reply)
            assert not scenes(s)
            if reply!=[1]:
                assert not s.rules and not f.open
                continue
            op,=s.rules
            assert (op['op'],op['raw'],op['items'][0]['eventItemId'])==('hand-over',[1],letter)
            after=answer(f,op,6 if seq==5 else 255,ok)
            if not ok:
                assert not scenes(after) and not f.open
                continue
            assert scenes(after)==[head+1] and scenes(ret(f,head+1))==[head+2]
            end=ret(f,head+2)
            if seq==255:
                assert scenes(end)==[45]
                assert [m['op'] for m in ret(f,45,1).rules]==['complete']
            else:
                assert not end.rules and not f.open
    print('PASS 66082 guide, scenes, two routes, stale and interrupted flights, letters and reward')


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        test()
