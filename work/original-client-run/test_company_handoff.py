"""Offline event replay from the three company oaths through the Hawthorne arrival."""
import os
from unittest.mock import patch

from test_companies import ROUTES, SW, ret, talk
from test_sastasha_quest import entry, flow, scenes


def transact(f,q,site,head,op,seq,after):
    assert talk(f,q,site)==[head],(q,site)
    if op=='accept':
        assert not ret(f,q,head,0).rules
        assert talk(f,q,site)==[head]
    msg,=ret(f,q,head,1).rules
    assert (msg['questId'],msg['op'])==(q,op)
    result=dict(entry=entry(seq,q)) if seq else dict(cleared=True,completeFlag=True)
    step=f.on_rules(dict(type='quest-result',ctx=msg['ctx'],questId=q,op=op,accepted=True,**result))
    assert scenes(step)==after,(q,step.notes)
    if after:
        assert not ret(f,q,after[0]).rules
    if not seq:
        assert q in f.mirror.completed


def test():
    for branch,route in ROUTES.items():
        _,city,office,*_=route
        oath=branch+3
        done=[66047,branch]
        assert not talk(flow(212,0,done,20,66049),66049,4170057)
        transact(flow(city,0,done,20,oath),oath,office,0,'accept',255,[1])
        transact(flow(212,255,done,20,oath),oath,4147225,3,'complete',0,[4])
        done.append(oath)
        transact(flow(212,0,done,20,66049),66049,4170057,0,'accept',255,[1])
        desk=flow(132,255,done,20,66049)
        assert not talk(desk,69392,1141151)
        transact(desk,66049,1141151,2,'complete',0,[])
        transact(desk,69392,1141151,0,'accept',1,[1])
        done.append(66049)
        assert not talk(flow(152,1,done,20,69392),69392,4249560)
        transact(flow(133,1,done,20,69392),69392,1141277,2,'talk',255,[])
        transact(flow(152,255,done,20,69392),69392,4249560,3,'complete',0,[])
        print('PASS company handoff',oath,'66049 69392')


def greetings():
    from itertools import permutations
    q=66245
    for order in permutations([(2339560,2,0,1),(1146491,3,1,16),(1146486,4,1,1)]):
        f=flow(152,0,[69392],20,q)
        transact(f,q,2339530,0,'accept',1,[1])
        flags=[0]*6
        for i,(site,head,byte,bit) in enumerate(order):
            assert talk(f,q,site)==[head]
            msg,=ret(f,q,head).rules
            assert msg['op']=='talk'
            flags[byte]|=bit
            credit=entry(255 if i==2 else 1,q)
            credit['vars']=flags.copy()
            step=f.on_rules(dict(type='quest-result',ctx=msg['ctx'],questId=q,op='talk',accepted=True,entry=credit))
            assert not scenes(step)
            f=flow(152,0,[69392],20,q)
            f.mirror.apply_entry(credit)
            if i<2:
                assert not talk(f,q,2339530)
                repeat=talk(f,q,site)
                if repeat:
                    assert not ret(f,q,head).rules
        transact(f,q,2339530,5,'complete',0,[])
        print('PASS greetings', [x[1] for x in order])


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        test()
        greetings()
