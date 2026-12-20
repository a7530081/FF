"""Offline replay of the login -> duty list -> quest refresh handshake. No sockets."""
import json
import os
from pathlib import Path
import struct
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import duty_test_kit as kit
import bridge_front as bf
import duty_wire as dw
import zone_c as zc


def reply(ctx, *cfcs):
    return dict(type='duty-result', op='list', action='state', ctx=ctx, accepted=True,
                unlocked=[dict(cfc=c) for c in cfcs])


class FinderLogin(unittest.TestCase):
    def setUp(self):
        scope = patch.dict(os.environ, dict(OF_DUTY='1', OF_DUTY_WIRE='spawnid,acs-late,finder',
                                           OF_FLIGHT='0', OF_WEATHER='0', OF_MOUNT_LIST='0'), clear=True)
        scope.start()
        self.addCleanup(scope.stop)
        self.b = kit.bridge(130)
        self.link = bf.Link(54996, log=self.b.L)
        self.link.entered = dict(characterId='A')
        self.b.link = self.link
        self.sent = []
        self.link.send = lambda **msg: self.sent.append(msg)

    def test_real_mapping_and_separate_flags(self):
        rows = dw.content_rows(reply(0, 4, 4, 56))
        self.assertEqual(rows, {4, 20001})
        data = bytes([0x40]) * 2848
        expected = bytearray(data)
        expected[0xa97] |= 8
        expected[0xab3] |= 1
        self.assertEqual(dw.content_setup(data, rows), bytes(expected))
        self.assertEqual(dw.content_slot(86), (0xaa1, 32))
        self.assertEqual(dw.content_slot(20082), (0xabd, 2))
        self.assertEqual(dw.content_slot(10001), (0xaa9, 1))
        self.assertEqual(dw.content_slot(30001), (0xa7b, 1))
        self.assertEqual(dw.content_slot(40024), (0xac3, 128))
        self.assertEqual(dw.content_slot(50006), (0xac4, 32))
        for value in (0, 104, 15001, 35001, 40025, 40044, 50007, -1, True, '4', None):
            self.assertIsNone(dw.content_slot(value))
        with self.assertRaises(ValueError):
            dw.content_setup(bytes(32), rows)

    def test_bad_list_never_changes_state(self):
        for bad in (dict(accepted=False), dict(op='register'), dict(action='enter'), dict(unlocked=None),
                    dict(unlocked=[dict(cfc=4), {}]), dict(unlocked=[dict(cfc=999999)]),
                    dict(unlocked=[dict(cfc=True)]), dict(unlocked=['4'])):
            self.assertIsNone(dw.content_rows({**reply(1, 4), **bad}))
        self.assertEqual(dw.content_rows(reply(1)), set())
        self.assertFalse(self.link._route_content(reply(0, 4)))
        self.assertFalse(self.link._route_content(reply(0x4446, 4)))

    def burst(self, *ids):
        z = self.b.c
        z.stage = 'init_sent'
        z.a = SimpleNamespace(bridge=1, skip={'Initialize2','ContainerInfo','UpdateClassInfo','PlayerStats','PrepareZoning'},
                              territory=130, weather=1, initzone_flags=0, finish_opcodes=set(), spawn_timeout=0)
        z.zs.chara.update(actor_id=self.b.player, race=1, tribe=1, gender=0, level=18)
        z.zs.opcode = lambda n: None
        z.e3, z.L = self.b, self.b.L
        self.b.before_burst = self.b.after_initzone = lambda: None
        z.sent.clear()
        def send(**msg):
            self.sent.append(msg)
            self.assertEqual((msg['type'], msg['op']), ('duty-op', 'list'))
            self.link._route_content(reply(msg['ctx'], *ids))
        self.link.send = send
        with patch.object(bf, 'LINK', self.link):
            zc.ZoneConn.burst_a(z, 'replay')
        return next(p for k, _, p in z.sent if k == 'PlayerSetup')

    def test_login_changes_only_sastasha_bit(self):
        unlocked = self.burst(4)
        self.assertEqual(len(self.sent), 1)
        self.link.entered = dict(characterId='B')
        locked = self.burst()
        self.assertEqual(locked, zc.p_player_setup(self.b.c.zs.chara))
        self.assertEqual([(n,a^b) for n,(a,b) in enumerate(zip(unlocked,locked)) if a!=b], [(0xa97,8)])
        self.assertFalse(self.b._content_rows)
        os.environ['OF_DUTY_WIRE'] = 'finder-log'
        self.assertEqual(self.burst(4), locked)
        self.assertEqual(len(self.sent), 2)

    def test_refresh_timeout_reorder_repeat_and_replacement(self):
        b, link = self.b, self.link
        self.assertIsNone(link.request_content(b, timeout=0))
        expired = self.sent[-1]['ctx']
        link.conn = b
        b.in_world, b.zoning = True, False
        b._refresh_content()
        old = self.sent[-1]['ctx']
        b._refresh_content()
        live = self.sent[-1]['ctx']
        for ctx in (old, expired):
            self.assertTrue(link._route_content(reply(ctx, 56)))
        self.assertFalse(b.c.sent)
        link._route_content(reply(live, 4))
        link._route_content(reply(live, 4))
        self.assertEqual(len(b.c.sent), 1)
        self.assertEqual(b.c.sent[0][0], 'ActorControlSelf')
        self.assertEqual(struct.unpack_from('<HxxII', b.c.sent[0][2]), (131, 4, 1))
        for rs in ([4], [False], []):
            b._refresh_content()
            link._route_content(reply(self.sent[-1]['ctx'], *rs))
        self.assertEqual(len(b.c.sent), 2)
        self.assertEqual(struct.unpack_from('<HxxII', b.c.sent[-1][2]), (131, 4, 0))
        b._refresh_content()
        link.entered = dict(characterId='B')
        link._route_content(reply(self.sent[-1]['ctx'], 4))
        self.assertEqual(len(b.c.sent), 2)
        self.assertFalse(b._content_rows)

    def test_reader_handles_fragmented_response_without_zone(self):
        def send(**m):
            data = json.dumps(reply(m['ctx'], 4)).encode() + b'\n'
            packets = iter([data[:7], data[7:]])
            def recv(_):
                try:
                    return next(packets)
                except StopIteration:
                    raise EOFError
            self.link.s = SimpleNamespace(recv=recv)
            # Pause at the next read without closing the link.
            with self.assertRaises(EOFError):
                self.link._reader()
        self.link.send = send
        self.assertEqual(self.link.request_content(self.b, timeout=0), {4})


if __name__ == '__main__':
    unittest.main()
