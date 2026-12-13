"""E27 wire-housing offline replay check (front side). No sockets, no client, no rules host, no files written (unless --write).
Run: python -I -B -X utf8 e27_housing_replay_check.py [--write LINES.jsonl]
Named outside test_*.py on purpose: the suite runner does not pick it up until the integrator registers it (HOOKS.md).

Drives e27_housing_front with C2S Talk 766 payloads built to the documented layout (docs/original-client-event-packets.md section 3:
u64 target, u32 handler, u32 0; decoded with event_packets.decode_client as the bridge does). Checks: switch parsing; off sends nothing;
on sends exactly one housing-warp message for each applicable click and nothing for the rest; zoning and no-link send nothing; a broken
payload never raises; the produced message lines are byte-identical (as JSON) to the lines HousingHost.cs's self check feeds the host
(src/Reimagined.OriginalFront/E27/HousingHost.cs, HousingChecks.Cases), so both sides replay the same messages.
When bridge_front has the HOOKS.md lines applied (attribute ehs), the full bridge path is driven too: the client packets of the click
are identical with the switch off and on. Nothing here proves client behaviour.
"""
import argparse
import json
import os
import re
import struct
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
os.environ.pop('OF_HOUSING', None)

import e27_housing_front as ehf     # noqa: E402
import event_packets as ep          # noqa: E402

R = []


def check(name, ok, info=''):
    R.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ') + name + ((' :: ' + str(info)) if info and not ok else ''))


class Link:
    def __init__(self):
        self.msgs = []

    def send(self, **m):
        self.msgs.append(m)


def fake(territory, zoning=False, link=True):
    b = types.SimpleNamespace(in_world=True, zoning=zoning, link=Link() if link else None, a=types.SimpleNamespace(territory=territory), logs=[])
    b.L = b.logs.append
    return b


def T1(instance):
    return (1 << 32) | instance


def talk_payload(target, handler):
    return struct.pack('<QII', target, handler, 0)


CLICKS = [   # (label, territory, target, handler, expect message)
    ('enter-house door in 339', 339, T1(1), 131148, True),
    ('enter-house door outside a housing area (129)', 129, T1(1), 131148, False),
    ('exit-house door in 282', 282, T1(1), 131149, True),
    ('exit-house door in 339 (not an interior)', 339, T1(1), 131149, False),
    ('Mist ferry 雷雷納斯 in 129', 129, T1(2470161), 131160, True),
    ('Mist ferry handler in 128', 128, T1(2470161), 131160, False),
    ('Lavender Beds 船夫 in 148', 148, T1(4506682), 131150, True),
    ('Goblet 艾芙莉・斯帕羅 in 131', 131, T1(4665779), 131162, True),
    ('Empyreum 托梅林 in 418', 418, T1(8141157), 131395, True),
    ('room door Warp 131088 (room_warp owns it)', 140, T1(4148333), 131088, False),
    ('a quest handler', 339, T1(1), 65685, False),
]


def run(territory, target, handler, **kw):
    b = fake(territory, **kw)
    ehf.on_client(b, 766, talk_payload(target, handler))
    return b


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write')
    args = ap.parse_args()

    check('switch: on() is OF_HOUSING == 1, read on every call',
          [ehf.on({}), ehf.on({'OF_HOUSING': '1'}), ehf.on({'OF_HOUSING': '0'}), ehf.on({'OF_HOUSING': 'true'})] == [False, True, False, False])
    d = ep.decode_client(766, talk_payload(T1(2470161), 131160))
    check('packet: the 766 payload built here decodes as the bridge decodes it (Talk, handler, target)',
          d is not None and d['kind'] == 'Talk' and d['handler'] == 131160 and d.get('target') == T1(2470161), d)

    os.environ.pop('OF_HOUSING', None)
    off = [run(t, tg, h) for _, t, tg, h, _ in CLICKS]
    check('off: no message and no log line for any of %d clicks' % len(CLICKS), all(not b.link.msgs and not b.logs for b in off))

    os.environ['OF_HOUSING'] = '1'
    lines = []
    for (label, t, tg, h, want), b in zip(CLICKS, [run(t, tg, h) for _, t, tg, h, _ in CLICKS]):
        if want:
            ok = b.link.msgs == [dict(type='housing-warp', warpRow=h, handler=h, target=tg, targetType=1)] and len(b.logs) == 1
            lines.append(json.dumps(b.link.msgs[0] if b.link.msgs else {}, ensure_ascii=False, separators=(',', ':')))
        else:
            ok = not b.link.msgs and not b.logs
        check('on: %s -> %s' % (label, 'one housing-warp message + one line' if want else 'nothing'), ok, (b.link.msgs, b.logs))
    check('on: nothing while zoning', not run(339, T1(1), 131148, zoning=True).link.msgs)
    check('on: no link (rules host not connected) -> nothing, no error', not run(339, T1(1), 131148, link=False).logs)
    b = fake(339)
    ehf.on_client(b, 766, b'\x01\x02')
    ehf.on_client(b, 710, talk_payload(T1(1), 131148))
    check('on: a short payload and a non-Talk opcode send nothing and never raise', not b.link.msgs and not b.logs)
    b = fake(339)
    b.a = None
    ehf.on_client(b, 766, talk_payload(T1(1), 131148))
    check('on: an internal error is logged once and swallowed', not b.link.msgs and len(b.logs) == 1 and 'hook error' in b.logs[0], b.logs)

    cs = os.path.join(ROOT, 'src', 'Reimagined.OriginalFront', 'E27', 'HousingHost.cs')
    text = open(cs, encoding='utf-8').read()
    consts = {k: json.loads(v.encode().decode('unicode_escape')) for k, v in re.findall(r'const string (\w+) = "(\{(?:[^"\\]|\\.)*)";', text)}
    produced = {(m['warpRow'], m['target']): m for m in map(json.loads, lines)}
    want = {'enter': (131148, T1(1)), 'exit': (131149, T1(1)), 'mist': (131160, T1(2470161)), 'lavender': (131150, T1(4506682)),
            'goblet': (131162, T1(4665779)), 'empyreum': (131395, T1(8141157))}
    check('replay: the %d C# self-check message lines are exactly the %d messages this front produces' % (len(want), len(produced)),
          len(produced) == len(want) and all(k in consts and consts[k] == produced.get(v) for k, v in want.items()), (consts, produced))
    host_rows = {int(x) for x in re.findall(r'new\((\d{6}), \d+, "', text)}
    check('tables: front and host list the same ward warps and housing rows',
          host_rows == set(ehf.WARD_WARPS) and all(('[%d] = "%s"' % (t, n)) in text for t, n in ehf.AREAS.items())
          and all(str(t) in text for t in ehf.INTERIORS), host_rows)

    try:
        import bridge_front as bf
    except Exception as e:      # pragma: no cover
        bf = None
        check('bridge_front import', False, repr(e))
    if bf is not None and getattr(bf, 'ehs', None) is None:
        check('bridge_front missing ehs hook', False)
    elif bf is not None:
        bridge_path(bf)

    if args.write:
        with open(args.write, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines) + '\n')
    print('%d/%d passed' % (sum(R), len(R)))
    return 0 if all(R) else 1


def bridge_path(bf):
    """Only with the HOOKS.md lines applied: the real BridgeConn._events_client on a fake connection (pattern of test_room_warp.py)."""
    import argparse as ap_
    import threading

    class Conn:
        actor = 0x10000005

        def __init__(self):
            self.sent = []
            self.zs = types.SimpleNamespace(chara={})

        def ipc(self, name, payload, opcode=None, src=None):
            self.sent.append((name, opcode, bytes(payload)))

    def bridge(territory):
        b = object.__new__(bf.BridgeConn)
        b.c = Conn(); b.lock = threading.RLock(); b.logs = []; b.L = b.logs.append
        b.link = Link(); b.a = ap_.Namespace(territory=territory, e3_load=set(), e3_move=False)
        b.free = list(range(1, 200)); b.next_id = 0x40000001; b.pos = (0.0, 0.0, 0.0); b.rot = 0.5; b.last_pos_sent = 0.0
        b.in_world = True; b.zoning = False; b.evflow = None; b.evmirror = None; b.player = 0x10000005
        b.send = lambda name, payload, src=None: b.c.sent.append((name, None, bytes(payload)))
        b.r_quest_state(dict(type='quest-state', active=[], completed=[], attuned=[], level=1, jobId=7))
        b.c.sent.clear(); b.link.msgs.clear(); b.logs.clear()
        return b

    def click(territory, target, handler):
        b = bridge(territory)
        b._events_client(766, talk_payload(target, handler))
        return b

    os.environ.pop('OF_HOUSING', None)
    off = [click(129, T1(2470161), 131160), click(339, T1(1), 131148)]
    os.environ['OF_HOUSING'] = '1'
    on = [click(129, T1(2470161), 131160), click(339, T1(1), 131148)]
    check('bridge: client packets of the two clicks are byte for byte the switch-off ones (%d packets)' % sum(len(b.c.sent) for b in off),
          [b.c.sent for b in on] == [b.c.sent for b in off] and all(b.c.sent for b in off))
    check('bridge: off sends no housing-warp; on sends exactly one per click',
          not any(m.get('type') == 'housing-warp' for b in off for m in b.link.msgs)
          and [[m['warpRow'] for m in b.link.msgs if m.get('type') == 'housing-warp'] for b in on] == [[131160], [131148]], [b.link.msgs for b in on])
    os.environ.pop('OF_HOUSING', None)


if __name__ == '__main__':
    sys.exit(main())
