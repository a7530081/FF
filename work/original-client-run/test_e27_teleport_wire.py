"""Offline replay checks for e27_teleport_wire.py (E27 wire-teleport lane). No client, no sockets, no server.
Run: python -I -B -X utf8 test_e27_teleport_wire.py
Packets are built from the layouts in docs/original-client-travel-packets.md (CT 202 / CT 204 / 473 / ACS 203) and
docs/original-client-event-packets.md (766 Talk, 710 EventReturn); the aethernet values are the e14-t3 / e14-b2 observations (section 8).
The rules host is a stub: these checks prove the front's packet building and decisions, not client acceptance."""
import os
import re
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import travel_packets as tp  # noqa: E402
import e27_teleport_wire as w  # noqa: E402

ROWS = w.load_aetherytes()
CS = os.path.join(HERE, '..', '..', 'src', 'Reimagined.OriginalFront', 'E27', 'TeleportWire.cs')


def acs(step):
    cat, p1, p2, p3 = struct.unpack_from('<HxxIII', step.payload, 0)
    return step.name, step.opcode, len(step.payload), cat, p1, p2, p3


class Stub:
    """Rules stub: answers by a table (op -> result) and records requests."""
    def __init__(self, **answers):
        self.answers, self.seen = answers, []

    def __call__(self, m):
        self.seen.append(m)
        return dict(self.answers.get(m['op'], dict(accepted=True, code=0)), op=m['op'])


class Switch(unittest.TestCase):
    def test_default_off(self):
        old = os.environ.pop(w.SWITCH, None)
        try:
            self.assertFalse(w.on())
            os.environ[w.SWITCH] = '1'
            self.assertTrue(w.on())
        finally:
            os.environ.pop(w.SWITCH, None)
            if old is not None:
                os.environ[w.SWITCH] = old

    def test_switch_and_codes_match_the_host_file(self):
        if not os.path.exists(CS):
            self.skipTest('TeleportWire.cs not in this tree')
        with open(CS, encoding='utf-8') as f:
            src = f.read()
        self.assertIn('Switch = "%s"' % w.SWITCH, src)
        self.assertIn('WrongSource = "%s"' % w.WRONG_SOURCE, src)
        m = re.search(r'ClientReplyCodes = new HashSet<int> \{([^}]*)\}', src)
        self.assertEqual(sorted(int(x) for x in m.group(1).split(',')), sorted(w.CLIENT_REPLY_CODES))


class Teleport(unittest.TestCase):
    def test_ct202_query_and_ack(self):
        stub = Stub()
        out = w.replay([(tp.C_CLIENT_TRIGGER, tp.encode_client_trigger(202, 9, 0, 0))], stub, ROWS)
        self.assertEqual(stub.seen[0]['op'], 'teleport-query')
        self.assertEqual(stub.seen[0]['aetheryte'], 9)
        sends = [d for k, d in out if k == 'send']
        self.assertEqual(acs(sends[0]), ('ActorControlSelf', 522, 32, 203, 0, 9, 0))

    def test_refusal_codes_are_clamped(self):
        for code, sent in ((5, 5), (2, 2), (6, 6), (4, 4), (0, 4), (3, 4), (1661, 4)):
            stub = Stub(**{'teleport-query': dict(accepted=False, code=code)})
            out = w.replay([(tp.C_CLIENT_TRIGGER, tp.encode_client_trigger(202, 9, 0, 0))], stub, ROWS)
            self.assertEqual(acs([d for k, d in out if k == 'send'][0])[4], sent, code)

    def test_cast_and_cancel(self):
        stub = Stub()
        w.replay([(tp.C_ACTION_REQUEST, w.encode_action_request(1, 5, seq=7)), (tp.C_CLIENT_TRIGGER, tp.encode_client_trigger(204))], stub, ROWS)
        self.assertEqual([m['op'] for m in stub.seen], ['teleport-commit', 'teleport-cancel'])
        self.assertEqual(stub.seen[0]['seq'], 7)

    def test_return_action(self):
        stub = Stub()
        w.replay([(tp.C_ACTION_REQUEST, w.encode_action_request(1, 6))], stub, ROWS)
        self.assertEqual(stub.seen[0]['op'], 'return')


class Aethernet(unittest.TestCase):
    TALK = (766, w.encode_talk(0x1003f9ac0, 0x50022))     # e14-t3: shard 咒術士行會前 (34), target 0x1003f9ac0

    def test_handler_rule(self):
        self.assertEqual(w.handler_aetheryte(0x50022), 34)
        self.assertIsNone(w.handler_aetheryte(0x1f000b))
        self.assertEqual(ROWS[34]['name'], '咒術士行會前')
        self.assertEqual(ROWS[34]['territory'], 130)

    def test_menu_4_9_in_uldah(self):
        stub = Stub()
        out = w.replay([self.TALK, (710, w.encode_return(0x50022, 0, [4, 9]))], stub, ROWS, attuned={34, 9}, territory=130)
        kinds = [k for k, _ in out]
        self.assertLess(kinds.index('finish'), kinds.index('rules'))           # finish first, then warp
        self.assertEqual(stub.seen, [{'type': 'travel-op', 'ctx': 0, 'op': 'aethernet', 'from': 34, 'to': 9}])
        self.assertIn(('note', 'precheck True None'), out)
        self.assertFalse([d for k, d in out if k == 'send'])

    def test_wrong_source_territory(self):
        stub = Stub(aethernet=dict(accepted=False, code=4, reason=w.WRONG_SOURCE))
        out = w.replay([self.TALK, (710, w.encode_return(0x50022, 0, [4, 9]))], stub, ROWS, attuned={34, 9}, territory=140)
        self.assertIn(('note', 'precheck False %s' % w.WRONG_SOURCE), out)
        self.assertEqual(acs([d for k, d in out if k == 'send'][0])[3:6], (203, 4, 9))

    def test_not_attuned_34_35(self):     # e14-b2: 34 -> 35 refused not-attuned by the rules
        ok, why = w.aethernet_precheck(ROWS, {34, 9}, 130, 34, 35)
        self.assertEqual((ok, why), (False, 'not-attuned'))

    def test_wrong_source_answered_before_rules_checks(self):     # H3 runs before the rules: 34 (territory 130) used in 140, 35 not attuned
        ok, why = w.aethernet_precheck(ROWS, {34, 9}, 140, 34, 35)
        self.assertEqual((ok, why), (False, w.WRONG_SOURCE))

    def test_menu_closed_or_zero(self):
        for params in ([4, 0], []):
            stub = Stub()
            out = w.replay([self.TALK, (710, w.encode_return(0x50022, 0, params))], stub, ROWS, attuned={34, 9}, territory=130)
            self.assertFalse(stub.seen, params)
            self.assertIn('finish', [k for k, _ in out])

    def test_every_grouped_row_passes_in_its_own_territory(self):
        allset = set(ROWS)
        for rid, r in ROWS.items():
            if not r.get('aethernetGroup'):
                continue
            peers = [p for p, q in ROWS.items() if q.get('aethernetGroup') == r['aethernetGroup'] and p != rid and q.get('arrival')]
            for p in peers:
                ok, why = w.aethernet_precheck(ROWS, allset, r['territory'], rid, p)
                self.assertNotEqual(why, w.WRONG_SOURCE, (rid, p))

    def test_note(self):
        class T: territory = 130
        class M: attuned = {34, 9}
        class F: table, mirror = T, M
        self.assertEqual(w.aethernet_note(F, 34, 9, ROWS), 'E27 aethernet 34 -> 9 in territory 130: front predicts accept')


if __name__ == '__main__':
    unittest.main(verbosity=1)
