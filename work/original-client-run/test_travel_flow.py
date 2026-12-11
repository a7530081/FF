"""Engineering checks for travel_flow.py (static; no client, no sockets). Run: python -B test_travel_flow.py
The live tree's travel_packets.py is imported (this file may sit in a lane copy); data is read from the lane's changed/data when present."""
import os
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
for cand in (HERE, os.path.join(HERE, '..', '..', '..', '..', '..', 'work', 'original-client-run')):
    if os.path.exists(os.path.join(cand, 'travel_packets.py')):
        sys.path.insert(0, cand); break
sys.path.insert(0, HERE)
import travel_packets as tp  # noqa: E402
import travel_flow as tf  # noqa: E402

DATA = None
for cand in (os.path.join(HERE, '..', '..', 'data', 'original-client', 'travel'), os.path.join(HERE, '..', '..', '..', 'changed', 'data', 'original-client', 'travel')):
    if os.path.exists(os.path.join(cand, 'territories.json')):
        DATA = cand; break


def ZONE_C_PREPARE(territory):   # zone_c.p_prepare_zoning reproduced (struct '<IHHBBBBBBH', args 0, territory, 0, 0, 0, 1, 1, 1, 8, 0)
    return struct.pack('<IHHBBBBBBH', 0, territory, 0, 0, 0, 1, 1, 1, 8, 0)


class ZoneChange(unittest.TestCase):
    def test_prepare_bytes_equal_the_login_prepare_of_zone_c(self):
        s = tf.zone_change_steps(141, (1.0, 2.0, 3.0))
        self.assertEqual(s[0].payload, ZONE_C_PREPARE(141))
        self.assertEqual((s[0].name, s[0].opcode), ('PrepareZoning', 474))

    def test_init_zone_carries_territory_weather_pop_range_pos_and_no_login_flag(self):
        s = tf.zone_change_steps(141, (1.5, 2.5, 3.5), weather=7, pop_range=3693863)
        p = s[1].payload
        self.assertEqual(len(p), 112)
        self.assertEqual(struct.unpack_from('<H', p, 2)[0], 141)
        self.assertEqual(p[0x10], 7)
        self.assertEqual(struct.unpack_from('<I', p, 0x0c)[0], 3693863)
        self.assertEqual(struct.unpack_from('<H', p, 0x12)[0], 0, 'login flag 0x0002 must not be set on a zone change')
        self.assertEqual(struct.unpack_from('<fff', p, 0x50), (1.5, 2.5, 3.5))

    def test_patch_init_zone_keeps_other_bytes_of_the_live_builder(self):
        base = bytearray(112); base[0x15] = 0; struct.pack_into('<H', base, 2, 130); base[0x30] = 0xAB
        p = tf.patch_init_zone(bytes(base), 77, 0, 3)
        self.assertEqual(p[0x30], 0xAB); self.assertEqual(struct.unpack_from('<I', p, 0x0c)[0], 77); self.assertEqual(p[0x10], 3)
        with self.assertRaises(ValueError):
            tf.patch_init_zone(b'x' * 10)

    def test_after_finish_zone_in_vfx_only_for_teleport_and_discovery_for_known_map(self):
        z = tf.after_finish_steps('zone-line', 140, {140: 20})
        self.assertEqual(tp.decode_client_trigger(b'\0' * 32)['cmd'], 0)
        self.assertEqual(struct.unpack_from('<H', z[0].payload, 0)[0], tp.ACS_ZONE_IN)
        self.assertEqual(struct.unpack_from('<I', z[0].payload, 4 + 12)[0], 0, 'p4 vfx 0 on a zone line')
        t = tf.after_finish_steps('teleport', 140, {140: 20}, weather=3)
        self.assertEqual(struct.unpack_from('<I', t[0].payload, 4 + 12)[0], tf.VFX_TELEPORT_ARRIVAL)
        self.assertEqual([s.name for s in t], ['ActorControlSelf', 'WeatherChange', 'LocationDiscovered'])
        self.assertEqual(struct.unpack_from('<I', t[2].payload, 4)[0], 20)

    def test_zone_change_message_has_the_shape_bridge_front_consumes(self):
        m = tf.zone_change_message({'territory': 130, 'x': 1.0, 'y': 2.0, 'z': 3.0, 'rot': 0.5, 'op': 'zone-line'})
        self.assertEqual(set(m), {'type', 'territory', 'x', 'y', 'z', 'rot'}); self.assertEqual(m['type'], 'zone')

    @unittest.skipIf(DATA is None, 'travel data not found')
    def test_territory_maps_cover_every_arr_field_and_city(self):
        maps = tf.load_territory_maps(os.path.join(DATA, 'territories.json'))
        for t in (128, 129, 130, 131, 132, 133, 140, 141, 148, 152, 153, 154, 155, 156):
            self.assertIn(t, maps)
        self.assertEqual(maps[130], 13); self.assertEqual(maps[140], 20)   # equal to zone_c.TERRITORY_MAP (measured earlier)


class ClientDecode(unittest.TestCase):
    def test_ct_202_204_101_608_609_616(self):
        m = tf.client_message(119, tp.encode_client_trigger(202, 9, 1, 0), ctx=4)
        self.assertEqual((m['op'], m['aetheryte'], m['ticket'], m['ctx']), ('teleport-query', 9, True, 4))
        self.assertEqual(tf.client_message(119, tp.encode_client_trigger(204))['op'], 'teleport-cancel')
        d = tf.client_message(119, tp.encode_client_trigger(101, 0x1c1))
        self.assertEqual((d['op'], d['seq']), ('dismount', 0xc1))
        self.assertEqual(tf.client_message(119, tp.encode_client_trigger(608))['mode'], 'swim')
        self.assertEqual(tf.client_message(119, tp.encode_client_trigger(609))['mode'], 'shore')
        self.assertEqual(tf.client_message(119, tp.encode_client_trigger(616))['op'], 'fly')
        self.assertIsNone(tf.client_message(119, tp.encode_client_trigger(201, 0x81, 1)))

    def test_473_mount_teleport_return_and_combat_actions_ignored(self):
        def req(typ, aid, seq=9):
            b = bytearray(32); b[1] = typ; struct.pack_into('<I', b, 4, aid); struct.pack_into('<H', b, 8, seq); return bytes(b)
        self.assertEqual(tf.client_message(473, req(13, 55))['mount'], 55)
        t = tf.client_message(473, req(1, 5)); self.assertEqual((t['op'], t['castSeconds']), ('teleport-commit', 5.0))
        r = tf.client_message(473, req(1, 6)); self.assertEqual((r['op'], r['commit']), ('return', False))
        self.assertIsNone(tf.client_message(473, req(1, 142)), 'a spell is not travel')

    def test_527_zone_jump(self):
        p = struct.pack('<Ifff', 2369965, 1.0, 2.0, 3.0) + struct.pack('<i', -1) + b'\0' * 4
        m = tf.client_message(527, p); self.assertEqual((m['op'], m['exitId']), ('zone-line', 2369965))


class Replies(unittest.TestCase):
    def test_teleport_reply_codes(self):
        ok = tf.teleport_reply_steps({'accepted': True, 'code': 0}, 9)[0].payload
        self.assertEqual(struct.unpack_from('<HxxIII', ok, 0)[:4], (203, 0, 9, 0))
        no = tf.teleport_reply_steps({'accepted': False, 'code': 5}, 9)[0].payload
        self.assertEqual(struct.unpack_from('<HxxI', no, 0), (203, 5))
        self.assertEqual(len(ok), 32)

    def test_teleport_flow_phases(self):
        q = {'accepted': True, 'code': 0}; c = {'accepted': True, 'territory': 132, 'x': 1.0, 'y': 2.0, 'z': 3.0, 'rot': 0.0}
        f = tf.teleport_flow(q, c, aetheryte=2, maps={132: 2})
        self.assertEqual([s.name for s in f['depart']], ['PrepareZoning', 'InitZone'])
        self.assertEqual([s.name for s in f['arrive']()], ['ActorControlSelf', 'LocationDiscovered'])
        f2 = tf.teleport_flow({'accepted': False, 'code': 2}, None, aetheryte=2)
        self.assertEqual(f2['depart'], []); self.assertEqual(f2['arrive'](), [])
        eff = [tf.Step('Effect', 872, b'\0' * 120)]
        self.assertEqual(tf.teleport_flow(q, c, 2, effect_steps=eff)['depart'][0].name, 'Effect')

    def test_attune_home_and_mount_unlock_packets(self):
        a = tf.attune_steps(33)[0].payload; self.assertEqual(struct.unpack_from('<HxxII', a, 0), (509, 33, 1))
        with self.assertRaises(ValueError):
            tf.attune_steps(240)
        self.assertEqual(struct.unpack_from('<HxxI', tf.home_point_steps(9)[0].payload, 0), (507, 9))
        m = tf.mount_unlock_steps(1, 4)[0].payload; self.assertEqual(struct.unpack_from('<HxxIII', m, 0), (903, 1, 1, 4))

    def test_mount_and_dismount_sequences(self):
        s = tf.mount_steps(55, 0x10001234)
        self.assertEqual((s[-1].name, s[-1].opcode, s[-1].src), ('Mount', 814, 0x10001234)); self.assertEqual(tp.decode_mount(s[-1].payload)['mount'], 55)
        d = tf.dismount_steps(0x1c1 & 0xFF, 0x10001234)
        self.assertEqual([x.name for x in d], ['ActorControl', 'ActorControlSelf'])
        self.assertEqual(struct.unpack_from('<HxxII', d[1].payload, 0), (915, 0xc1, 0))
        ref = tf.dismount_steps(5, 0x10001234, {'accepted': False, 'code': 2})
        self.assertEqual([x.name for x in ref], ['ActorControlSelf']); self.assertEqual(struct.unpack_from('<HxxII', ref[0].payload, 0), (915, 5, 2))

    def test_passenger_steps_are_reference_and_sourced_from_the_right_actors(self):
        b = tf.board_steps(0x10000001, 0x40000010, 2)
        self.assertEqual(b[0].src, 0x40000010); self.assertEqual(struct.unpack_from('<HxxII', b[0].payload, 0), (89, 0x10000001, 2))
        self.assertEqual(b[1].src, 0x10000001); self.assertEqual(struct.unpack_from('<HxxII', b[1].payload, 0), (400, 2, 0x40000010))
        self.assertEqual(tf.alight_steps(0x40000010)[0].src, 0x40000010)

    def test_result_steps_from_host_results(self):
        ids = {'ally-a': 0x40000010}
        mount = {'op': 'mount', 'accepted': True, 'mounted': 34}
        self.assertEqual([s.name for s in tf.result_steps(mount, 0x10000001)], ['Mount'])
        seat = {'op': 'seat', 'accepted': True, 'passengers': {'ally-a': 1, 'ghost': 2}}
        self.assertEqual(len(tf.result_steps(seat, 0x10000001, ids)), 2, 'unknown companion ids are skipped')
        seat2 = {'op': 'seat', 'accepted': True, 'passengers': {}, 'companionMounts': {'ally-a': 34, 'ghost': 34}}
        r2 = tf.result_steps(seat2, 0x10000001, ids)
        self.assertEqual([(s.name, s.src) for s in r2], [('Mount', 0x40000010)], 'own-mount companion mounts from its own actor')
        dm = {'op': 'dismount', 'accepted': True, 'released': ['ally-a']}
        self.assertEqual([s.name for s in tf.result_steps(dm, 0x10000001, ids, seq=4)], ['ActorControl', 'ActorControlSelf', 'ActorControl'])

    def test_water_steps_are_empty_on_purpose_and_flight_notes_name_unknowns(self):
        self.assertEqual(tf.water_steps('dive'), [])
        self.assertIn('U-F1', tf.FLIGHT_NOTES['permission']); self.assertIn('U-F2', tf.FLIGHT_NOTES['position'])


class PlayerSetup(unittest.TestCase):
    def test_patch_sets_attune_mount_order_home_favourites_and_discovery(self):
        buf = bytearray(tp.PLAYER_SETUP_SIZE)
        tf.playersetup_patch(buf, {'attuned': [2, 9, 239], 'mountOrders': [1, 38], 'home': 9, 'favourites': [9, 2]})
        self.assertTrue(tp.ps_attuned(buf, 9) and tp.ps_attuned(buf, 239) and not tp.ps_attuned(buf, 3))
        self.assertTrue(tp.ps_mount_unlocked(buf, 1) and tp.ps_mount_unlocked(buf, 38) and not tp.ps_mount_unlocked(buf, 2))
        self.assertEqual(struct.unpack_from('<H', buf, tp.PS_HOME_AETHERYTE)[0], 9)
        self.assertEqual(buf[tp.PS_FAVOURITE_COUNT], 2)
        self.assertEqual(struct.unpack_from('<H', buf, tp.PS_DISCOVERY16)[0], 0xFFFF)
        self.assertEqual(struct.unpack_from('<4s', buf, tp.PS_NAME)[0], b'\0' * 4, 'the name field is not overlapped')
        buf2 = bytearray(tp.PLAYER_SETUP_SIZE); tf.playersetup_patch(buf2, {'mountOrders': [400, -1]}, discover_all=False)
        self.assertFalse(any(buf2), 'out-of-range orders are ignored, nothing else written')


if __name__ == '__main__':
    unittest.main(verbosity=1)
