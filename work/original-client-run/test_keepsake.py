"""69396 two separate payments and receipt recovery, isolated mirrors only."""
import os
from unittest.mock import patch

from test_sastasha_quest import flow,entry,scenes
from test_companies import talk,ret

Q=69396
BAR,FARM,EGG,ROUTE,HILL,END=1146551,4069594,2073887,4489524,4147201,4250526
SW=dict.fromkeys(('OF_KEEPSAKE','OF_QUEST_VARS','OF_SCENES_NEW','OF_QUEST_REPORT_TRADE','OF_QUEST_ALLOW_HANDOVER'),'1')


def state(seq,paid=False):
    e=entry(seq,Q)
    e['vars'][1]=0 if paid else {1:1,2:17}.get(seq,16)
    e['reportTradeConfirmed']=1006193 if paid else 0
    return e


def make(seq=0,paid=False,zone=None):
    f=flow(zone or {0:153,4:138,255:139}.get(seq,129),0,[69395],23,Q)
    if seq:
        f.mirror.apply_entry(state(seq,paid))
    return f


def ack(f,op,seq,paid=False,ok=True):
    return f.on_rules(dict(type='quest-result',questId=Q,ctx=op['ctx'],op=op['op'],accepted=ok,
                           **(dict(entry=state(seq,paid)) if seq else dict(cleared=True,completeFlag=True))))


def run():
    f=make()
    f.mirror.apply_entry(entry(1,66269))
    assert not talk(f,Q,BAR)
    f=make()
    assert talk(f,Q,BAR)==[0] and not ret(f,Q,0,0).rules
    assert talk(f,Q,BAR)==[0]
    step=ret(f,Q,0,1)
    op,=step.rules
    assert (op['op'],op['scene'],op['instance'])==('accept',0,BAR)
    assert scenes(step)+scenes(ack(f,op,1))==[1]
    assert not ret(f,Q,1).rules and not f.open
    for seq,site,scene in ((1,FARM,2),(3,ROUTE,5),(4,HILL,6)):
        f=make(seq)
        assert talk(f,Q,site)==[scene]
        op,=ret(f,Q,scene).rules
        assert (op['op'],op['seq'],op['instance'],op['scene'])==('talk',seq,site,scene)
        ack(f,op,seq+1 if seq<4 else 255)
        assert not f.open
    f=make(4,zone=129)
    assert talk(f,Q,ROUTE)==[7] and not ret(f,Q,7).rules and not f.open
    for seq,site,head,item,new in ((2,EGG,3,2003007,3),(255,END,8,2003008,255)):
        f=make(seq)
        for args in ((),(0,),(1,0)):
            assert talk(f,Q,site)==[head]
            assert not ret(f,Q,head,*args).rules and not f.open
        assert talk(f,Q,site)==[head]
        assert not scenes(ack(f,ret(f,Q,head,1).rules[0],seq,ok=False)) and not f.open
        assert talk(f,Q,site)==[head]
        r=ret(f,Q,head,1)
        assert not scenes(r)
        op,=r.rules
        assert (op['op'],op['scene'],op['instance'],op['eventItem'],op['result'])==('hand-over',head,site,item,1)
        assert op['items']==[dict(eventItemId=item,count=1)] and op['raw']==[1]
        assert not ret(f,Q,head,1).rules
        assert scenes(ack(f,op,new,seq==255))==[head+1]
        assert not ret(f,Q,head+1,0).rules and not f.open
    f=make(255)
    assert talk(f,Q,END)==[8] and not scenes(ack(f,ret(f,Q,8,1).rules[0],255))
    for choice in range(4):
        f=make(255,True)
        for args in ((1,),(1,4),(0,1),(1,0,0)):
            assert talk(f,Q,END)==[9] and not ret(f,Q,9,*args).rules and not f.open
        assert talk(f,Q,END)==[9]
        op,=ret(f,Q,9,1,choice).rules
        assert (op['op'],op['scene'],op['choice'])==('complete',9,choice)
        ack(f,op,0)
        assert Q in f.mirror.completed and not talk(f,Q,END)
    for seq,site in ((2,EGG),(255,END)):
        f=make(seq)
        f.mirror.apply_entry(entry(seq,Q))
        assert not talk(f,Q,site)
    for key in [*SW,'OF_QUEST_VARS_SEED']:
        if key!='OF_KEEPSAKE':
            with patch.dict(os.environ,{key:'off'}):
                assert not talk(make(),Q,BAR)
    print('PASS 69396 split trades, receipts, reminder, reload and four choices')


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        run()
