"""Offline replay for e27_mounts_minions_front (lane work/e27/lanes/wire-mounts-minions). ENGINEERING CHECK ONLY: no socket, no client, no rules host.

Client packets are built with the documented layouts (docs/original-client-travel-packets.md: 119 ClientTrigger CT 101 dismount {seq}, CT 102 summon
minion {Companion row}, CT 103 despawn; 473 ActionRequest type 13 = Mount row) and decoded by the existing travel_flow.client_message. CT 608 (begin
swimming) has no row in that doc (send site only in travel_flow, REFERENCE name), so the water step is fed as the travel-op message it produces.
The rules answers are the travel-result shapes that E27MountsMinionsHost / TravelHost.Result produce (checked on the .NET side by
E27MountsMinionsChecks: 13/13 in the lane harness). Names: Mount 34 / Companion rows from data/original-client (client-sheet extracts).
Run: venv python -I -B -X utf8 work/original-client-run/e27_mounts_minions_replay_test.py
"""
import json
import os
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import e27_mounts_minions_front as mm  # noqa: E402
import flight_front as ffl  # noqa: E402
import store_flow as stf  # noqa: E402
import travel_flow as tfl  # noqa: E402
import travel_packets as tp  # noqa: E402

OWNER, ALLY_A, ALLY_B = 0x10000001, 0x40000101, 0x40000102
ACTORS = {'ally-a': ALLY_A, 'ally-b': ALLY_B}
ON, OFF = {mm.SWITCH: '1'}, {}


def action_request(typ, row, seq):
    """473, 32 B: u8 exec @0, u8 type @1, u32 id @4, u16 seq @8, u16 @0xa, u16 @0xc, u64 target @0x10, u32 arg @0x18 (travel-packets / decode_action_request)."""
    b = bytearray(32)
    struct.pack_into('<BBxxIHHH', b, 0, 1, typ, row, seq, 0, 0)
    struct.pack_into('<Q', b, 0x10, 0xE0000000)
    return bytes(b)


def result(op, accepted=True, released=(), own=(), mounted=0, reason=None, e27=True):
    r = dict(type='travel-result', ctx=1, op=op, accepted=accepted, reason=reason, code=0, mounted=mounted, passengers={}, companionMounts={},
             released=list(released))
    if e27 and released:
        r.update(releasedCompanionMounts=list(own), e27=mm.TAG)
    return r


def load(path):
    with open(os.path.join(ROOT, path), encoding='utf-8') as f:
        return json.load(f)


class Replay(unittest.TestCase):
    def test_data_names_verbatim(self):
        mounts = {m['mountId']: m for m in load('data/original-client/travel/mounts.json')['mounts']}
        self.assertEqual((mounts[34]['name'], mounts[34]['seats']), ('大陸行鳥', 2))
        comp = {v['row']: v['name'] for v in load('data/original-client/store/unlock-items.json')['items'].values() if isinstance(v, dict) and v.get('sheet') == 'Companion'}
        self.assertEqual((comp[1], comp[2]), ('微炸彈', '自走人偶001號'))

    def test_client_packets_decode_to_the_messages_the_host_wraps(self):
        m = tfl.client_message(tp.C_ACTION_REQUEST, action_request(tp.ACTION_TYPE_MOUNT, 34, 5))
        self.assertEqual((m['op'], m['mount'], m['seq']), ('mount', 34, 5))
        d = tfl.client_message(tp.C_CLIENT_TRIGGER, tp.encode_client_trigger(tp.CT_DISMOUNT, 7))
        self.assertEqual((d['op'], d['seq'], d['onGround']), ('dismount', 7, True))
        w = tfl.client_message(tp.C_CLIENT_TRIGGER, tp.encode_client_trigger(tfl.CT_BEGIN_SWIMMING))
        self.assertEqual((w['op'], w['mode']), ('water', 'swim'))

    def test_off_is_inert(self):
        r = result('water', released=['ally-a', 'ally-b'], own=['ally-b'])
        self.assertEqual(mm.water_result_steps(r, OWNER, ACTORS, env=OFF), [])
        self.assertFalse(mm.enabled(OFF))
        # the existing path also sends nothing for water (the gap this lane fills)
        self.assertEqual(tfl.result_steps(r, OWNER, ACTORS), [])

    def test_on_water_release_sends_ac930_from_each_member(self):
        r = result('water', released=['ally-a', 'ally-b', 'gone'], own=['ally-b'])
        steps = mm.water_result_steps(r, OWNER, ACTORS, env=ON)
        self.assertEqual([(s.name, s.opcode, s.src) for s in steps],
                         [('ActorControl', tp.S_ACTOR_CONTROL, ALLY_A), ('ActorControl', tp.S_ACTOR_CONTROL, ALLY_B)])
        self.assertTrue(all(s.payload == tp.ac_dismount_anim() and struct.unpack_from('<H', s.payload)[0] == tp.AC_DISMOUNT_ANIM for s in steps))
        self.assertFalse(any(s.src == OWNER for s in steps), 'rider gets nothing (client behaviour on CT 608 OPEN)')

    def test_on_other_ops_and_empty_release_send_nothing(self):
        for r in (result('water'), result('mount', released=['ally-a']), result('water', accepted=False, reason='flying')):
            self.assertEqual(mm.water_result_steps(r, OWNER, ACTORS, env=ON), [], r)

    def test_on_pillion_seat_uses_flight_front_alight_and_frees_the_seat(self):
        seats = {'ally-a': 0}
        r = result('water', released=['ally-a', 'ally-b'], own=['ally-b'])
        steps = mm.water_result_steps(r, OWNER, ACTORS, seats=seats, pillion=ffl, env=ON)
        expect = [tfl.Step(n, o, p, s) for n, o, p, s in ffl.pillion_alight(OWNER, ALLY_A, 0)] + tfl.alight_steps(ALLY_B)
        self.assertEqual(steps, expect)
        self.assertEqual(seats, {})

    def test_dismount_augmented_release_reaches_existing_result_steps(self):
        # host (on) appends the own-mount member ally-b; travel_flow.result_steps already turns released into AC 930
        r = result('dismount', released=['ally-a', 'ally-b'], own=['ally-b'])
        steps = tfl.result_steps(r, OWNER, ACTORS, seq=7)
        names = [(s.name, s.src) for s in steps]
        self.assertEqual(names, [('ActorControl', OWNER), ('ActorControlSelf', None), ('ActorControl', ALLY_A), ('ActorControl', ALLY_B)])
        self.assertEqual(steps[1].payload, tp.acs_dismount_reply(7, 0))
        plain = tfl.result_steps(result('dismount', released=['ally-a'], e27=False), OWNER, ACTORS, seq=7)
        self.assertEqual(len(plain), 3, 'off: own-mount member not released (main Dismount)')

    def test_minion_path_untouched(self):
        owned = [1, 2]
        t = tp.decode_client_trigger(tp.encode_client_trigger(tp.CT_SUMMON_MINION, 2))
        steps, row = stf.minion_steps(t['cmd'], t['p1'], owned, player_actor=OWNER)
        self.assertEqual((row, struct.unpack_from('<HxxI', steps[0].payload)), (2, (stf.AC_MINION, 2)))
        rel = mm.water_result_steps(result('water', released=['ally-a']), OWNER, ACTORS, env=ON)
        self.assertFalse(any(struct.unpack_from('<H', s.payload)[0] == stf.AC_MINION for s in rel), 'water release never despawns a minion')
        self.assertEqual(stf.minion_steps(tp.CT_SUMMON_MINION, 3, owned)[1], None)
        self.assertEqual(stf.minion_steps(tp.CT_DESPAWN_MINION, 0, owned)[1], 0)


if __name__ == '__main__':
    unittest.main()
