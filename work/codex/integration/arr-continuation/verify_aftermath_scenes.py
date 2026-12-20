"""Offline post-Titan front interaction regression. Synthetic server replies only."""
import argparse
import os
from pathlib import Path
import struct
import sys
import threading
import types
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "original-client-run"))
import bridge_front as bf
import event_flow as evf
import event_packets as ep
import qb_prompt as qbp

# Adapted from test_qb_prompt.py. Its top level runs unrelated tests on import.
class FakeConn:
    actor = 0x10000005

    def __init__(self):
        self.sent = []
        self.zs = types.SimpleNamespace(chara={})

    def ipc(self, name, payload, opcode=None, src=None):
        self.sent.append((name, opcode, bytes(payload), src))


class FakeLink:
    def __init__(self):
        self.msgs = []
        self.conn = None

    def send(self, **m):
        self.msgs.append(m)


def bridge(territory, active=(), completed=(), level=10, keep_entry=False):
    b = object.__new__(bf.BridgeConn)
    b.c = FakeConn(); b.lock = threading.Lock(); b.logs = []; b.L = b.logs.append   # a plain Lock as in BridgeConn: a hook that takes it twice deadlocks here too
    b.link = FakeLink(); b.a = argparse.Namespace(territory=territory, e3_load=set(), e3_move=False)
    b.free = list(range(1, 200)); b.next_id = 0x40000001; b.pos = (0.0, 0.0, 0.0); b.rot = 0.5
    b.in_world = True; b.zoning = False; b.evflow = None; b.evmirror = None; b.player = 0x10000005
    b.actors = {}; b.models = {}
    b.send = lambda name, payload, src=None: b.c.sent.append((name, None, bytes(payload), src))
    b.r_quest_state(dict(type='quest-state', active=[entry(q, s, slot=i) for i, (q, s) in enumerate(active)], completed=list(completed), attuned=[],
                         level=level, jobId=3))
    b.build_logs = list(b.logs)
    if keep_entry:
        return b
    b.c.sent.clear(); b.link.msgs.clear(); b.logs.clear()
    return b


def entry(quest, seq, slot=0, counters=None):
    return dict(slot=slot, quest=quest, seq=seq, flags=0, acceptJob=3, vars=list(evf.quest_vars(counters)) if counters else [0] * 6, counters=counters or {})


def talk(b, target, handler):
    b._events_client(766, struct.pack('<QII', target, handler, 0))


def ret(b, handler, scene, params, status=0):
    op = next(code for capacity,code,_ in ep.EVENT_RETURN if len(params) <= capacity)
    b._events_client(op, ep.encode_client(op, (handler, scene, status, params)))


def answer(b, **kw):
    """The rules answer to the last quest-op the front sent (echoes its ctx)."""
    q = [m for m in b.link.msgs if m.get('type') == 'quest-op'][-1]
    m = dict(type='quest-result', ctx=q['ctx'], op=q['op'], questId=q['questId'], accepted=True, reason=None, slot=0, entry=None, cleared=False,
             completeFlag=False, reward=None, updated=[])
    m.update(kw)
    b.r_quest_result(m)
    return q


def plays(b):
    return [struct.unpack_from('<H', p, 0xc)[0] for n, _, p, _ in b.c.sent if n == 'EventPlay']


def ops(b):
    return [m for m in b.link.msgs if m.get('type') == 'quest-op']


def obj(instance, typ=1):
    return (typ << 32) | instance



def require(b, scenes, actions, closed=False):
    actual = (plays(b), [m['op'] for m in ops(b)])
    if actual != (scenes, actions) or (closed and b.evflow.open):
        raise AssertionError((actual, scenes, actions, b.logs[-4:]))


def run():
    for zone, seq in ((128, 2), (212, 1), (212, 3)):
        b = bridge(zone, active=[(66053, seq)], level=34, keep_entry=True)
        require(b, [], [], True)
    for status in (0x32, 0):
        b = bridge(212, active=[(66053, 2)], level=34, keep_entry=True)
        require(b, [3], [])
        if b.evflow.sands_arrival() is not None:
            raise AssertionError("duplicate arrival")
        ret(b, 66053, 3, [0, 0], status=status)
        require(b, [3], [] if status else ['room-arrival'])
        if not status:
            answer(b, entry=entry(66053, 3))
        if b.evflow.open or b.evmirror.active[66053]['seq'] != (2 if status else 3):
            raise AssertionError("room state")
    print("PASS 66053 room guards, cancellation and arrival")
    for zone, seq, site, scene in ((128, 1, 4101423, 2), (212, 3, 4309225, 8)):
        b = bridge(zone, active=[(66053, seq)], level=34)
        talk(b, obj(site), 66053)
        ret(b, 66053, scene, [0, 0], status=0x32)
        require(b, [scene], [], True)
        talk(b, obj(site), 66053)
        ret(b, 66053, scene, [0, 0])
        require(b, [scene, scene], ['talk'])
    print("PASS 66053 talk cancellation and retry")
    for quest, zone, seq, site, head, after in (
            (69403, 145, 1, 8371789, 2, 2),
            (69403, 145, 2, 4248257, 4, 255),
            (69403, 145, 255, 4100772, 7, 255),
            (66414, 152, 1, 1146516, 2, 255)):
        denied = bridge(zone, active=[(quest, seq)], level=35)
        talk(denied, obj(site), quest)
        ret(denied, quest, head, [1, 0, 0])
        answer(denied, accepted=False, reason="item-missing")
        require(denied, [head], ['hand-over'], True)
        if denied.evmirror.active[quest]['seq'] != seq:
            raise AssertionError((quest, seq, "refusal changed progress"))
        b = bridge(zone, active=[(quest, seq)], level=35)
        talk(b, obj(site), quest)
        ret(b, quest, head, [0, 0, 0])
        require(b, [head], [], True)
        talk(b, obj(site), quest)
        ret(b, quest, head, [1, 0, 0])
        require(b, [head, head], ['hand-over'])
        answer(b, entry=entry(quest, after))
        scenes = [head, head, head + 1]
        require(b, scenes, ['hand-over'])
        if seq == 255:
            ret(b, quest, head + 1, [1, 0, 0])
            require(b, scenes, ['hand-over', 'complete'])
            answer(b, cleared=True, completeFlag=True)
        else:
            ret(b, quest, head + 1, [0, 0])
        if b.evflow.open:
            raise AssertionError((quest, seq, "trade still open"))
        print("PASS trade denial, decline, retry and follow-up", quest, seq)
    for quest, site, scene in ((66053, 4260832, 9), (66414, 4100772, 5)):
        b = bridge(145, active=[(quest, 255)], level=35)
        talk(b, obj(site), quest)
        ret(b, quest, scene, [0, 0, 0])
        require(b, [scene], [], True)
        talk(b, obj(site), quest)
        ret(b, quest, scene, [1, 0, 0, 0])
        require(b, [scene, scene], ['complete'])
        answer(b, cleared=True, completeFlag=True)
        if quest == 66053:
            require(b, [9, 9, 10], ['complete'])
            ret(b, quest, 10, [0, 0])
        if b.evflow.open or quest not in b.evmirror.completed:
            raise AssertionError((quest, "reward state"))
        print("PASS reward decline, retry and completion", quest)


if __name__ == '__main__':
    with patch.dict(os.environ, dict(OF_OPENING='1', OF_SCENES_NEW='1', OF_QUEST_CUTSCENE_FLAGS='0',
            OF_QUEST_INTRO='1', OF_QUEST_SCENE_FLAGS='1', OF_QUEST_VARS='1', OF_QUEST_ALLOW_HANDOVER='1',
            OF_QB_PROMPT='1', OF_QUEST_BATTLE='instance', OF_DUTY='1', OF_DUTY_WIRE='spawnid,acs-late',
            OF_QUEST_REPORT_TRADE='1', OF_QUEST_TRIAL='66053'), clear=True), patch.object(qbp, 'TIMERS', False):
        run()
