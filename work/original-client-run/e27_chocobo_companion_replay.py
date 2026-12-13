"""E27 lane c5-sys-chocobo-companion: offline replay of a client 基沙爾野菜 use (no game, no server, no socket).

Steps, all over documented packets only:
  1. build the ActionRequest 473 payload of the fixture from the MEASURED layout (docs/original-client-inventory-packets.md 3.2),
  2. decode it with the front's own e3_exp.decode_action and map it to the item-use message the way bridge_front._item_action does,
  3. check that the existing item table has no row for the item (so with the switch OFF the host refuses it: "no-item-action"),
  4. check the refusal bytes the front sends for ANY refused item: ACS 700 {0, 2, item, 0, 0, seq} (bridge_front.py r_item_result).
The host side (message -> item-result per case) is checked by the scratch C# harness over the same fixture (STATUS.md).
Run: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/original-client-run/e27_chocobo_companion_replay.py
"""
import copy
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import e3_exp as e3  # noqa: E402

FIX = os.path.join(REPO, 'data', 'original-client', 'e27-sys-chocobo-companion', 'replay-item-use.json')
ITEMS = os.path.join(REPO, 'data', 'original-client', 'items', 'item-actions.json')


def frame_473(f):
    """u8 exec, u8 type, pad2, u32 action @4, u16 seq @8, u16 @0xa, u16 @0xc, pad2, u64 target @0x10, u32 arg @0x18 (e3_exp.decode_action)."""
    arg = ((f['container'] & 0xFFFF) << 16) | (f['slot'] & 0xFFFF)
    return struct.pack('<BBxxIHHHxxQI', f['exec'], f['type'], f['item'], f['seq'], 0, 0, f['target'], arg)


def to_message(op, payload):
    """Same mapping as bridge_front._item_action for a use from a named bag slot (no inventory mirror needed)."""
    d = e3.decode_action(op, payload)
    if d is None or d.get('type') != 2:
        return None
    raw = d['action']; arg = d.get('arg', 0) & 0xFFFFFFFF
    return dict(type='item-use', seq=d['seq'], item=raw, hq=raw >= 1000000, c=arg >> 16, s=arg & 0xFFFF)


def validate(fx):
    fails = []
    if fx.get('enabled') is not False:
        fails.append('replay must remain disabled')
    f = fx['frame']
    if f['op'] != e3.C_ACTION:
        fails.append('fixture op is not C_ACTION 473')
    p = frame_473(f)
    if len(p) != 0x1c:
        fails.append('473 payload length %d != 0x1c' % len(p))
    m = to_message(f['op'], p)
    if m != fx['message']:
        fails.append('decoded message %r != fixture %r' % (m, fx['message']))
    if to_message(f['op'], p[:1] + b'\x01' + p[2:]) is not None:
        fails.append('a type-1 action must not become an item use')
    items = json.load(open(ITEMS, encoding='utf-8'))['items']
    if str(f['item']) in items:
        fails.append('item-actions.json now has %d: the switch-off path changed, re-judge the lane' % f['item'])
    a = fx['refusalAcs']
    acs = e3.p_acs(a['category'], *a['params'])
    if struct.unpack_from('<H', acs, 0)[0] != 700 or list(struct.unpack_from('<6I', acs, 4)) != [0, 2, f['item'], 0, 0, f['seq']]:
        fails.append('ACS 700 refusal layout')
    if len(acs) != 32:
        fails.append('ACS payload length %d' % len(acs))
    cases = fx['hostCases']
    keys = [(66698 in c['completed'], c['inDuty'], c['recruited']) for c in cases]
    expected = {(True, False, False): ('ok', 'e27-chocobo-spawn-open', 1800),
                (False, False, False): ('companion-locked', 'companion-locked', 0),
                (True, True, False): ('in-duty', 'in-duty', 0),
                (True, False, True): ('party-recruited', 'party-recruited', 0)}
    if len(keys) != len(expected) or set(keys) != set(expected):
        fails.append('fixture coverage')
    for key, c in zip(keys, cases):
        if expected.get(key) != (c['decision'], c['reason'], c['wouldSeconds']):
            fails.append('refusal contract')
        if c['decision'] == 'ok' and c['reason'] != 'e27-chocobo-spawn-open':
            fails.append('an accepted decision must still be refused while the spawn is OPEN: %s' % c['name'])
    return fails


def main():
    fx = json.load(open(FIX, encoding='utf-8'))
    fails = validate(fx)
    mutations = [
        ('replay must remain disabled', lambda f: f.update(enabled=True)),
        ('fixture coverage', lambda f: f['hostCases'].pop()),
        ('refusal contract', lambda f: f['hostCases'][0].update(reason='accepted')),
        ('refusal contract', lambda f: f['hostCases'][1].update(wouldSeconds=1800)),
        ('ACS 700 refusal layout', lambda f: f['refusalAcs'].update(category=701)),
    ]
    for expected, mutate in mutations:
        changed = copy.deepcopy(fx)
        mutate(changed)
        if expected not in validate(changed):
            fails.append('missed mutation: ' + expected)
    for x in fails:
        print('FAIL', x)
    print('PASS e27_chocobo_companion_replay (473 -> item-use -> ACS 700, %d host cases in fixture, 5 mutations)' % len(fx['hostCases']) if not fails else 'FAILED %d' % len(fails))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
