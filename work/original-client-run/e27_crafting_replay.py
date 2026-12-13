"""E27 wire-crafting offline replay (engineering check only; no socket, no client, no rules host process).
Run: python -I -B -X utf8 e27_crafting_replay.py [TC exd dir]   (exit 0 = all passed; the exd dir defaults to the repo's sibling TC export). Not named test_*.py, so the suite glob does not pick it up until the
integrator renames it (HOOKS.md).

It drives the front entry points of e27_crafting_flow.py with the control-file TEST AID commands, answers them with HOST_ANSWERS (JSON lines
recorded from src/Reimagined.OriginalFront/E27/CraftingWire.cs with the CraftingWireChecks.StubPort rules stub, 2026-12-12, scratch build),
and decodes the packets it sends with struct at the offsets documented in docs/original-client-inventory-packets.md (835 = ItemInfo layout,
2.1 table and 4.5; SystemLogMessage 488 +0 handler, +4 LogMessage row, +8 count, +0xc params). The stub is not crafting rules: material use,
result and slot choice are stub values. Nothing here proves client behaviour.
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
for k in ('OF_CRAFT', 'OF_CRAFT_LOG_LINES'):
    os.environ.pop(k, None)

import e27_crafting_flow as C      # noqa: E402
import inventory_flow as flow      # noqa: E402

HOST_ANSWERS = {
    "off-start": '{"type":"craft-result","ctx":1,"op":"start","accepted":false,"reason":"crafting-disabled","attempt":0,"recipeId":0,"phase":"idle","item":0,"qty":0,"hq":false,"changed":[]}',
    "refuse-materials": '{"type":"craft-result","ctx":1,"op":"start","accepted":false,"reason":"materials","attempt":0,"recipeId":1,"phase":"idle","item":0,"qty":0,"hq":false,"changed":[]}',
    "start": '{"type":"craft-result","ctx":2,"op":"start","accepted":true,"reason":null,"attempt":1,"recipeId":1,"phase":"working","item":5056,"qty":1,"hq":false,"changed":[]}',
    "refuse-bag-full": '{"type":"craft-result","ctx":3,"op":"complete","accepted":false,"reason":"bag-full","attempt":1,"recipeId":1,"phase":"working","item":0,"qty":0,"hq":false,"changed":[]}',
    "complete": '{"type":"craft-result","ctx":4,"op":"complete","accepted":true,"reason":null,"attempt":1,"recipeId":1,"phase":"completed","item":5056,"qty":1,"hq":false,"changed":[{"c":0,"s":0,"item":0,"qty":0,"hq":false,"cond":0,"primary":false},{"c":0,"s":1,"item":0,"qty":0,"hq":false,"cond":0,"primary":false},{"c":2001,"s":0,"item":0,"qty":0,"hq":false,"cond":0,"primary":false},{"c":0,"s":2,"item":5056,"qty":1,"hq":false,"cond":30000,"primary":true}]}',
    "start2": '{"type":"craft-result","ctx":5,"op":"start","accepted":true,"reason":null,"attempt":2,"recipeId":1,"phase":"working","item":5056,"qty":1,"hq":false,"changed":[]}',
    "cancel": '{"type":"craft-result","ctx":6,"op":"cancel","accepted":true,"reason":null,"attempt":2,"recipeId":1,"phase":"cancelled","item":5056,"qty":1,"hq":false,"changed":[]}',
    "sync": '{"type":"craft-state","enabled":true,"attached":true,"attempt":0,"recipeId":0,"phase":"cancelled"}',
}
A = {k: json.loads(v) for k, v in HOST_ANSWERS.items()}
# login inventory of the replay (synthetic): the stub recipe's inputs in bag 0 slots 0/1 and the shard in 2001 slot 0
LOGIN = {'gil': 0, 'itemLevel': 0, 'slots': [dict(c=0, s=0, item=5106, qty=2, hq=False, cond=0), dict(c=0, s=1, item=5107, qty=1, hq=False, cond=0),
                                           dict(c=2001, s=0, item=2, qty=1, hq=False, cond=0)]}

PASSED = []


def check(ok, what):
    if not ok:
        raise SystemExit('FAIL ' + what)
    PASSED.append(what)
    print('PASS ' + what)


class Link:
    def __init__(self):
        self.sent = []

    def send(self, **m):
        self.sent.append(m)


class FakeBridge:
    """The bridge members the hooks touch: L, link, inv_mirror, _inv_send, r_unknown (same names as bridge_front.Bridge)."""

    def __init__(self):
        self.lines, self.packets, self.unknown = [], [], []
        self.link = Link()
        self.inv_mirror = flow.InventoryMirror(LOGIN)

    def L(self, s):
        self.lines.append(s)

    def _inv_send(self, seq):
        self.packets.extend(seq)

    def r_unknown(self, m):
        self.unknown.append(m)
        self.L('RULES unhandled %s' % json.dumps(m)[:300])

    # E13/E19 command fall-through stand-in: what bridge.command does after the hook returned False
    def command(self, cmd, why):
        if C.on_command(self, cmd):
            return 'craft'
        return 'fallthrough'


def decode_835(p):
    assert len(p) == 64, len(p)
    container, slot, qty, item = struct.unpack_from('<HHII', p, 8)
    crafter, flags = struct.unpack_from('<QB', p, 0x18)
    cond, = struct.unpack_from('<H', p, 0x22)
    return dict(c=container, s=slot, qty=qty, item=item, crafter=crafter, flags=flags, cond=cond)


def decode_log(p):
    handler, row, count = struct.unpack_from('<IIB', p, 0)
    return dict(handler=handler, row=row, params=list(struct.unpack_from('<%dI' % count, p, 0xc)))


def by_kind(packets):
    return [(n, op) for n, op, _ in packets]


def main():
    # ---- switch off (default): nothing is sent, nothing is handled
    b = FakeBridge()
    check(not C.on() and b.command('craft start 1', 'control') == 'fallthrough' and b.link.sent == [] and b.lines == [],
          'off: the control command falls through untouched and nothing goes to the rules')
    check(C.on_result(b, A['complete']) is None and b.unknown == [A['complete']] and b.packets == [] and 'e27_craft' not in b.__dict__,
          'off: a craft-result is logged as unhandled (r_unknown) and no packet is sent')
    check(C.on_state(b, A['sync']) is None and len(b.unknown) == 2, 'off: craft-state goes to r_unknown')
    os.environ['OF_CRAFT_LOG_LINES'] = '1'
    check(not C.log_lines_on(), 'off: the log-line switch alone does nothing')
    os.environ.pop('OF_CRAFT_LOG_LINES')

    # ---- switch on, log lines off
    for flag in ('true', '2', ' 1'):
        os.environ['OF_CRAFT'] = flag
        check(not C.on(), 'only exact 1 opts in: ' + flag)
    os.environ['OF_CRAFT'] = '1'
    b = FakeBridge()
    check(b.command('craft', 'control') == 'craft' and b.link.sent == [] and 'usage' in b.lines[-1], 'on: a bad craft command prints the usage and sends nothing')
    check(b.command('craft start x', 'control') == 'craft' and b.link.sent == [], 'on: a non-numeric recipe is not sent')
    check(b.command('shop bbfake 1 1 1', 'control') == 'fallthrough' and b.link.sent == [], 'on: other commands still fall through')
    b.command('craft start 1', 'control')
    m = b.link.sent[-1]
    check(m == {'type': 'craft-op', 'ctx': 1, 'op': 'start', 'recipeId': 1}, 'on: craft start sends craft-op start with a front ctx and the recipe only: %s' % m)
    C.on_result(b, A['refuse-materials'])
    check(b.packets == [] and C.state(b).attempt == 0 and 'refused: materials' in b.lines[-1], 'on: a refused start sends no packet (log lines off)')
    b.command('craft start 1', 'control')
    C.on_result(b, A['start'])
    st = C.state(b)
    check(st.attempt == 1 and st.recipe == 1 and st.phase == 'working' and b.packets == [], 'on: an accepted start records the host attempt 1; no packet')
    b.command('craft complete', 'control')
    m = b.link.sent[-1]
    check(m == {'type': 'craft-op', 'ctx': 3, 'op': 'complete', 'attempt': 1}, 'on: complete names the host attempt only (no success/item/qty): %s' % m)
    C.on_result(b, A['refuse-bag-full'])
    check(b.packets == [] and st.phase == 'working', 'on: a refused complete keeps the attempt and sends nothing')
    b.command('craft complete', 'control')
    seq = C.on_result(b, A['complete'])
    check(by_kind(seq) == [('UpdateInventorySlot', 835)] * 4 and b.packets == seq, 'on: accepted complete = one 835 per changed slot, nothing else: %s' % by_kind(seq))
    got = [decode_835(p) for _, _, p in seq]
    check([(g['c'], g['s'], g['item'], g['qty']) for g in got] == [(0, 0, 0, 0), (0, 1, 0, 0), (2001, 0, 0, 0), (0, 2, 5056, 1)]
          and got[3]['cond'] == 30000 and all(g['flags'] == 0 and g['crafter'] == 0 for g in got),
          'on: 835 bytes decode to the host slots (+8 container, +0xa slot, +0xc qty, +0x10 item, +0x22 condition): %s' % got)
    check(b.inv_mirror.slots.get((0, 2), {}).get('item') == 5056 and (0, 0) not in b.inv_mirror.slots and (2001, 0) not in b.inv_mirror.slots,
          "on: the front's inventory mirror follows the settled slots")
    check(st.phase == 'completed', 'on: the attempt is completed')
    b.command('craft start 1', 'control')
    C.on_result(b, A['start2'])
    b.command('craft cancel', 'control')
    check(b.link.sent[-1] == {'type': 'craft-op', 'ctx': 6, 'op': 'cancel', 'attempt': 2}, 'on: cancel names attempt 2')
    n = len(b.packets)
    C.on_result(b, A['cancel'])
    check(len(b.packets) == n and st.phase == 'cancelled', 'on: cancel sends no slot packet (log lines off)')
    b.command('craft sync', 'control')
    check(b.link.sent[-1] == {'type': 'craft-sync'}, 'on: craft sync sends craft-sync')
    C.on_state(b, A['sync'])
    check(st.attempt == 0 and st.phase == 'cancelled', 'on: craft-state replaces the front view')
    check(C.on_result(b, A['complete']) is None and 'unknown ctx' in b.lines[-1] and len(b.packets) == n, 'on: a result for an unknown or repeated ctx is ignored')
    nolink = FakeBridge(); nolink.link = None
    check(nolink.command('craft start 1', 'control') == 'craft' and 'no rules link' in nolink.lines[-1], 'on: no rules link = log only')

    # ---- switch on + log lines (candidate rows, INFERRED use)
    os.environ['OF_CRAFT_LOG_LINES'] = '1'

    def logs(seq):
        return [decode_log(p) for name, op, p in seq if name == 'SystemLogMessage']

    s = C.packets_for_result(A['start'])
    check(by_kind(s) == [('SystemLogMessage', 488)] and logs(s) == [dict(handler=0, row=1150, params=[5056])], 'log lines: start = 488 row 1150 [item]: %s' % logs(s))
    s = C.packets_for_result(A['complete'])
    check(by_kind(s)[:4] == [('UpdateInventorySlot', 835)] * 4 and logs(s) == [dict(handler=0, row=1156, params=[5056])], 'log lines: complete = 4 x 835 then row 1156 [item]')
    s = C.packets_for_result(A['cancel'])
    check(logs(s) == [dict(handler=0, row=1161, params=[])], 'log lines: cancel = row 1161')
    check(logs(C.packets_for_result(A['refuse-materials'])) == [dict(handler=0, row=1144, params=[])]
          and logs(C.packets_for_result(A['refuse-bag-full'])) == [dict(handler=0, row=1134, params=[])], 'log lines: refusals materials / bag-full = rows 1144 / 1134')
    check(C.packets_for_result(A['off-start']) == [], 'log lines: a refusal without a row (crafting-disabled) sends nothing')
    hq = dict(A['complete'], hq=True, qty=2, changed=[dict(c=0, s=2, item=5056, qty=2, hq=True, cond=30000, primary=True)])   # synthetic variant
    s = C.packets_for_result(hq)
    g = decode_835(s[0][2])
    check(g['item'] == 5056 + 1000000 and g['flags'] == 1 and logs(s) == [dict(handler=0, row=1157, params=[5056 + 1000000, 2])],
          'log lines: an HQ x2 result (synthetic) = wire item +1,000,000, flag 1, row 1157 [item, n]')
    os.environ.pop('OF_CRAFT_LOG_LINES')
    os.environ.pop('OF_CRAFT')

    # ---- local data: names verbatim (items.json) and LogMessage row text (TC sheet, when the read-only export is present)
    items = {r['id']: r['name'] for r in json.load(open(os.path.join(ROOT, 'data', 'original-client', 'items', 'items.json'), encoding='utf-8'))['rows']
             if r['id'] in (2, 5056, 5106, 5107)}
    check(items == {2: '火之碎晶', 5056: '青銅錠', 5106: '銅礦', 5107: '錫礦'}, 'data: the stub items exist with these TC names: %s' % items)
    if '--applied' in sys.argv:
        with open(os.path.join(HERE, 'bridge_front.py'), encoding='utf8') as f:
            bridge = f.read()
        compile(bridge, 'bridge_front.py', 'exec')  # syntax only
        for fragment in ('import e27_crafting_flow as e27c', 'e27c.on_command(self, cmd)',
                         'e27c.on_result(self, m)', 'e27c.on_state(self, m)'):
            check(bridge.count(fragment) == 1, 'static bridge hook: ' + fragment)
    paths = [a for a in sys.argv[1:] if not a.startswith('--')]
    exd = paths[0] if paths else os.environ.get('E27_TC_EXD') or os.environ.get('TC_EXD') or os.path.normpath(os.path.join(ROOT, '..', 'FINAL FANTASY XIV TC', '素材提取', 'named_tables', 'exd'))
    if os.path.isfile(os.path.join(exd, 'LogMessage.exh')):
        sys.path.insert(0, os.path.join(ROOT, 'tools', 'job_audit'))
        from pathlib import Path
        from local_excel import read_sheet
        rows = read_sheet(Path(exd), 'LogMessage', row_ids={1134, 1144, 1150, 1151, 1156, 1157, 1161}).rows
        want = {1134: '的背包已滿，無法進行製作作業。', 1144: '素材不足，無法進行製作作業。', 1150: '開始製作「」。', 1151: '開始製作「」×',
                1156: '製作「」成功！', 1157: '製作「」×', 1161: '中止了製作作業。'}
        check(all(want[r] in rows[r]['Column0'] for r in want), 'data: LogMessage rows 1134/1144/1150/1151/1156/1157/1161 carry the crafting texts')
    else:
        raise SystemExit('OPEN: data LogMessage sheet not present at %s' % exd)
    print('E27 CRAFTING REPLAY %d/%d' % (len(PASSED), len(PASSED)))


if __name__ == '__main__':
    main()
