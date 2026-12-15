"""Offline 66251. Contact scenes, targeted emote, paired trade and choice."""
import os
import struct
from types import SimpleNamespace
from unittest.mock import patch

import bridge_front as bf
import event_flow as ev
from test_sastasha_quest import flow, scenes

Q=66251
GIVER,WRITER,HOST=2339530,4249560,1146516
SW=dict.fromkeys(('OF_CONTACT','OF_QUEST_REPORT_TRADE','OF_QUEST_ALLOW_HANDOVER',
                  'OF_QUEST_EMOTE','OF_QUEST_VARS','OF_SCENES_NEW'),'1')
SW['OF_QUEST_TRIAL']=str(Q)


def entry(seq,items,receipt=0):
    return dict(quest=Q,slot=0,seq=seq,vars=[0,items,0,0,0,0],reportTradeConfirmed=receipt)


def make(seq=0,items=0,receipt=0):
    f=flow(152,0,[66246],21,Q)
    if seq:
        f.mirror.apply_entry(entry(seq,items,receipt))
    return f


def talk(f,site=HOST):
    return scenes(f.on_talk((1<<32)|site,Q))


def ret(f,scene,*args,status=0):
    return f.on_scene_return(Q,scene,status,[*args,0,0])


def ack(f,op,e,accepted=True):
    return f.on_rules(dict(type='quest-result',questId=Q,ctx=op['ctx'],op=op['op'],accepted=accepted,entry=e))


def test():
    for key in [*SW,'OF_QUEST_VARS_SEED']:
        with patch.dict(os.environ,{key:'off'}):
            f=make()
            assert not ev._available(f.plans,f.mirror,Q),key
            assert not talk(f,GIVER)
    f=make()
    assert ev._available(f.plans,f.mirror,Q)
    f.mirror.completed.clear()
    assert not talk(f,GIVER)
    f=make()
    assert talk(f,GIVER)==[0] and not ret(f,0,0).rules
    assert talk(f,GIVER)==[0]
    op,=ret(f,0,1).rules
    assert (op['op'],op['seq'],op['instance'],op['scene'])==('accept',0,GIVER,0)
    assert scenes(ack(f,op,entry(1,16)))==[90]
    assert not ret(f,90).rules
    for seq,site,base in [(1,WRITER,1006188),(2,HOST,1000580)]:
        assert talk(f,site)==[seq+1]
        op,=ret(f,seq+1).rules
        assert (op['op'],op['seq'],op['npc'],op['instance'],op['scene'])==('talk',seq,base,site,seq+1)
        assert not scenes(ack(f,op,entry(seq+1,17)))
    assert talk(f)==[4] and not ret(f,4).rules
    target=(1<<32)|HOST
    wrong=f.on_client(994,struct.pack('<QIH2x',target,Q,10))
    assert scenes(wrong)==[6] and not wrong.rules and not ret(f,6).rules
    assert f.mirror.active[Q]['seq']==3
    b=object.__new__(bf.BridgeConn)
    msgs=[]
    b.evflow=f
    b.in_world,b.zoning,b.player=True,False,1
    b.L=lambda _:None
    b.send=lambda *a,**kw:None
    b.rules_id=lambda _:None
    b.link=SimpleNamespace(send=lambda **m:msgs.append(m))
    b._e19_trigger(struct.pack('<H2xIIII4xQ',500,11,0,0,0,target))
    assert msgs==[dict(type='emote',emote=11,target='1000580')]
    assert f.mirror.active[Q]['seq']==3 and not f.open
    result=dict(type='quest-update',entry=entry(255,17))
    assert scenes(f.on_rules(result))==[5]
    duplicate=f.on_client(994,struct.pack('<QIH2x',target,Q,11))
    assert not duplicate.packets and not duplicate.rules and Q in f.open
    assert not ret(f,5).rules and not scenes(f.on_rules(result))
    assert talk(f)==[7] and not ret(f,7,0).rules
    assert talk(f)==[7]
    op,=ret(f,7,1).rules
    assert not scenes(ack(f,op,entry(255,17))) and not f.open
    assert talk(f)==[7]
    op,=ret(f,7,1).rules
    assert (op['op'],op['seq'],op['scene'],op['npc'],op['instance'],op['result'])==(
        'hand-over',255,7,1000580,HOST,1)
    assert op['raw']==[1] and op['items']==[dict(eventItemId=x,count=1) for x in (2000573,2000574)]
    assert scenes(ack(f,op,entry(255,0,1000580)))==[8]
    step=ret(f,8)
    assert scenes(step)==[9] and not step.rules
    assert not ret(f,9,0).rules and not f.open
    for items,receipt in [(0,0),(17,1000580),(1,0),(0,1000540)]:
        assert not talk(make(255,items,receipt))
    for args in ((),(1,),(1,3),(1,0xffffffff)):
        f=make(255,0,1000580)
        assert talk(f)==[9] and not ret(f,9,*args).rules
    for choice in range(3):
        f=make(255,0,1000580)
        assert talk(f)==[9]
        op,=ret(f,9,1,choice).rules
        assert (op['op'],op['scene'],op['choice'],op['instance'])==('complete',9,choice,HOST)
        assert not ret(f,9,1,choice).rules
    print('PASS 66251 offer, two talks, targeted dance, two items and three reward choices')


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        test()
