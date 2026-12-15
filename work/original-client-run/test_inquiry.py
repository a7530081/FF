"""66883 offline. Scene 4 remains isolated until a fade recovery is proven."""
import os
from types import SimpleNamespace
from threading import RLock
from unittest.mock import patch
import range_flow as rg
from test_sastasha_quest import flow,entry,scenes
from test_beacon import accept,ack
from test_companies import talk,ret

Q=66883
SW=dict.fromkeys(('OF_INQUIRY','OF_SCENES_NEW','OF_QUEST_VARS','OF_QUEST_RANGE',
                  'OF_QUEST_RANGE_FALLBACK','OF_QUEST_ALLOW_HANDOVER'),'1')
SW['OF_QUEST_TRIAL']=str(Q)
SITES=(3642870,3642872)
INVENTORY=((0,1,16),(0,16,16),(1,1,0))


def state(seq,mask=0):
    e=entry(seq,Q)
    if seq==6:
        e['vars'][:3]=INVENTORY[mask]
    return e


def make(seq=0,mask=0,done=(66882,),level=50):
    zone=140 if seq<2 else 131 if seq in (2,6,255) else 130
    f=flow(zone,0,done,level,Q)
    if seq:
        f.mirror.apply_entry(state(seq,mask))
    return f


def visit(seq,site,head,nxt):
    f=make(seq)
    assert talk(f,Q,site)==[head] and not f.on_scene_return(Q,head,53,[0,0]).rules
    assert talk(f,Q,site)==[head] and not ret(f,Q,head,1).rules
    assert talk(f,Q,site)==[head]
    op,=ret(f,Q,head).rules
    assert (op['op'],op['seq'],op['instance'],op['scene'],op['result'])==('talk',seq,site,head,1)
    assert not ret(f,Q,head).rules
    assert not scenes(ack(f,op,state(nxt))) and not f.open


def arrival():
    f=make(2)
    sent,notes=[],[]
    b=SimpleNamespace(evflow=f,lock=RLock(),in_world=True,zoning=False,a=SimpleNamespace(territory=131),
                      link=SimpleNamespace(send=lambda **kw:sent.append(kw)),L=notes.append)
    rows=rg.armed(rg.RangeTable.load(),f.mirror,131)
    point,=[r for r in rows if rg.key_of(r)==(Q,2,4663959)]
    pos=point['centre']
    assert not talk(f,Q,4620630)
    rg.on_pos(b,pos,0)
    rg.on_pos(b,pos,100)
    assert not sent and not f.open and any('FadeOut' in n for n in notes)
    m=point['matrix']
    def box(x,y,z):
        return tuple(m[12+i]+x*m[i]+y*m[4+i]+z*m[8+i] for i in range(3))
    for point in (box(1.02,0,0),box(0,1.02,0),box(0,0,-1.02)):
        assert not rg._inquiry(b,rows,point,offline=True)
    assert scenes(rg._inquiry(b,rows,box(.96,0,.96),offline=True))==[4]
    assert not f.on_scene_return(Q,4,53,[0,0]).rules
    assert scenes(rg._inquiry(b,rows,pos,offline=True))==[4]
    assert not ret(f,Q,4,1).rules
    assert scenes(rg._inquiry(b,rows,pos,offline=True))==[4]
    op,=ret(f,Q,4).rules
    assert (op['op'],op['seq'],op['scene'],op['levelRow'],op['instance'],op['listener'],op['result'])==(
        'range',2,4,4663959,4663959,5000000,1)
    assert not ret(f,Q,4).rules and not scenes(ack(f,op,state(3)))


def delivery():
    for first in (0,1):
        mask=0
        for i in (first,1-first):
            f=make(6,mask)
            site,head=SITES[i],20+2*i
            if mask:
                assert not talk(f,Q,SITES[first])
            for args in ((),(0,),(1,0)):
                assert talk(f,Q,site)==[head] and not ret(f,Q,head,*args).rules
            for ok in (False,True):
                assert talk(f,Q,site)==[head]
                op,=ret(f,Q,head,1).rules
                assert (op['op'],op['seq'],op['scene'],op['instance'],op['npc'],op['result'],op['eventItem'])==(
                    'hand-over',6,head,site,1001966+2*i,1,2001202+i)
                assert op['raw']==[1] and op['items']==[dict(eventItemId=2001202+i,count=1)]
                assert not ret(f,Q,head,1).rules
                nxt=state(7) if mask else state(6,1<<i)
                assert scenes(ack(f,op,nxt if ok else state(6,mask),ok))==([head+1] if ok else [])
            assert not ret(f,Q,head+1).rules and not f.open
            mask|=1<<i
    f=make(6)
    assert talk(f,Q,SITES[0])==[20]
    f.mirror.apply_entry(state(6,2))
    assert not ret(f,Q,20,1).rules
    assert talk(f,Q,SITES[0])==[20]
    op,=ret(f,Q,20,1).rules
    assert not scenes(ack(f,op,state(6,2)))


def report():
    for choice in range(4):
        f=make(255)
        for args in ((),(0,),(1,),(1,4),(1,0xffffffff)):
            assert talk(f,Q,4620632)==[37] and not ret(f,Q,37,*args).rules
        assert talk(f,Q,4620632)==[37]
        op,=ret(f,Q,37,1,choice).rules
        assert (op['op'],op['scene'],op['instance'],op['choice'])==('complete',37,4620632,choice)
        assert not ret(f,Q,37,1,choice).rules
        ack(f,op)
        assert Q in f.mirror.completed


if __name__=='__main__':
    with patch.dict(os.environ,SW,clear=True):
        for key in (*SW,'OF_QUEST_VARS_SEED','OF_QUEST_VARS_COMPLETE'):
            with patch.dict(os.environ,{key:{'OF_QUEST_VARS_SEED':'off','OF_QUEST_VARS_COMPLETE':'first'}.get(key,'0')}):
                assert not make().plans.get(Q),key
        assert not talk(make(done=[]),Q,4620221) and not talk(make(level=49),Q,4620221)
        accept(make(),Q,4620221,state(1))
        visit(1,4620866,2,2)
        arrival()
        visit(3,4620867,9,4)
        visit(4,4620898,13,5)
        visit(5,3146810,16,6)
        delivery()
        visit(7,3146810,27,8)
        visit(8,4620898,31,255)
        assert not talk(make(8),Q,4620899) and not talk(make(8),Q,4620900)
        report()
        print('PASS 66883 rotated box, two trade orders, re-login, stale reply, four choices. Scene 4 offline only, 32/35/36 OPEN.')
