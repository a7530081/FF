"""E27 wire-mounts-minions: check of the bridge_front hook (HOOKS.md) once it is registered. ENGINEERING CHECK ONLY: no socket, no client.
Fails if the required bridge hook is absent. Builds a BridgeConn the same way test_travel_front.py does, feeds travel-result messages
(the shapes E27MountsMinionsHost produces) and compares the packets sent with the switch off and on.
Run: venv python -I -B -X utf8 work/original-client-run/e27_mounts_minions_hook_test.py"""
import argparse
import os
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bridge_front as bf  # noqa: E402
import e27_mounts_minions_front as mm  # noqa: E402
import inventory_flow as flow  # noqa: E402
import travel_packets as tp  # noqa: E402

res = []


def check(n, c):
    res.append((n, bool(c)))
    print(('PASS ' if c else 'FAIL ') + n)


class Conn:
    def __init__(self):
        self.sent = []

    def ipc(self, name, payload, opcode=None, src=None):
        self.sent.append((name, opcode, src, payload))


class Link:
    def __init__(self):
        self.msgs = []

    def send(self, **m):
        self.msgs.append(m)


def bridge():
    b = object.__new__(bf.BridgeConn)
    b.c = Conn(); b.lock = threading.RLock(); b.logs = []; b.L = b.logs.append
    b.link = Link(); b.a = argparse.Namespace(char_class=7, territory=140)
    b.inv_pending = {}; b.inv_alloc = flow.CtxAllocator(); b.evflow = None
    b.in_world = True; b.zoning = False; b.party_ids = ['ally-a', 'ally-b']; b.player = 0x10000005
    b.actors = {'ally-a': {'id': 0x40000101}, 'ally-b': {'id': 0x40000102}}
    return b


def main():
    if getattr(bf, 'e27mm', None) is None:
        print('FAIL bridge_front missing e27mm hook')
        return 1
    water = {'type': 'travel-result', 'ctx': 99, 'op': 'water', 'accepted': True, 'reason': None, 'code': 0, 'mounted': 0, 'passengers': {},
             'companionMounts': {}, 'released': ['ally-a', 'ally-b'], 'releasedCompanionMounts': ['ally-b'], 'e27': mm.TAG}
    saved = {k: os.environ.get(k) for k in (mm.SWITCH, 'OF_PILLION')}
    try:
        os.environ.pop('OF_PILLION', None)
        os.environ.pop(mm.SWITCH, None)
        b = bridge(); b.r_travel_result(dict(water))
        check('off: water result sends nothing (unchanged)', b.c.sent == [])
        check('off: no seat state created', 'pillion_seats' not in b.__dict__)
        for value in ('0', 'true', ' 1'):
            os.environ[mm.SWITCH] = value
            b = bridge()
            b.pillion_seats = {'ally-a': 1}
            b.r_travel_result(dict(water))
            check('invalid switch %r: seats unchanged' % value,
                  b.pillion_seats == {'ally-a': 1} and not b.c.sent)
        os.environ[mm.SWITCH] = '1'
        b = bridge(); b.r_travel_result(dict(water))
        check('on: water release -> AC 930 from ally-a and ally-b', [(n, o, s) for n, o, s, _ in b.c.sent] ==
              [('ActorControl', tp.S_ACTOR_CONTROL, 0x40000101), ('ActorControl', tp.S_ACTOR_CONTROL, 0x40000102)])
        check('on: payload is the AC 930 builder', all(p == tp.ac_dismount_anim() for _, _, _, p in b.c.sent))
        check('on: log line names the E27 source', any('E27 mounts-minions water' in str(x) for x in b.logs))
        b = bridge(); b.r_travel_result(dict(water, released=[]))
        check('on: empty release sends nothing', b.c.sent == [])
        b = bridge(); b.r_travel_result({'type': 'travel-result', 'ctx': 5, 'op': 'dismount', 'accepted': True, 'released': ['ally-a', 'ally-b']})
        check('on: dismount still goes through result_steps (rider 930 + 915 + two 930)', [n for n, _, _, _ in b.c.sent] ==
              ['ActorControl', 'ActorControlSelf', 'ActorControl', 'ActorControl'])
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    ok = all(c for _, c in res)
    print('E27-MM-HOOK %d/%d' % (sum(c for _, c in res), len(res)))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
