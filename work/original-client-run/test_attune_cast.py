"""Offline T13. No client, socket, wall-clock sleep, or save data."""
import os
import struct
from unittest.mock import patch

import event_packets as ep
import intro_tour
from test_sastasha_quest import flow,scenes

ORIGIN=(10.,20.,30.)
START=100.
ROUTES=('normal','intro','fallback')


def begin(route,q=65644,known=False):
    row=intro_tour.table()[q]
    a=row['aetheryte']
    aid=a['aetheryteId']
    handler=q if route=='intro' else 0x50000|aid
    f=flow(a['territoryId'],int(route!='normal'),(),1,q)
    if known:
        f.mirror.attuned.add(aid)
    f.attune_position=ORIGIN
    with patch('time.monotonic',return_value=START):
        step=f.on_talk((1<<32)|a['instanceId'],handler)
    return f,aid,handler,step


def codes(step):
    return [op for _,op,_ in step.packets]


def empty(step):
    assert not step.rules and not step.packets and not step.finished,step.notes


def reply(f,op,ok=True,new=True):
    return f.on_rules(dict(type='aetheryte-result',ctx=op['ctx'],accepted=ok,newlyAttuned=new,id=op['id']))


def credit(f,route,q,step,aid):
    if route=='normal':
        assert scenes(step)==[0] and not step.rules
        end=f.on_scene_return(0x50000|aid,0,0,[0,0])
        assert end.finished==[0x50000|aid] and not f.open
        return
    if route=='intro':
        for n in intro_tour.table()[q]['scenes']['aetheryte']:
            assert scenes(step)==[n] and not step.rules
            step=f.on_scene_return(q,n,0,[0,0])
    op,=step.rules
    assert (op['op'],op['questId'],op['kind'],op['aetheryte'])==('intro-todo',q,'aetheryte',aid)


def cast(route,mode,q):
    f,aid,h,step=begin(route,q)
    assert codes(step)==[721,{'ac':921,'acs':522}[mode]] and not step.rules and not f.mirror.attuned
    assert struct.unpack_from('<HHII',step.packets[1][2])==(3,0,1,19)
    empty(f.attune_tick(START+4.999,(10.999,20.,30.)))
    end=f.attune_tick(START+5.,ORIGIN)
    assert not end.packets and not f.mirror.attuned
    op,=end.rules
    assert (op['type'],op['op'],op['id'])==('aetheryte-op','attune',aid)
    empty(f.attune_tick(START+6.,ORIGIN))
    step=reply(f,op)
    assert codes(step)[:2]==[522,484] and codes(step).count(484)==1 and f.mirror.attuned=={aid}
    assert struct.unpack_from('<HHII',step.packets[0][2])==(509,0,aid,1)
    assert step.packets[1][2]==struct.pack('<IBBxxI',0x50000|aid,0,1,1)
    credit(f,route,q,step,aid)
    empty(f.attune_tick(START+7.,ORIGIN))


def cancel(route):
    f,aid,h,step=begin(route)
    assert not step.rules
    empty(f.attune_tick(START+1.,(10.5,20.,30.)))
    out=f.attune_tick(START+2.,(11.,20.,30.))
    assert codes(out)==[921,177] and not out.rules and out.finished==[h]
    assert struct.unpack_from('<HHIIII',out.packets[0][2])==(15,0,0x219,4,19,0)
    assert out.packets[1][1:]==ep.event_finish(h,result=0)
    assert not f.open and not f.mirror.attuned
    empty(f.attune_tick(START+10.,ORIGIN))


def no_notice(route):
    f,aid,h,step=begin(route,known=True)
    assert codes(step)==([721,502] if route=='normal' else [721])
    if route!='normal':
        op,=step.rules
        assert op['op']=='attune'
        step=reply(f,op,new=False)
        assert 484 not in codes(step) and 522 not in codes(step)
    credit(f,route,65644,step,aid)
    for ok,new in ((False,False),(True,False)):
        f,aid,h,step=begin(route)
        op,=f.attune_tick(START+5.,ORIGIN).rules
        out=reply(f,op,ok,new)
        assert 484 not in codes(out) and 522 not in codes(out)
        assert (aid in f.mirror.attuned)==ok


def baseline(route):
    f,aid,h,start=begin(route)
    assert codes(start)==[721]
    op,=start.rules
    assert op['op']=='attune'
    result=reply(f,op)
    assert codes(result)==([522] if route=='fallback' else [522,502])
    return start.packets,start.rules,result.packets,result.rules


def subsequent():
    f, aid, h, step = begin('normal')
    f.mirror.attuned.add(9)
    op, = f.attune_tick(START+5, ORIGIN).rules
    notice, = [p for _, code, p in reply(f, op).packets if code == 484]
    assert struct.unpack_from('<I', notice, 8)[0] == 0
    from types import SimpleNamespace
    import event_flow as ef
    shard = ef.Step()
    f.attune_notice(SimpleNamespace(ctx={'attune_cast_id':33}), shard, 33)
    assert not shard.packets


def correlated(route):
    from unittest.mock import Mock
    from bridge_front import BridgeConn
    f,aid,h,start=begin(route)
    op,=start.rules
    b=object.__new__(BridgeConn)
    b.in_world,b.zoning,b.evflow=True,False,f
    b.c,b.link,b.L=Mock(),Mock(),Mock()
    for wrong in (dict(id=aid+1),dict(id=None),dict(ctx=True),dict(ctx=None),dict(accepted=None)):
        msg=dict(type='aetheryte-result',ctx=op['ctx'],id=aid,accepted=True,newlyAttuned=True)
        msg.update(wrong)
        out=f.on_rules(msg)
        assert not out.packets and not out.rules and not f.mirror.attuned,(route,wrong,out.notes)
        assert f.open[h].pending_ctx==op['ctx']
    result=reply(f,op)
    assert f.mirror.attuned=={aid}
    with patch('threading.Timer'):
        b._events_apply(result)
    before=b.c.ipc.call_count
    b.r_travel_state(dict(attuned=[aid]))
    assert b.c.ipc.call_count==before,route
    b.r_travel_state(dict(attuned=[aid,125]))
    assert b.c.ipc.call_count==before+1
    assert struct.unpack_from('<HxxII',b.c.ipc.call_args.args[1])==(509,125,1)
    assert not reply(f,op).packets


def zone_rebuild():
    import event_flow as ef
    from types import SimpleNamespace
    from bridge_front import BridgeConn, Link
    b=object.__new__(BridgeConn)
    a=intro_tour.table()[65644]['aetheryte']
    aid=a['aetheryteId']
    b.a,b.L=SimpleNamespace(territory=a['territoryId']),lambda _:None
    b.evmirror=ef.QuestMirror()
    b.link=Link(0,log=b.L)
    b.link.conn=b
    def request():
        b.evflow=b._events_build()
        op,=b.evflow.on_talk((1<<32)|a['instanceId'],0x50000|aid).rules
        return op
    old=request()
    b._events_reset()
    active=request()
    assert active['ctx']!=old['ctx']
    empty(reply(b.evflow,old))
    assert not b.evmirror.attuned
    previous=b
    b=object.__new__(BridgeConn)
    b.a,b.L,b.evmirror,b.link=previous.a,previous.L,ef.QuestMirror(),previous.link
    b.link.conn=b
    reconnect=request()
    assert reconnect['ctx'] not in (old['ctx'],active['ctx'])
    empty(reply(b.evflow,active))
    assert not b.evmirror.attuned
    assert 522 in codes(reply(b.evflow,reconnect)) and b.evmirror.attuned=={aid}


def timer():
    from unittest.mock import Mock
    from threading import RLock
    from bridge_front import BridgeConn
    f, aid, h, start = begin('normal')
    conn = object.__new__(BridgeConn)
    conn.lock = RLock()
    conn.evflow, conn.pos, conn.in_world, conn.zoning = f, ORIGIN, True, False
    conn.c, conn.link, conn.L = Mock(), Mock(), Mock()
    with patch('threading.Timer') as alarm, patch('time.monotonic',return_value=START):
        conn._events_apply(start)
        assert alarm.call_count == 1
        delay, callback, args = alarm.call_args.args
        assert 5 <= delay < 5.1
        assert not conn.link.send.called
    with patch('threading.Timer'), patch('time.monotonic',return_value=START+5.1):
        conn.evflow = None
        callback(*args)
        assert not conn.link.send.called
        conn.evflow = f
        callback(*args)
        callback(*args)
        assert conn.link.send.call_count == 1 and conn.link.send.call_args.kwargs['id'] == aid


if __name__=='__main__':
    with patch.dict(os.environ,dict(OF_QUEST_INTRO='1',OF_SCENES_NEW='1'),clear=True):
        zone_rebuild()
        for route in ROUTES:
            with patch.dict(os.environ,OF_LOGIN_ATTUNE='acs'):
                correlated(route)
            expected=baseline(route)
            with patch.dict(os.environ,OF_ATTUNE_CAST='0'):
                assert baseline(route)==expected
            for mode in ('ac','acs'):
                with patch.dict(os.environ,OF_ATTUNE_CAST=mode):
                    for q in (65644,65621,66104):
                        cast(route,mode,q)
                    cancel(route)
                    no_notice(route)
        with patch.dict(os.environ, OF_ATTUNE_CAST='ac'):
            subsequent()
            timer()
        print('PASS attune cast: three cities, regular, intro and menu fallback, 5s, 1m cancel, new-only notice, disabled parity')
