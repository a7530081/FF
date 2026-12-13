"""Offline replay for e27_gathering_wire.py (pure; no sockets, no client, no rules process).
Run: python -I -B -X utf8 work/original-client-run/e27_gathering_test_wire.py   (exit 0 = all pass)

Client packets are built with the documented layouts (docs/original-client-event-packets.md section 3: Talk 766, EventReturn 710 via
event_packets.encode_client); host answers are the exact gather-result shapes GatheringWireHost.cs returns (its own replay,
GatheringWireChecks.cs, feeds the host the messages asserted here). Loot goes through the real inventory_flow.loot_packets_from.
TEST FIXTURES (not TC values, not claims): handler type 0xEE, scene 7, select map slot=0,row=1, target 0x100007A3B.
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e27_gathering_wire as gw      # noqa: E402
import event_packets as ep           # noqa: E402
import inventory_flow as invf        # noqa: E402

FAILS, PASSES = [], []
HT = 0xEE                                       # TEST FIXTURE handler type
TARGET = (1 << 32) | 0x7A3B                     # TEST FIXTURE 766 target (type byte 1, low dword id)
HANDLER = (HT << 16) | 30013                    # GatheringPoint 30013 (sys-gathering points.json)
ON = {'OF_GATHER': '1', 'OF_GATHER_HANDLER_TYPE': '0xEE'}
FULL = dict(ON, OF_GATHER_SCENE='7', OF_GATHER_SELECT_MAP='slot=0,row=1')
OPEN_KEYS = {'type', 'op', 'ctx', 'target', 'handler', 'point', 'objectType'}      # read by GatheringWireHost.Handle
SELECT_KEYS = {'type', 'op', 'ctx', 'instance', 'slot', 'gatherRow'}
CLOSE_KEYS = {'type', 'op', 'ctx', 'instance', 'reason'}


def check(ok, name):
    (PASSES if ok else FAILS).append(name)
    print(('PASS ' if ok else 'FAIL ') + name)


def talk(handler=HANDLER, target=TARGET):
    return struct.pack('<QII', target, handler, 0)                  # 766, 16 B (MEASURED layout)


def ret(params, handler=HANDLER, scene=7):
    return ep.encode_client(710, (handler, scene, 0, params))        # 710, 16 B (MEASURED layout)


def names(out):
    return [s.name for s in out.packets]


class FakeLink:
    def __init__(self):
        self.sent = []

    def send(self, **m):
        json.dumps(m)                                                # must be JSON-line serialisable as the real Link does
        self.sent.append(m)


class FakeConn:
    def __init__(self):
        self.ipc_log = []

    def ipc(self, name, payload, opcode=None):
        self.ipc_log.append((name, opcode, payload))


class FakeBridge:
    def __init__(self, link=True):
        self.c, self.link, self.lines, self.released, self.loots = FakeConn(), FakeLink() if link else None, [], [], []
        self.in_world, self.zoning = True, False

    def L(self, s):
        self.lines.append(s)

    def _conditions_release(self, why):
        self.released.append(why)

    def r_inv_loot(self, m):                                         # the real bridge method calls the same builder
        self.loots.append(m)
        for name, op, payload in invf.loot_packets_from(m, self.L):
            self.c.ipc(name, payload, opcode=op)


def host_open(ctx, accepted=True, reason=None):
    return {'type': 'gather-result', 'ctx': ctx, 'op': 'open', 'accepted': accepted, 'reason': reason, 'point': 30013, 'instance': TARGET,
            'handler': HANDLER, 'attempt': 0, 'remaining': 2, 'phase': 'open' if accepted else None,
            'members': [{'slot': 0, 'gatherRow': 137, 'item': 5509, 'name': '乳膠'}, {'slot': 1, 'gatherRow': 133, 'item': 5380, 'name': '楓木原木'}]}


LOOT = {'type': 'inv-loot', 'source': 'gather', 'bnpcName': 0, 'accepted': True, 'reason': None, 'drops': [{'item': 5509, 'qty': 1}],
        'changed': [{'c': 0, 's': 0, 'item': 5509, 'qty': 1, 'hq': False, 'cond': 30000, 'primary': True}], 'itemLevel': 1, 'gil': 0}


def main():
    with open(os.path.join(HERE, '..', '..', 'data', 'original-client', 'systems', 'gathering', 'register.json'), encoding='utf8') as f:
        reg = json.load(f)
    check(reg.get('enabled') is False and reg['switch']['default'] == 'off' and reg['switch']['env'] == gw.SWITCH
          and reg['switch']['enabledValue'] == '1' and reg['openOpcodes'] is True, 'gathering remains off with unverified opcodes')
    if '--applied' in sys.argv:
        with open(os.path.join(HERE, 'bridge_front.py'), encoding='utf8') as f:
            bridge = f.read()
        compile(bridge, 'bridge_front.py', 'exec')  # syntax only
        for fragment in ('import e27_gathering_wire as e27gather', 'e27gather.bridge_client(self, op, p)',
                         'e27gather.bridge_host(self, m)', 'import e27_glamour_wire as e27g'):
            check(bridge.count(fragment) == 1, 'static bridge hook: ' + fragment)
    check(all(not gw.enabled({'OF_GATHER': v}) for v in ('true', ' 1', '2')), 'only exact 1 opts in')
    # ---- switches: default off; handler type unset / owned by another flow = never consumed
    for env, why in (({}, 'all unset'), ({'OF_GATHER': '1'}, 'handler type unset'), ({'OF_GATHER_HANDLER_TYPE': '0xEE'}, 'OF_GATHER unset'),
                     ({'OF_GATHER': '1', 'OF_GATHER_HANDLER_TYPE': '1'}, 'type 1 = Quest'), ({'OF_GATHER': '1', 'OF_GATHER_HANDLER_TYPE': '0x1F'}, 'type 0x1F = SwitchTalk'),
                     ({'OF_GATHER': '1', 'OF_GATHER_HANDLER_TYPE': 'x'}, 'unparsable')):
        br = FakeBridge()
        check(gw.bridge_client(br, 766, talk(), env) is False and gw.ATTR not in br.__dict__ and not br.c.ipc_log and not br.link.sent,
              'inert (%s): 766 untouched, no state, nothing sent' % why)
    check(gw.select_map({'OF_GATHER_SELECT_MAP': 'slot=0,row=0'}) is None and gw.select_map({}) is None and gw.select_map({'OF_GATHER_SELECT_MAP': 'slot=2,row=3'}) == (2, 3),
          'select map parse: unset / same index refused, slot=2,row=3 -> (2, 3)')

    # ---- not ours: other handler types, other packets, out of world
    br = FakeBridge()
    check(gw.bridge_client(br, 766, talk(handler=ep.handler_id('DefaultTalk', 7)), ON) is False and not br.c.ipc_log, 'a DefaultTalk 766 is left to the existing event flow')
    check(gw.bridge_client(br, 710, ret([0, 137]), ON) is False, 'a 710 with no gathering event open is left alone')
    check(gw.bridge_client(br, 766, talk()[:8], ON) is False, 'a short 766 is left alone')
    br.zoning = True
    check(gw.bridge_client(br, 766, talk(), ON) is False and not br.c.ipc_log, 'zoning: nothing consumed')

    # ---- open -> host refuses (the live default: uses OPEN) -> start then finish echo, release, no close sent
    br = FakeBridge()
    check(gw.bridge_client(br, 766, talk(), ON) is True, 'gathering 766 consumed')
    st = [x for x in br.c.ipc_log if x[0] == 'EventStart']
    d = ep.decode_event_start(st[0][2]) if st else {}
    m = br.link.sent[0] if br.link.sent else {}
    check(len(st) == 1 and st[0][1] == 721 and d.get('target') == TARGET and d.get('handler') == HANDLER and d.get('type') == 1 and d.get('arg') == 0,
          '721 EventStart echoes the 766 target and handler, type 1 Talk: %s' % d)
    check(set(m) == OPEN_KEYS and m['op'] == 'open' and m['target'] == TARGET and m['handler'] == HANDLER and m['point'] == 30013 and m['objectType'] == 1,
          'host open message (keys read by GatheringWireHost): %s' % m)
    gw.bridge_host(br, host_open(m['ctx'], False, 'remaining-unverified'), ON)
    fin = [x for x in br.c.ipc_log if x[0] == 'EventFinish']
    check(len(fin) == 1 and fin[0][1] == 177 and fin[0][2] == ep.event_finish(HANDLER, 1, 1, 0)[1] and br.released == ['gather finish'] and len(br.link.sent) == 1
          and br.__dict__[gw.ATTR].active is None, 'refused open: 177 echoes handler/type/arg, conditions released, no close (host has no visit)')

    # ---- accepted open without a measured window scene -> finished at once, host visit closed
    br = FakeBridge()
    gw.bridge_client(br, 766, talk(), ON)
    gw.bridge_host(br, host_open(br.link.sent[0]['ctx']), ON)
    c = br.link.sent[-1]
    check(names_of(br) == ['EventStart', 'EventFinish'] and set(c) == CLOSE_KEYS and c['op'] == 'close' and c['reason'] == 'window-unverified' and c['instance'] == TARGET,
          'accepted open, scene OPEN: start + finish, close(window-unverified) to the host')

    # ---- the full fixture path: open -> EventPlay -> 710 select -> loot -> finish + close
    br = FakeBridge()
    gw.bridge_client(br, 766, talk(), FULL)
    gw.bridge_host(br, host_open(br.link.sent[0]['ctx']), FULL)
    play = [x for x in br.c.ipc_log if x[0] == 'EventPlay']
    pd = ep.decode_event_play(play[0][2]) if play else {}
    check(len(play) == 1 and play[0][1] == 502 and pd.get('target') == TARGET and pd.get('handler') == HANDLER and pd.get('scene') == 7 and pd.get('params') == [],
          'fixture scene: EventPlay 502 for the started handler, no params (window params OPEN): %s' % pd)
    check(gw.bridge_client(br, 710, ret([9, 9], handler=HANDLER + 1), FULL) is False, 'a 710 for another handler is not ours')
    check(gw.bridge_client(br, 710, ret([0, 137]), FULL) is True, 'the 710 of the open gathering event is consumed')
    s = br.link.sent[-1]
    check(set(s) == SELECT_KEYS and s['op'] == 'select' and s['instance'] == TARGET and s['slot'] == 0 and s['gatherRow'] == 137,
          'select message from params via the map: %s' % s)
    check(gw.bridge_client(br, 710, ret([1, 133]), FULL) is True and br.link.sent[-1] is s, 'a second return while selecting is consumed and ignored')
    res = {'type': 'gather-result', 'ctx': s['ctx'], 'op': 'select', 'accepted': True, 'reason': None, 'point': 30013, 'instance': TARGET, 'handler': HANDLER,
           'attempt': 1, 'remaining': 1, 'phase': 'open', 'item': 5509, 'qty': 1, 'loot': LOOT}
    n0 = len(br.c.ipc_log)
    gw.bridge_host(br, res, FULL)
    tail = [x[0] for x in br.c.ipc_log[n0:]]
    check(tail == ['UpdateInventorySlot', 'SystemLogMessage', 'EventFinish'] and br.loots == [LOOT] and br.link.sent[-1]['op'] == 'close'
          and br.released == ['gather finish'], 'select result: 835 slot + 488 obtain line (existing r_inv_loot), then 177, close, release: %s' % tail)
    want = [(n, op, pl) for n, op, pl in invf.loot_packets_from(LOOT)]
    check(br.c.ipc_log[n0:n0 + 2] == want and want[0][1] == 835, '835 / 488 payloads are byte-identical to the existing loot builder output')
    gw.bridge_host(br, res, FULL)
    check([x[0] for x in br.c.ipc_log[-2:]] == ['UpdateInventorySlot', 'SystemLogMessage'] and len([x for x in br.c.ipc_log if x[0] == 'EventFinish']) == 1,
          'a late/replayed result after the finish: its (host-persisted) loot is still shown (835 is absolute), no second finish (stale ctx)')

    # ---- select layout unmeasured: a return closes the event; short params too
    for env, why in ((dict(ON, OF_GATHER_SCENE='7'), 'select-layout-unverified'), (dict(FULL, OF_GATHER_SELECT_MAP='slot=0,row=5'), 'select-params-short')):
        br = FakeBridge()
        gw.bridge_client(br, 766, talk(), env)
        gw.bridge_host(br, host_open(br.link.sent[0]['ctx']), env)
        gw.bridge_client(br, 710, ret([0, 137]), env)
        check(br.link.sent[-1]['op'] == 'close' and br.link.sent[-1]['reason'].startswith(why) and names_of(br)[-1] == 'EventFinish' and br.released,
              'return with %s: finish + close' % why)

    # ---- never stuck: second click while open; no rules link; zone change closes the host visit
    br = FakeBridge()
    gw.bridge_client(br, 766, talk(), FULL)
    gw.bridge_client(br, 766, talk(handler=(HT << 16) | 30012, target=TARGET + 1), FULL)
    check(names_of(br) == ['EventStart', 'EventStart', 'EventFinish'] and len(br.link.sent) == 1 and br.__dict__[gw.ATTR].active['handler'] == HANDLER,
          'second node click while one is open: started and finished at once, the first stays')
    br.zoning = True
    gw.bridge_client(br, 0x1FF, b'\0' * 8, FULL)
    check(br.link.sent[-1]['op'] == 'close' and br.link.sent[-1]['reason'] == 'zoning' and br.__dict__[gw.ATTR].active is None, 'zone change: host visit closed, front state dropped')
    br = FakeBridge(link=False)
    check(gw.bridge_client(br, 766, talk(), ON) is True and names_of(br) == ['EventStart', 'EventFinish'] and br.released and br.__dict__[gw.ATTR].active is None,
          'no rules link: started and finished at once')

    print('E27-GATHER FRONT %d/%d' % (len(PASSES), len(PASSES) + len(FAILS)))
    return 1 if FAILS else 0


def names_of(br):
    return [x[0] for x in br.c.ipc_log]


if __name__ == '__main__':
    sys.exit(main())
