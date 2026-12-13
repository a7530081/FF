"""Offline replay test of the E27 wire-repair-materia front (e27_repair_materia_front.py). No socket, no client, no server.

Drives the entry points with packets that docs/original-client-event-packets.md (Talk 766) and docs/original-client-inventory-packets.md
(355 InventoryModify, 119 ClientTrigger, 835 UpdateInventorySlot) describe. Item ids, fees and gil are FAKE shape values. The host answer is
GOLDEN, the exact text RepairMateriaChecks.Golden (src/Reimagined.OriginalFront/E27/RepairMateriaChecks.cs) asserts the C# host produces.
Run: python -I -B -X utf8 e27_repair_materia_test.py  (named e27_* so the test_*.py suite glob does not pick it up before registration)
"""
import glob
import json
import os
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import e27_repair_materia_front as F  # noqa: E402
import inventory_packets as ip  # noqa: E402

ON, OFF = {'OF_REPAIR': '1'}, {}
GOLDEN = ('{"type":"e27-repair-result","ctx":268435458,"key":"k1","mode":"npc","accepted":true,"reason":null,'
          '"changed":[{"c":1000,"s":0,"item":999001,"qty":1,"hq":false,"cond":30000,"primary":false},'
          '{"c":2000,"s":0,"item":1,"qty":450,"hq":false,"cond":30000,"primary":false}],"equippedChanged":false,"gil":450}')
REFUSED = {'type': 'e27-repair-result', 'ctx': 1, 'key': 'x', 'mode': 'npc', 'accepted': False, 'reason': 'fee-open',
           'changed': [], 'equippedChanged': False, 'gil': None}
CS_CHECKS = os.path.normpath(os.path.join(HERE, '..', '..', 'src', 'Reimagined.OriginalFront', 'E27', 'RepairMateriaChecks.cs'))
NPCS = os.path.normpath(os.path.join(HERE, '..', '..', 'data', 'original-client', 'npcs'))


def talk(target, handler):
    return struct.pack('<QII', target, handler, 0)          # 766, 16 B


def modify(ctx, kind, sc, ss, item):
    return struct.pack('<IIIIHHIIIIHHII', ctx, kind, 0, sc, ss, 0, 1, item, 0, 9999, 0xFFFF, 0, 0, 0)


class Bridge:
    def __init__(self):
        self.sent, self.ipc, self.logs = [], [], []
        self.link = self
        self.inv_mirror = None

    def send(self, **m):
        self.sent.append(m)

    def L(self, t):
        self.logs.append(t)

    def _inv_send(self, seq):
        self.ipc.extend(seq)


class T(unittest.TestCase):
    def setUp(self):
        self.env = dict(os.environ)

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self.env)

    def test_switch_default_off(self):
        os.environ.pop('OF_REPAIR', None)
        self.assertFalse(F.on())
        for value in ('true', '0', 'yes', ' 1', '1 ', ''):
            self.assertFalse(F.on({'OF_REPAIR': value}))
            self.assertIsNone(F.npc_message(766, talk(1, 720915), {'OF_REPAIR': value}))
        b = Bridge()
        F.on_client(b, 766, talk(0x1_0000_0001, 720915))
        self.assertEqual(b.sent, [])
        self.assertFalse(F.on_rules(b, json.loads(GOLDEN)))
        self.assertEqual(b.ipc, [])
        self.assertIsNone(F.npc_message(766, talk(1, 720915), OFF))

    def test_handler_ids(self):
        self.assertEqual(720915, (F.CUSTOM_TALK_TYPE << 16) | 19)
        for h in list(F.REPAIR_HANDLERS) + list(F.MATERIA_HANDLERS):
            self.assertEqual(h >> 16, F.CUSTOM_TALK_TYPE)
        self.assertEqual(F.classify(0x1F000B), None)       # SwitchTalk (雅雅凱, event_packets) is no repair NPC

    def test_handlers_match_npc_data(self):
        files = [f for f in glob.glob(os.path.join(NPCS, '*.json')) if not f.endswith('index.json')]
        if not files:
            self.skipTest('data/original-client/npcs not present next to this tree')
        found = {}
        for f in files:
            with open(f, encoding='utf-8') as fh:
                text = fh.read()
            for h, label in list(F.REPAIR_HANDLERS.items()) + list(F.MATERIA_HANDLERS.items()):
                if '"handlerId":%d,"evidence":"client-sheet","label":"%s"' % (h, label) in text:
                    found[h] = found.get(h, 0) + 1
            self.assertNotIn('NpcRepair', text.replace('CmnDefNpcRepair_00019', ''), f)   # no other repair handler
        self.assertEqual(set(found), set(F.REPAIR_HANDLERS) | set(F.MATERIA_HANDLERS))

    def test_talk_is_observe_only(self):
        os.environ['OF_REPAIR'] = '1'
        b = Bridge()
        F.on_client(b, 766, talk(0x1_0000_0001, 720915))
        self.assertEqual(b.sent, [{'type': 'e27-repair-npc', 'handler': 720915, 'target': 0x1_0000_0001}])
        self.assertEqual(b.ipc, [])                        # never answers the client
        F.on_client(b, 766, talk(5, 721253))               # materia NPC: nothing for the host yet
        F.on_client(b, 766, talk(5, 0x1F000B))
        F.on_client(b, 766, b'\x00' * 4)                   # short payload: ignored, no exception
        self.assertEqual(len(b.sent), 1)

    def test_requests_stay_open(self):
        os.environ['OF_REPAIR'] = '1'
        for kind in (0x170, 0x171, 0x16b):
            self.assertIsNone(F.request_message(355, modify(0x10000002, kind, 1000, 0, 999001)))
        self.assertIsNone(F.request_message(119, struct.pack('<5I', 449, 0, 355, 0, 0) + bytes(12)))
        self.assertEqual(F.REQUEST_DECODERS, {})
        # a decoder registered in a private table (as an integrator would after a capture) is used, and only under the switch
        table = {}
        F.register_decoder(355, lambda p: {'type': 'e27-repair', 'ctx': ip.decode_item_operation(p)['ctx'], 'mode': 'npc',
                                           'targets': [{'c': 1000, 's': 0, 'item': 999001}]}, table)
        m = F.request_message(355, modify(0x10000002, 0x170, 1000, 0, 999001), table=table)
        self.assertEqual(m['key'], 'ctx:268435458')
        self.assertIsNone(F.request_message(355, modify(0x10000002, 0x170, 1000, 0, 999001), env=OFF, table=table))

    def test_accepted_result_writes_condition_and_gil(self):
        os.environ['OF_REPAIR'] = '1'
        import inventory_flow as flow
        b = Bridge()
        b.inv_mirror = flow.InventoryMirror({'gil': 500, 'slots': [{'c': 1000, 's': 0, 'item': 999001, 'qty': 1, 'hq': False, 'cond': 12000}]})
        self.assertTrue(F.on_rules(b, json.loads(GOLDEN)))
        self.assertEqual([n for n, _, _ in b.ipc], ['UpdateInventorySlot', 'UpdateInventorySlot'])
        (_, op1, p1), (_, op2, p2) = b.ipc
        self.assertEqual((op1, op2), (835, 835))
        self.assertEqual(len(p1), 64)
        self.assertEqual(struct.unpack_from('<HHII', p1, 8), (1000, 0, 1, 999001))
        self.assertEqual(struct.unpack_from('<H', p1, 0x22)[0], 30000)          # condition 100 %
        self.assertEqual(struct.unpack_from('<HHII', p2, 8), (2000, 0, 450, 1))  # gil slot
        self.assertEqual(b.inv_mirror.gil, 450)
        self.assertEqual(b.inv_mirror.slots[(1000, 0)]['cond'], 30000)

    def test_refused_result_sends_nothing(self):
        os.environ['OF_REPAIR'] = '1'
        import inventory_flow as flow
        b = Bridge()
        b.inv_mirror = flow.InventoryMirror({'gil': 500, 'slots': [{'c': 1000, 's': 0, 'item': 999001, 'qty': 1, 'cond': 12000}]})
        self.assertTrue(F.on_rules(b, REFUSED))
        self.assertEqual(b.ipc, [])
        self.assertEqual((b.inv_mirror.gil, b.inv_mirror.slots[(1000, 0)]['cond']), (500, 12000))
        self.assertFalse(F.on_rules(b, {'type': 'inv-loot'}))

    def test_resend_refusal_sends_nothing(self):
        os.environ['OF_REPAIR'] = '1'
        b = Bridge()
        F.on_rules(b, json.loads(GOLDEN))
        F.on_rules(b, dict(json.loads(GOLDEN), accepted=False, reason='already-applied', changed=[], gil=None))   # the host's answer to a resend
        self.assertEqual(len(b.ipc), 2)      # only the first (accepted) answer wrote slots; no stale values are resent

    def test_keyless_request_is_left_to_the_host(self):
        os.environ['OF_REPAIR'] = '1'
        table = {}
        F.register_decoder(355, lambda p: {'type': 'e27-repair', 'ctx': 0, 'mode': 'npc', 'targets': []}, table)
        self.assertNotIn('key', F.request_message(355, bytes(48), table=table))

    def test_golden_matches_csharp_checks(self):
        if not os.path.exists(CS_CHECKS):
            self.skipTest('src/Reimagined.OriginalFront/E27 not next to this tree')
        with open(CS_CHECKS, encoding='utf-8') as fh:
            text = fh.read()
        start = text.index('public const string Golden = ')
        body = text[start:text.index(';', start)]
        import re
        cs = ''.join(re.findall(r'"((?:[^"\\]|\\.)*)"', body)).replace('\\"', '"')
        self.assertEqual(json.loads(cs), json.loads(GOLDEN))


if __name__ == '__main__':
    unittest.main()
