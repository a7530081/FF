"""E27 c5-sys-treasure-hunt offline replay test (front side). Drives e27_treasure_hunt_front with the 473 payloads of
e27_treasure_hunt_replay.json and compares the rules messages and the 488 packets with the fixture; cross-checks the encoders against
the existing travel_packets / inventory_packets ones. No socket, no client, no save. Run: python -B e27_treasure_hunt_test.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e27_treasure_hunt_front as thf  # noqa: E402

N = [0, 0]


def check(ok, what):
    N[0] += 1
    if ok:
        N[1] += 1
    print(('PASS ' if ok else 'FAIL ') + what)


class Link:
    def __init__(self):
        self.sent = []

    def send(self, **m):
        self.sent.append(m)


class Ipc:
    def __init__(self):
        self.out = []

    def ipc(self, name, payload, opcode=None):
        self.out.append((name, opcode, payload))


class A:
    territory = 0


class FakeBridge:
    def __init__(self, territory, pos, in_duty=False):
        self.a = A(); self.a.territory = territory
        self.pos = tuple(pos); self.in_duty_zone = in_duty
        self.link = Link(); self.c = Ipc(); self.lines = []

    def L(self, s):
        self.lines.append(s)


def main():
    with open(os.path.join(HERE, 'e27_treasure_hunt_replay.json'), encoding='utf-8') as f:
        doc = json.load(f)
    saved = os.environ.get(thf.SWITCH)
    ctx = {'th_ctx': 0}
    try:
        os.environ.pop(thf.SWITCH, None)
        bridge = FakeBridge(148, (0, 0, 0))
        check(thf.on_host(bridge, {'log': 3760}) == (None, None) and not bridge.c.out and not bridge.lines,
              'off refuses host result without logging or sending')
        for c in doc['cases']:
            os.environ.pop(thf.SWITCH, None)
            if c['env'] not in ({}, {thf.SWITCH: '1'}):
                raise ValueError("unexpected fixture environment")
            os.environ.update(c['env'])
            if c.get('client'):
                b = FakeBridge(c['bridge']['territory'], c['bridge']['pos'], c['bridge'].get('inDuty', False))
                exp = c['toHost']
                # the front allocates ctx itself: give it the fixture's ctx - 1 so the ids line up with the host-only cases in between
                b.__dict__['th_ctx'] = (exp['ctx'] - 1) if exp else ctx['th_ctx']
                got = thf.on_client(b, c['client']['opcode'], bytes.fromhex(c['client']['payloadHex']))
                check(got == exp and (b.link.sent == ([exp] if exp else [])) and not b.c.out,
                      '%s: toHost %s' % (c['name'], got))
            if c.get('fromHost'):
                b = FakeBridge(0, (0, 0, 0))
                line, pkt = thf.on_host(b, c['fromHost'])
                hexout = pkt[1].hex() if pkt else None
                check(line is not None and hexout == c['clientOut'] and len(b.c.out) == (1 if pkt else 0),
                      '%s: clientOut %s' % (c['name'], hexout))
        # encoders agree with the existing, documented ones
        import travel_packets as tpk
        import inventory_packets as ip
        for c in doc['cases']:
            if c.get('client'):
                p = bytes.fromhex(c['client']['payloadHex'])
                t = tpk.decode_action_request(p); mine = thf.decode_action_request(473, p)
                check(all(t[k] == mine[k] for k in ('type', 'id', 'seq', 'target')), 'decode 473 == travel_packets for %s' % c['name'])
        for row, params in ((3750, [6688, 2001087]), (3751, [0]), (3760, [])):
            check(thf.system_log(row, params) == ip.system_log_message(row, params), '488 row %d %s == inventory_packets.system_log_message' % (row, params))
        os.environ.pop(thf.SWITCH, None)
        b = FakeBridge(148, (0, 0, 0)); b.link = None
        os.environ[thf.SWITCH] = '1'
        check(thf.on_client(b, 473, b'\x01\x01\x00\x00' + bytes(28)) is None, 'no rules link: nothing sent, no exception')
        check(thf.on_client(FakeBridge(148, (0, 0, 0)), 473, b'\x01') is None, 'short 473 ignored')
    finally:
        os.environ.pop(thf.SWITCH, None)
        if saved is not None:
            os.environ[thf.SWITCH] = saved
    print('%s e27_treasure_hunt %d/%d' % ('PASS' if N[0] == N[1] else 'FAIL', N[1], N[0]))
    return 0 if N[0] == N[1] else 1


if __name__ == '__main__':
    sys.exit(main())
