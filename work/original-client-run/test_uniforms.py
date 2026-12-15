"""66996 offline. Cover every reachable mask and every possible next recipient."""
import os
from unittest.mock import patch
import event_flow as ev
from test_sastasha_quest import entry,flow,scenes
from test_beacon import accept,ack
from test_companies import talk,ret

Q,GIVER,FIRST,REPORT=66996,4264514,4867622,4725177
SW=dict(OF_UNIFORMS='1',OF_QUEST_VARS='1',OF_SCENES_NEW='1',OF_QUEST_ALLOW_HANDOVER='1',OF_QUEST_TRIAL=str(Q))


def state(seq,mask=0):
    e=entry(seq,Q)
    if seq==2:
        e.update(counters=dict(uniformMask=mask))
        e['vars'][:2]=[mask.bit_count(),(8-mask.bit_count())*16]
    return e


def make(seq=0,mask=0,done=(66995,),level=50):
    f=flow(156 if seq in (0,2) else 351,0,done,level,Q)
    if seq:
        f.mirror.apply_entry(state(seq,mask))
    return f


def visit(seq,site,scene,nxt):
    f=make(seq)
    assert talk(f,Q,site)==[scene] and not ret(f,Q,scene,1).rules
    assert talk(f,Q,site)==[scene]
    op,=ret(f,Q,scene).rules
    assert (op['op'],op['seq'],op['instance'],op['scene'],op['result'])==('talk',seq,site,scene,1)
    assert not scenes(ack(f,op,state(nxt)))


def trade(f,i,mask):
    head=4+3*i
    assert talk(f,Q,FIRST+i)==[head],(i,mask)
    step=ret(f,Q,head,1)
    op,=step.rules
    assert not scenes(step) and not ret(f,Q,head,1).rules
    assert (op['op'],op['seq'],op['instance'],op['scene'],op['npc'],op['eventItem'],op['result'])==(
        'hand-over',2,FIRST+i,head,1009141+i,2001315,1)
    assert op['items']==[dict(eventItemId=2001315,count=1)] and op['raw']==[1]
    assert f.mirror.active[Q]['vars']==state(2,mask)['vars']
    return op


def invalid():
    f=make(2)
    for args in ((),(0,),(1,0)):
        assert talk(f,Q,FIRST)==[4] and not ret(f,Q,4,*args).rules
    for ok,e in ((False,state(2,1)),(True,state(2,2)),(True,state(2)),(True,state(3)),
                 (True,dict(state(2,1),vars=[1,96,0,0,0,0]))):
        op=trade(f,0,0)
        assert not talk(f,Q,FIRST+1)
        assert not scenes(ack(f,op,e,ok)) and not f.open
        assert f.mirror.active[Q]['vars']==state(2)['vars']
    assert talk(f,Q,FIRST)==[4]
    f.mirror.apply_entry(state(2,2))
    assert not ret(f,Q,4,1).rules
    op=trade(f,0,2)
    assert not scenes(ack(f,op,state(2,2)))
    assert not scenes(ack(f,op,state(2,3))) and f.mirror.active[Q]['uniformMask']==2
    for wrong in (entry(2,Q),dict(state(2),vars=[0,16,0,0,0,0]),state(2,255)):
        f.mirror.apply_entry(wrong)
        assert not talk(f,Q,FIRST)


def deliveries():
    prototype=make(2)
    count=0
    for mask in range(255):
        f=ev.EventFlow(prototype.table,prototype.plans,ev.QuestMirror(),scene_docs=prototype.scene_docs)
        for i in range(8):
            f.mirror.apply_entry(state(2,mask))
            if mask & (1<<i):
                assert not talk(f,Q,FIRST+i)
                continue
            op=trade(f,i,mask)
            new=mask|(1<<i)
            e=state(3) if new==255 else state(2,new)
            assert scenes(ack(f,op,e))==[5+3*i]
            assert f.mirror.active[Q]['vars']==e['vars'] and f.mirror.active[Q]['seq']==e['seq']
            assert not ret(f,Q,5+3*i).rules and not f.open
            assert not talk(f,Q,FIRST+i)
            count+=1
    assert count==1024


def route():
    assert not talk(make(done=[]),Q,GIVER) and not talk(make(level=49),Q,GIVER)
    accept(make(),Q,GIVER,state(1))
    visit(1,4725669,2,2)
    invalid()
    deliveries()
    visit(3,4853161,29,255)
    for choice in range(4):
        f=make(255)
        assert talk(f,Q,REPORT)==[40] and not ret(f,Q,40,1,4).rules
        assert talk(f,Q,REPORT)==[40]
        op,=ret(f,Q,40,1,choice).rules
        assert (op['op'],op['instance'],op['scene'],op['choice'],op['result'])==('complete',REPORT,40,choice,1)
        ack(f,op)
        assert Q in f.mirror.completed


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        for key in (*SW,'OF_QUEST_VARS_SEED','OF_QUEST_VARS_COMPLETE'):
            with patch.dict(os.environ,{key:{'OF_QUEST_VARS_SEED':'off','OF_QUEST_VARS_COMPLETE':'first'}.get(key,'0')}):
                assert not make().plans.get(Q),key
        assert make().plans.get(Q)
        route()
        print('PASS 66996: 255 masks, 1024 distinct handovers, cancel, refusal, stale receipt, four choices')
