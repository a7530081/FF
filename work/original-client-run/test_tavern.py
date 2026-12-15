"""Offline tavern acceptance, Inventory, inferred use, WalkOut and claim."""
import os
import struct
from types import SimpleNamespace
import bridge_front as bf
from unittest.mock import patch

from test_sastasha_quest import flow,entry,scenes
from test_companies import talk,ret

Q=69395
BAR,DRUNK,WATCH=1146551,3767183,3767199
SW=dict(OF_TAVERN='1',OF_SCENES_NEW='1',OF_QUEST_VARS='1')


def state(seq):
    e=entry(seq,Q)
    if seq==1:
        e['vars'][1]=16
    return e


def make(seq=1):
    f=flow(153,0,[66261],22,Q)
    if seq:
        f.mirror.apply_entry(state(seq))
    return f


def use(f,site=DRUNK,item=2003006,value=1):
    return f.on_client(953,struct.pack('<QIIB7x',(1<<32)|site,Q,item,value))


def ack(f,op,seq,ok=True):
    return f.on_rules(dict(type='quest-result',questId=Q,ctx=op['ctx'],op=op['op'],accepted=ok,
                           **(dict(entry=state(seq)) if seq else dict(cleared=True,completeFlag=True))))


def run():
    notes=[]
    bridge=SimpleNamespace(link=True,L=notes.append)
    for kind in (2,8):
        packet=struct.pack('<BBxxIHHH2xQI',0,kind,2003006,1,0,0,(1<<32)|DRUNK,0)
        assert bf.BridgeConn._item_action(bridge,473,packet)==(kind==2)
        assert 'TAVERN 473 type=%d' % kind in notes[-1]
    f=make()
    f.table.territory=152
    assert not use(f).rules
    f=make()
    assert talk(f,Q,DRUNK)==[2]
    assert not ret(f,Q,2,1).rules and f.mirror.active[Q]['seq']==1
    f=make(0)
    assert talk(f,Q,BAR)==[0]
    assert not ret(f,Q,0,0).rules and not f.open
    f.mirror.apply_entry(entry(1,66262))
    assert not talk(f,Q,BAR)
    f=make(0)
    assert talk(f,Q,BAR)==[0]
    step=ret(f,Q,0,1)
    op,=step.rules
    assert (op['op'],op['seq'],op['scene'],op['instance'])==('accept',0,0,BAR)
    assert scenes(step)+scenes(ack(f,op,1))==[1]
    assert not ret(f,Q,1).rules and not f.open
    for actor,scene in ((WATCH,4),(DRUNK,2)):
        assert talk(f,Q,actor)==[scene]
        assert not use(f).rules
        assert not ret(f,Q,scene).rules and not f.open
    assert f.mirror.active[Q]['seq']==1
    for kwargs in (dict(item=2003007),dict(site=WATCH),dict(value=0)):
        assert not use(f,**kwargs).rules and not f.open
    f.mirror.apply_entry(entry(1,Q))
    assert not use(f).rules
    f=make()
    op,=use(f).rules
    assert not scenes(ack(f,op,1,False)) and not f.open
    op,=use(f).rules
    assert (op['op'],op['seq'],op['scene'],op['instance'],op['npc'],op['eventItem'],op['result'])==(
        'interact',1,3,DRUNK,1002934,2003006,1)
    assert not use(f).rules and scenes(ack(f,op,255))==[3]
    assert not use(f).rules and not ret(f,Q,3).rules and not f.open
    f=make(255)
    assert not use(f).rules and not talk(f,Q,DRUNK)
    assert talk(f,Q,WATCH)==[6] and not ret(f,Q,6).rules
    assert talk(f,Q,BAR)==[5] and not ret(f,Q,5,0).rules
    assert talk(f,Q,BAR)==[5]
    op,=ret(f,Q,5,1).rules
    assert (op['op'],op['seq'],op['scene'],op['instance'],op['choice'])==('complete',255,5,BAR,-1)
    ack(f,op,0)
    assert Q in f.mirror.completed and not talk(f,Q,BAR)
    for key,value in (('OF_TAVERN','0'),('OF_SCENES_NEW','0'),('OF_QUEST_VARS','0'),('OF_QUEST_VARS_SEED','off')):
        with patch.dict(os.environ,{key:value}):
            assert not use(make()).rules


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        run()
    print('TAVERN offline OK (953 inferred)')
