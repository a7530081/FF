"""Engineering checks for travel_packets.py (static; no client, no sockets).
Run: work/original-client-study/venv/Scripts/python.exe -I -B work/original-client-run/test_travel_packets.py"""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import travel_packets as tp  # noqa: E402


class Sizes(unittest.TestCase):
    def test_server_sizes(self):
        self.assertEqual(len(tp.p_mount(55)), 16)
        self.assertEqual(len(tp.p_location_discovered(13)), 8)
        self.assertEqual(len(tp.p_discovery_maps()), 512)
        self.assertEqual(len(tp.p_weather_change(1)), 8)
        self.assertEqual(len(tp.p_prepare_zoning(141)), 16)
        self.assertEqual(len(tp.p_init_zone(141, 1, (0, 0, 0))), 112)
        self.assertEqual(len(tp.p_actor_control(930)), 24)
        self.assertEqual(len(tp.acs_teleport_reply(0, 9)), 32)
        self.assertEqual(len(tp.p_social_list_reply({'type': 2, 'seq': 7})), 1136)
        self.assertEqual(len(tp.p_blacklist_reply(3)), 968)
        self.assertEqual(len(tp.p_linkshells_reply()), 448)
        self.assertEqual(len(tp.p_search_info_reply()), 216)
        self.assertEqual(len(tp.p_free_company_reply()), 80)
        self.assertEqual(len(tp.effect_entry_mount(55)), 8)

    def test_wire_size_table(self):
        for op, fn in ((tp.S_MOUNT, lambda: tp.p_mount(1)), (tp.S_LOCATION_DISCOVERED, lambda: tp.p_location_discovered(1)),
                       (tp.S_WEATHER_CHANGE, lambda: tp.p_weather_change(1)),
                       (tp.S_PREPARE_ZONING, lambda: tp.p_prepare_zoning(1)),
                       (tp.S_ACTOR_CONTROL_SELF, lambda: tp.acs_zone_in())):
            self.assertEqual(len(fn()), tp.WIRE_SIZE[op])


OPCODES_JSON = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'original-client',
                            'opcodes-tc-7.3.json')


@unittest.skipUnless(os.path.exists(OPCODES_JSON), 'opcode table missing')
class OpcodeTable(unittest.TestCase):
    """Independent check against the exe-derived opcode table (data/original-client/opcodes-tc-7.3.json)."""
    @classmethod
    def setUpClass(cls):
        import json
        with open(OPCODES_JSON, encoding='utf-8') as f:
            d = json.load(f)
        cls.s = {e['opcode']: e for e in d['server_zone']}
        cls.c = {}
        for e in d['client_zone']:
            cls.c.setdefault(e['opcode'], e)

    def test_server_present_and_sized(self):
        expect = {tp.S_MOUNT: (403, 16), tp.S_LOCATION_DISCOVERED: (438, None), tp.S_DISCOVERY_MAPS: (439, None),
                  tp.S_WEATHER_CHANGE: (436, 8), tp.S_PREPARE_ZONING: (590, 16), tp.S_INIT_ZONE: (284, 112),
                  tp.S_ACTOR_CONTROL: (227, 24), tp.S_ACTOR_CONTROL_SELF: (228, 32)}
        for op, (slot, size) in expect.items():
            e = self.s[op]
            self.assertEqual(e['vtable_slot'], slot, op)
            if size is not None:
                self.assertEqual(e['recorded_payload_size'], size, op)
                self.assertEqual(tp.WIRE_SIZE[op], size, op)
        for op in (tp.S_SOCIAL_LIST, tp.S_BLACKLIST, tp.S_LINKSHELLS, tp.S_UPDATE_SEARCH_INFO, tp.S_FREE_COMPANY_INFO):
            self.assertIn(op, self.s)
        self.assertFalse(self.s[tp.S_MOUNT]['obfuscated'])

    def test_client_sizes(self):
        for op, size in ((tp.C_CLIENT_TRIGGER, 32), (tp.C_ACTION_REQUEST, 32), (tp.C_NEW_DISCOVERY, 16),
                         (tp.C_ZONE_JUMP, 24), (tp.C_MOVE_STATE, 8), (tp.C_SOCIAL_LIST, 16), (tp.C_BLACKLIST, 8),
                         (tp.C_LINKSHELLS, 8), (tp.C_SEARCH_INFO, 8), (tp.C_FREE_COMPANY, 8)):
            self.assertEqual(self.c[op]['payload_size'], size, op)


class Client(unittest.TestCase):
    def test_479_live_vector(self):
        # logged by the owner-session bridge: op=479 hex=5d861f00d94ead42e17a0e41dbf9a1c1
        d = tp.decode_new_discovery(bytes.fromhex('5d861f00d94ead42e17a0e41dbf9a1c1'))
        self.assertEqual(d['layout_id'], 0x1f865d)
        self.assertAlmostEqual(d['pos'][0], 86.65, places=2)
        self.assertAlmostEqual(d['pos'][1], 8.905, places=2)
        self.assertAlmostEqual(d['pos'][2], -20.25, places=2)

    def test_473_live_vector(self):
        # logged 473: exec 0, type 1, action 0x90, seq 0x47, target 0x4000002b
        h = '00010000900000004700630c630c00002b000040000000000000000000000000'
        d = tp.decode_action_request(bytes.fromhex(h))
        self.assertEqual((d['exec'], d['type'], d['id'], d['seq'], d['target']), (0, 1, 0x90, 0x47, 0x4000002b))
        self.assertIsNone(tp.classify_action_request(d))

    def test_classify(self):
        mk = lambda typ, aid: tp.decode_action_request(struct.pack('<BBxxIHHHxxQI4x', 0, typ, aid, 1, 0, 0, 0, 0))
        self.assertEqual(tp.classify_action_request(mk(13, 55)), 'mount')
        self.assertEqual(tp.classify_action_request(mk(1, 3)), 'sprint')
        self.assertEqual(tp.classify_action_request(mk(1, 5)), 'teleport')
        self.assertEqual(tp.classify_action_request(mk(1, 6)), 'return')

    def test_client_trigger(self):
        p = tp.encode_client_trigger(tp.CT_TELEPORT_QUERY, 9, 1, 0)
        self.assertEqual(len(p), 32)
        self.assertEqual(tp.decode_teleport_query(p), {'aetheryte': 9, 'use_ticket': 1, 'sub_index': 0})
        d = tp.decode_dismount(tp.encode_client_trigger(tp.CT_DISMOUNT, 0x17, 0))
        self.assertEqual(d, {'seq': 0x17, 'arg': 0})
        with self.assertRaises(ValueError):
            tp.decode_dismount(p)
        # logged CT 201 sample: c9000000 81000000 01000000 ...
        z = tp.decode_client_trigger(bytes.fromhex('c900000081000000010000000000000000000000a80000000000000000000000'))
        self.assertEqual((z['cmd'], z['p1'], z['p2']), (201, 0x81, 1))

    def test_zone_jump(self):
        p = struct.pack('<Ifffi4x', 0x1234, 1.0, 2.0, 3.0, -1)
        self.assertEqual(len(p), 24)
        d = tp.decode_zone_jump(p)
        self.assertEqual((d['exit_id'], d['pos'], d['extra']), (0x1234, (1.0, 2.0, 3.0), -1))

    def test_social_list(self):
        req = tp.decode_social_list_request(struct.pack('<QHBBB3x', 0, 0, 2, 9, 0))
        r = tp.p_social_list_reply(req)
        self.assertEqual((r[0xc], r[0xd], r[0xe]), (2, 9, 0))


class Server(unittest.TestCase):
    def test_mount_round_trip(self):
        self.assertEqual(tp.decode_mount(tp.p_mount(55, 1, 0, 1, 2, 3)),
                         {'mount': 55, 'arg2': 1, 'stain': 0, 'top': 1, 'body': 2, 'legs': 3})

    def test_prepare_zoning_round_trip(self):
        d = tp.decode_prepare_zoning(tp.p_prepare_zoning(141, tp.WARP_NORMAL, fade_delay=1, flags=8))
        self.assertEqual((d['territory'], d['warp_type'], d['fade_delay'], d['flags']), (141, 1, 1, 8))

    def test_location_discovered(self):
        self.assertEqual(tp.p_location_discovered(13), bytes([0xa2, 0, 0, 0, 13, 0, 0, 0]))

    def test_init_zone_fields(self):
        b = tp.p_init_zone(141, 2, (1.0, 2.0, 3.0), pop_range=77, flags=tp.INITZONE_LOGIN)
        self.assertEqual(struct.unpack_from('<H', b, 2)[0], 141)
        self.assertEqual(struct.unpack_from('<I', b, 0xc)[0], 77)
        self.assertEqual(b[0x10], 2)
        self.assertEqual(struct.unpack_from('<fff', b, 0x50), (1.0, 2.0, 3.0))

    def test_acs_args(self):
        c, p1, p2, p3 = struct.unpack_from('<HxxIII', tp.acs_mount_unlock(38, 55), 0)
        self.assertEqual((c, p1, p2, p3), (903, 38, 1, 55))
        with self.assertRaises(ValueError):
            tp.acs_mount_unlock(-1, 2)
        with self.assertRaises(ValueError):
            tp.acs_aetheryte_unlock(240)
        self.assertEqual(struct.unpack_from('<HxxII', tp.acs_dismount_reply(0x117, 0), 0), (915, 0x17, 0))

    def test_eorzea_time(self):
        self.assertEqual(tp.eorzea_time(0), (0, 0))
        self.assertEqual(tp.eorzea_time(175), (1, 0))


class PlayerSetup(unittest.TestCase):
    def test_fields_do_not_overlap(self):
        fields = [(tp.PS_HOME_AETHERYTE, 2), (tp.PS_FAVOURITE_COUNT, 1), (tp.PS_MOUNT_BITS, tp.PS_MOUNT_BITS_LEN),
                  (tp.PS_NAME, 32), (tp.PS_AETHERYTE_UNLOCK, 92), (tp.PS_AETHERYTE_ATTUNE, tp.PS_AETHERYTE_ATTUNE_LEN),
                  (tp.PS_FAVOURITES, 8), (tp.PS_FREE_AETHERYTES[0], 2), (tp.PS_FREE_AETHERYTES[1], 2),
                  (tp.PS_DISCOVERY16, 320), (tp.PS_DISCOVERY32, 188), (tp.PS_MINION_BITS, tp.PS_MINION_BITS_LEN),
                  (tp.PS_FLAG_866, 1)]
        fields.sort()
        for (a, al), (b, _) in zip(fields, fields[1:]):
            self.assertLessEqual(a + al, b, 'overlap at 0x%x / 0x%x' % (a, b))
        self.assertLessEqual(fields[-1][0] + fields[-1][1], tp.PLAYER_SETUP_SIZE)
        self.assertEqual(tp.PS_DISCOVERY32 + 188, tp.PS_DISCOVERY_END)

    def test_patches(self):
        b = bytearray(tp.PLAYER_SETUP_SIZE)
        tp.ps_set_mount(b, 38)
        self.assertTrue(tp.ps_mount_unlocked(b, 38))
        self.assertEqual(b[tp.PS_MOUNT_BITS + 4], 0x40)       # 38 = byte 4, bit 6, LSB-first
        tp.ps_set_attuned(b, 9)
        self.assertEqual(b[tp.PS_AETHERYTE_ATTUNE + 1], 0x02)
        self.assertTrue(tp.ps_attuned(b, 9) and not tp.ps_attuned(b, 8))
        tp.ps_set_minion(b, 1)
        self.assertEqual(b[tp.PS_MINION_BITS], 0x02)
        tp.ps_set_home(b, 9)
        tp.ps_set_favourites(b, [2, 8])
        self.assertEqual(b[tp.PS_FAVOURITE_COUNT], 2)
        self.assertEqual(struct.unpack_from('<4H', b, tp.PS_FAVOURITES), (2, 8, 0, 0))
        tp.ps_discover_all(b)
        self.assertEqual(b[tp.PS_DISCOVERY_END - 1], 0xFF)
        self.assertEqual(b[tp.PS_DISCOVERY_END], 0)
        self.assertEqual(b[tp.PS_NAME], 0)
        with self.assertRaises(ValueError):
            tp.ps_set_mount(b, tp.MOUNT_ORDER_MAX + 1)


if __name__ == '__main__':
    unittest.main(verbosity=1)
