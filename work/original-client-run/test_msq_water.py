"""Isolated water replies. No client, sockets, timer threads, or save data."""
import math
import os
from pathlib import Path
import struct
import sys
import threading
from types import SimpleNamespace
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bridge_front as bf
import travel_packets as tp


class FieldWater(unittest.TestCase):
    def setUp(self):
        env = mock.patch.dict(os.environ, OF_DIVE='1', OF_FLIGHT='0', OF_TRAVEL='1', OF_TRAVEL_ZONEIN='0')
        env.start()
        self.addCleanup(env.stop)
        timers = mock.patch.object(threading, 'Timer')
        timers.start()
        self.addCleanup(timers.stop)
        self.messages, self.sent = [], []
        b = self.b = object.__new__(bf.BridgeConn)
        b.lock = threading.RLock()
        b.link = SimpleNamespace(conn=b, send=lambda **m: self.messages.append(m))
        b.c = SimpleNamespace(zs=SimpleNamespace(chara={}), ipc=self.ipc)
        b.a = SimpleNamespace(territory=813)
        b.rules_player, b.player = 'fixture', 0x10000005
        b.inv_alloc = bf.flow.CtxAllocator()
        b.in_world = b.ready_sent = True
        b.zoning = b.in_duty_zone = False
        b.pos, b.rot = (-574.64, -1.296, 804.73), 0.25
        b.cond_held = {1: 2}
        b.L = lambda text: None

    def ipc(self, name, payload, opcode=None, src=None):
        self.sent.append((name, bytes(payload)))

    def request(self, mode):
        if mode in ('swim', 'shore'):
            self.b._travel_trigger(tp.encode_client_trigger(608 if mode == 'swim' else 609))
        elif mode == 'dive':
            self.b._e17_client(599, struct.pack('<f3f3f4x', -.75, 10, 20, 30, 40, 50, 60))
        else:
            self.b._e17_client(220, struct.pack('<5I3f', 0x25f, 0, 1, 0, 0, 70, 80, 90))

    def reply(self, mode, pos, **changes):
        state = dict(swim='swim', shore='foot', dive='dive', surface='swim')[mode]
        frame = dict(type='travel-result', op='water', ctx=self.messages[-1]['ctx'], accepted=True,
                     characterId='fixture', territory=self.b.a.territory, waterMode=mode, waterState=state,
                     diving=mode == 'dive', mounted=0, flying=False, x=pos[0], y=pos[1], z=pos[2], rot=.625)
        frame.update(changes)
        self.b.r_travel_result(frame)
        return frame

    def check_position(self, pos):
        packets = [data for name, data in self.sent if name == 'ActorSetPos']
        self.assertEqual(len(packets), 1)
        self.assertLess(math.dist(struct.unpack_from('<3f', packets[0], 8), pos), .001)
        self.assertEqual(self.b.pos, pos)
        self.assertEqual(self.b.c.zs.chara['pos'], pos)
        self.assertEqual(self.b.rot, .625)
        self.assertEqual(self.b.c.zs.chara['rot'], .625)
        self.assertEqual(self.b.cond_held.get(1), 2)

    def test_short_or_unrelated_trigger_never_sends_water(self):
        for mode in (608, 609):
            self.b._travel_trigger(tp.encode_client_trigger(mode)[:12])
            self.b._travel_trigger(tp.encode_client_trigger(mode + 65536))
        self.assertFalse(self.messages)
        self.assertFalse(self.sent)

    def test_813_triggers_use_host_ramp_and_ignore_duplicates(self):
        for mode, pos, mask in [('swim', (-573.87, -1.374393, 804), 4), ('shore', (-574.64, -1.295942, 804.73), 0)]:
            self.sent.clear()
            n = len(self.messages)
            self.request(mode)
            self.request(mode)
            self.assertEqual(len(self.messages), n + 1)
            self.assertEqual(self.messages[-1], dict(type='travel-op', op='water', mode=mode, ctx=self.messages[-1]['ctx']))
            self.assertFalse(self.sent)
            result = self.reply(mode, pos)
            self.check_position(pos)
            self.assertEqual(self.b.cond_held.get(6, 0), mask)
            self.assertEqual(self.sent[-1][1][6], mask)
            self.sent.clear()
            self.b.r_travel_result(result)
            self.assertFalse(self.sent)
            self.assertFalse(self.b.travel_ctx)

    def test_dive_and_surface_use_authoritative_target(self):
        for mode, pos, mask in [('dive', (-645, -26, 730), 8), ('surface', (-645, -1.374393, 730), 4)]:
            self.sent.clear()
            self.request(mode)
            self.assertEqual(self.messages[-1]['mode'], mode)
            self.assertNotIn('diveAllowed', self.messages[-1])
            self.assertFalse(self.sent)
            ticket = self.b._column_pending
            self.reply(mode, pos)
            self.assertEqual([name for name, _ in self.sent], ['PrepareZoning', 'ActorSetPos', 'Conditions'])
            self.check_position(pos)
            self.assertEqual(self.sent[-1][1][6], mask)
            requests = len(self.messages)
            self.request(mode)
            self.assertEqual(len(self.messages), requests)
            self.b._e17_client(911, struct.pack('<f4x3f4x', .625, *pos))
            self.assertIsNone(getattr(self.b, '_column_pending', None))
            self.sent.clear()
            self.b._column_timeout(ticket)
            self.assertFalse(self.sent)

    def test_refused_surface_preserves_dive(self):
        self.b.cond_held[6] = 8
        before = self.b.pos
        self.request('surface')
        self.b.r_travel_result(dict(type='travel-result', op='water', ctx=self.messages[-1]['ctx'],
                                    accepted=False, reason='water-no-column', diving=False))
        self.assertEqual(self.b.pos, before)
        self.assertEqual(self.b.cond_held[6], 8)
        self.assertEqual([name for name, _ in self.sent], ['ActorControlSelf', 'Conditions'])
        self.assertEqual(self.sent[-1][1][6], 8)

    def test_old_or_invalid_replies_do_not_move(self):
        for change in (dict(waterState=None), dict(waterMode='shore'), dict(waterState='foot'),
                       dict(territory=957), dict(characterId='other'), dict(x=float('nan')),
                       dict(rot=None), dict(diving=False), dict(accepted=1), dict(flying=True)):
            with self.subTest(change=change):
                before = self.b.pos
                self.sent.clear()
                self.request('dive')
                self.reply('dive', (-645, -26, 730), **change)
                self.assertEqual(before, self.b.pos)
                self.assertFalse({'PrepareZoning', 'ActorSetPos'} & {name for name, _ in self.sent})
                self.assertNotIn(6, self.b.cond_held)
                self.assertFalse(self.b.travel_ctx)

    def test_wrong_context_timeout_and_late_success_are_inert(self):
        self.request('dive')
        ticket = self.b._column_pending
        self.reply('dive', (-645, -26, 730), ctx=ticket.ctx+1)
        self.assertFalse(self.sent)
        self.b._column_timeout(ticket)
        self.assertEqual([name for name, _ in self.sent], ['ActorControlSelf', 'Conditions'])
        self.sent.clear()
        self.reply('dive', (-645, -26, 730))
        self.assertFalse(self.sent)
        self.assertNotIn(6, self.b.cond_held)

    def test_wrong_operation_never_consumes_a_pending_water_context(self):
        self.request('swim')
        ctx = self.messages[-1]['ctx']
        self.b.r_travel_result(dict(type='travel-result', op='mount', ctx=ctx, accepted=True, mounted=151))
        self.assertFalse(self.sent)
        self.assertIn(ctx, self.b.travel_ctx)
        self.reply('swim', (-573.87, -1.374393, 804))
        self.check_position((-573.87, -1.374393, 804))

    def test_reselect_or_disconnect_invalidates_ticket(self):
        for field, value in [('entered', {'characterId': 'other'}), ('closed', True), ('conn', None)]:
            with self.subTest(field=field):
                self.request('dive')
                ticket = self.b._column_pending
                with mock.patch.object(self.b.link, field, value, create=True):
                    self.reply('dive', (-645, -26, 730))
                self.b._column_timeout(ticket)
                self.assertFalse(self.sent)
                self.assertFalse(self.b.travel_ctx)

    def test_957_shore_only_after_a_confirmed_surface(self):
        self.b.a.territory = 957
        self.b.cond_held[6] = 8
        self.request('surface')
        self.reply('surface', (163.817, 0, 133.259))
        self.assertEqual(self.b.cond_held[6], 4)
        self.sent.clear()
        self.request('shore')
        self.b.r_travel_result(dict(type='travel-result', op='water', ctx=self.messages[-1]['ctx'],
                                    accepted=False, reason='water-no-shore'))
        self.assertFalse(self.sent)
        self.assertEqual(self.b.cond_held[6], 4)
        self.request('shore')
        self.reply('shore', (250.92, .191843, 150.41))
        self.check_position((250.92, .191843, 150.41))
        self.assertNotIn(6, self.b.cond_held)

    def test_accepted_dive_without_client_settle_never_rolls_back(self):
        self.request('dive')
        ticket = self.b._column_pending
        self.reply('dive', (-645, -26, 730))
        self.sent.clear()
        self.b._column_timeout(ticket)
        self.assertEqual(self.b.pos, (-645, -26, 730))
        self.assertEqual(self.b.cond_held[6], 8)
        self.assertEqual([name for name, _ in self.sent], ['ActorControlSelf', 'Conditions'])

    def test_957_story_zone_restores_only_after_finish(self):
        self.request('swim')
        old = self.b._column_pending
        self.b.a.territory = 957
        zone = dict(type='zone', territory=957, characterId='fixture', waterMode='zone', waterState='dive',
                    x=188.159, y=-24.995, z=140.678, rot=-1.286)
        self.b._e17_zone_change(zone, b'')
        self.b._column_timeout(old)
        self.reply('swim', (-573.87, -1.374, 804), territory=813)
        self.assertFalse(self.sent)
        self.b._travel_arrived()
        self.b._travel_arrived()
        self.assertEqual([name for name, _ in self.sent], ['Conditions'])
        self.assertEqual(self.sent[-1][1][6], 8)
        self.assertEqual(len(self.messages), 1)
        self.sent.clear()
        self.request('surface')
        self.reply('surface', (163.817, 0, 133.259))
        self.assertEqual(self.b.pos, (163.817, 0, 133.259))
        self.assertEqual(self.b.cond_held[6], 4)

    def test_coordinate_alone_is_not_a_story_dive(self):
        self.b.a.territory = 957
        zone = dict(type='zone', territory=957, characterId='fixture', x=188.159, y=-24.995, z=140.678, rot=-1.286)
        for change in ({}, dict(waterMode='zone', waterState='dive', characterId='other'),
                       dict(waterMode='zone', waterState='dive', _initZone=b'duty')):
            self.b._e17_zone_change({**zone, **change}, b'')
            self.b._travel_arrived()
            self.assertFalse(self.sent)

    def test_late_finish_zoning_cannot_undo_a_newer_water_result(self):
        self.b.a.territory = 957
        self.b._e17_zone_change(dict(type='zone', territory=957, characterId='fixture',
                                     waterMode='zone', waterState='dive', x=188, y=-25, z=140, rot=0), b'')
        self.request('surface')
        self.reply('surface', (188, 0, 140))
        self.sent.clear()
        self.b._travel_arrived()
        self.assertFalse(self.sent)
        self.assertEqual(self.b.cond_held[6], 4)

    def test_no_host_or_not_ready_never_synthesizes_success(self):
        self.b.ready_sent = False
        self.request('swim')
        self.request('dive')
        self.b.ready_sent = True
        self.b.link = None
        self.request('surface')
        self.assertFalse(self.messages)
        self.assertFalse(self.sent)

    def test_opt_out_and_613_keep_previous_route(self):
        with mock.patch.dict(os.environ, OF_DIVE='0'):
            self.request('dive')
            self.assertFalse(self.messages)
            self.request('swim')
            self.assertEqual(self.messages[-1]['mode'], 'swim')
            self.assertIsNone(getattr(self.b, '_column_pending', None))
        self.b.a.territory = 613
        self.request('dive')
        msg = self.messages[-1]
        self.assertTrue(msg['diveAllowed'])
        self.b.r_travel_result(dict(type='travel-result', op='water', ctx=msg['ctx'], accepted=True, diving=True))
        self.assertEqual(struct.unpack_from('<3f', self.sent[1][1], 8), (10, 20, 30))


if __name__ == '__main__':
    unittest.main()
