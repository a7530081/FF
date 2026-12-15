"""66979. Independent guard receipts and exact soothe target, offline only."""
import os
import struct
from types import SimpleNamespace
from unittest.mock import patch
import bridge_front as bf
import event_flow as ev
from test_sastasha_quest import entry,flow,scenes
from test_beacon import accept,ack
from test_companies import talk,ret

Q,GIVER,MAN=66979,4620907,4841545
SW=dict.fromkeys(('OF_UNREST','OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_EMOTE'),'1')
SW['OF_QUEST_TRIAL']=str(Q)


def state(seq,proof=0):
    e=entry(seq,Q)
    if seq==3:
        e.update(counters=dict(guardMask=proof))
        e['vars'][0]=int(bool(proof))
    if seq==255:
        e.update(counters=dict(soothed=proof),reportEmoteConfirmed=bool(proof))
        e['vars'][0]=proof
    return e


def make(seq=0,proof=0,done=(66978,),level=50):
    f=flow(130 if seq<3 else 141,0,done,level,Q)
    if seq:
        f.mirror.apply_entry(state(seq,proof))
    return f


def visit(f,seq,site,scene,nxt):
    assert talk(f,Q,site)==[scene] and not f.on_scene_return(Q,scene,53,[0,0]).rules
    assert talk(f,Q,site)==[scene]
    op,=ret(f,Q,scene).rules
    assert (op['op'],op['seq'],op['instance'],op['scene'],op['result'])==('talk',seq,site,scene,1)
    assert not ret(f,Q,scene).rules and not scenes(ack(f,op,nxt))


def visits():
    assert not talk(make(done=[]),Q,GIVER) and not talk(make(level=49),Q,GIVER)
    f=make()
    accept(f,Q,GIVER,state(1))
    assert not talk(f,Q,4620906)
    with patch.object(ev,'_UNVERIFIED_TERMINAL_FADE',frozenset()):
        visit(f,1,4620906,2,state(2))
    visit(f,2,4101490,3,state(3))
    guards=[(2464927,4,1),(3955852,6,2)]
    for (site,scene,bit),(other,head,_) in (guards,guards[::-1]):
        f=make(3)
        assert not talk(f,Q,4264496)
        visit(f,3,site,scene,state(3,bit))
        f=make(3,bit)
        assert talk(f,Q,site)==[scene+1] and not ret(f,Q,scene+1).rules
        assert not talk(f,Q,4264496)
        visit(f,3,other,head,state(4))
        visit(f,4,4264496,9,state(5))
        visit(f,5,MAN,13,state(255))
        f=make(3)
        assert talk(f,Q,site)==[scene]
        f.mirror.apply_entry(state(3,bit))
        assert not ret(f,Q,scene).rules


def soothe():
    f=make(255)
    assert not talk(f,Q,4264496)
    assert talk(f,Q,MAN)==[15] and not ret(f,Q,15).rules
    target=(1<<32)|MAN
    wrong=f.on_client(994,struct.pack('<QIH2x',target,Q,34))
    assert scenes(wrong)==[17] and not wrong.rules and not ret(f,Q,17).rules
    b=object.__new__(bf.BridgeConn)
    b.evflow=f
    b.in_world,b.zoning,b.player=True,False,1
    b.L=lambda _:None
    b.send=lambda *a,**kw:None
    b.rules_id=lambda _:None
    msgs=[]
    b.link=SimpleNamespace(send=lambda **m:msgs.append(m))
    def emote(actor,n=35):
        b._e19_trigger(struct.pack('<H2xIIII4xQ',500,n,0,0,0,actor))
    for actor in (0,MAN,(1<<32)|1009049,(2<<32)|MAN,(1<<32)|4264496):
        emote(actor)
        assert msgs[-1]['target']!='1009049'
    emote(target,34)
    emote(target)
    assert msgs[-1]==dict(type='emote',emote=35,target='1009049')
    assert talk(f,Q,MAN)==[15] and not ret(f,Q,15,1,0).rules
    f.mirror.apply_entry(dict(state(255,1),reportEmoteConfirmed=False))
    assert not talk(f,Q,MAN)
    assert not scenes(f.on_rules(dict(type='quest-update',entry=state(255,1))))
    assert talk(f,Q,MAN)==[16]
    duplicate=f.on_client(994,struct.pack('<QIH2x',target,Q,35))
    assert not duplicate.packets and not duplicate.rules and Q in f.open
    assert not ret(f,Q,16,0).rules
    for choice in range(4):
        f=make(255,1)
        assert talk(f,Q,MAN)==[16] and not ret(f,Q,16,1,4).rules
        assert talk(f,Q,MAN)==[16]
        op,=ret(f,Q,16,1,choice).rules
        assert (op['op'],op['scene'],op['instance'],op['choice'],op['result'])==('complete',16,MAN,choice,1)
        assert not ret(f,Q,16,1,choice).rules
        ack(f,op)
        assert Q in f.mirror.completed


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        for key in (*SW,'OF_QUEST_VARS_SEED','OF_QUEST_VARS_COMPLETE'):
            with patch.dict(os.environ,{key:{'OF_QUEST_VARS_SEED':'off','OF_QUEST_VARS_COMPLETE':'first'}.get(key,'0')}):
                assert not make().plans.get(Q),key
        assert make().plans.get(Q)
        visits()
        soothe()
        print('PASS 66979 both guard orders, retalk, relog, targeted soothe and four choices. Scene 2 replay only.')
