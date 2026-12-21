"""TC 68022 lamp, timed pickup and trade. Local event handlers, no client or saves."""
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_msq_runtime import SWITCHES, answered, click, ev, placement, rt, station_flow

QUEST, LAMP, STONE = 68022, 2002243, 2002095
POINT = [-220.657, -192.474, 221.541]
COUNTS = {1: {'UI8BH': 1}, 2: {'UI8BH': 1}, 3: {'UI8BL': 1}, 255: {'UI8BL': 1, 'UI8BH': 1}}


def journal(seq):
    counters = COUNTS[seq].copy()
    return dict(quest=QUEST, slot=1, seq=seq, counters=counters, vars=list(ev.quest_vars(counters)))


def fixture():
    catalog = json.loads((rt.DIRECTORY / '4x.json').read_bytes())
    row, = [v for v in catalog['quests'] if v['id'] == QUEST]
    # Also test the reader against the proposed route before the manifest
    # refresh. Once active the real row, including all positions, must match.
    guide = row['steps'][1]['sites'][0]
    rest = [
        dict(seq=2, op='probe', block='', sites=[dict(kind='probe', actor=5010000, instance=6980248,
             territory=613, position=list(POINT), scenes=[7], clips=[], fade=False, probeItem=LAMP, radius=9)]),
        dict(seq=3, op='wait', block='', sites=[dict(kind='eobj', actor=2007920, instance=6830082,
             territory=613, position=list(POINT), scenes=[13, 14], clips=[], fade=False, eventAction=2)]),
        dict(seq=255, op='complete', block='', sites=[dict(guide, scenes=[19, 20], rewardScene=20,
             heldFrom=255, eventItem=STONE)])]
    if all(t['op'] == 'blocked' for t in row['steps'][2:]):
        row['steps'][2:] = rest
    elif row['steps'][2:] != rest:
        raise AssertionError("unexpected lamp manifest")
    rt._validate_row(row)
    return row


class LampTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = mock.patch.dict(os.environ, SWITCHES, OF_DIVE='1', clear=True)
        env.start()
        cls.addClassCleanup(env.stop)
        cls.row = fixture()
        cls.table = placement(613).doc
        cls.plans = ev.QuestPlans(dict(quests=[rt._plan(cls.row)]), scenes_new=True)
        cls.runtime = cls.plans.msq_runtime = rt.MsqRuntime({QUEST: cls.row})

    def flow(self, seq):
        mirror = ev.QuestMirror()
        mirror.apply_sync(dict(jobId=19, level=63, classBlocked=[], completed=[68020, 68021],
                               active=[journal(seq)] if seq else [], dutyClears=[]))
        f = ev.EventFlow(ev.NpcTable(self.table), self.plans, mirror, scene_docs=object())
        f.attune_position = tuple(self.site(seq)['position'])
        f.player_id = 0x10000001
        return f

    def site(self, seq):
        return self.runtime.stages[QUEST, seq]['sites'][0]

    def send(self, flow, req, seq):
        msg = answered(flow, req)
        if seq:
            msg['entry'] = journal(seq)
        result = flow.on_rules(msg)
        self.assertEqual(result.finished, [QUEST], result.notes)
        self.assertFalse(result.ignored_reply or flow.open)
        if seq:
            self.assertEqual(flow.mirror.active[QUEST]['seq'], seq)
            self.assertEqual(flow.mirror.active[QUEST]['vars'], journal(seq)['vars'])
        self.assertTrue(flow.on_rules(msg).ignored_reply)

    def start_cast(self, f):
        start = click(f, QUEST, self.site(3))
        self.assertEqual([p[0] for p in start.packets], ['EventStart'], start.notes)
        begin, = start.rules
        self.assertEqual((begin['op'], begin['eventAction'], begin['instance']), ('wait-begin', 2, 6830082))
        with mock.patch.object(rt.time, 'monotonic', return_value=50):
            cast = f.on_rules(dict(type='quest-result', ctx=begin['ctx'], questId=QUEST,
                                   op='wait-begin', accepted=True, waitNonce='b'*32))
        self.assertEqual([p[0] for p in cast.packets], ['ActorControl'])
        session = f.open[QUEST]
        self.assertEqual(session.ctx['msq_due'], 52)
        return session

    def test_journal_lamp_to_pickup_to_reward(self):
        f = self.flow(0)
        for seq, nxt in [(0, 1), (1, 2)]:
            site = self.site(seq)
            f.attune_position = tuple(site['position'])
            self.assertFalse(click(f, QUEST, site).rules)
            if seq == 0:
                self.assertFalse(f.on_scene_return(QUEST, 0, 0, [1, 0, 0]).rules)
            req, = f.on_scene_return(QUEST, site['scenes'][-1], 0, [0, 0]).rules
            self.send(f, req, nxt)
        f.attune_position = tuple(POINT)
        self.assertFalse(self.runtime.signal(f, 'probe', LAMP).rules)
        req, = f.on_scene_return(QUEST, 7, 0, [0, 0]).rules
        self.assertEqual((req['op'], req['instance'], req['probeItem']), ('probe', 6980248, LAMP))
        self.send(f, req, 3)
        session = self.start_cast(f)
        with mock.patch.object(rt.time, 'monotonic', return_value=52):
            step = station_flow.cast_finish(f, session)
        self.assertEqual([p[0] for p in step.packets], ['ActorControl', 'EventPlay'])
        self.assertFalse(f.on_scene_return(QUEST, 13, 0, [0, 0]).rules)
        req, = f.on_scene_return(QUEST, 14, 0, [0, 0]).rules
        self.assertEqual((req['op'], req['scenes'], req['waitNonce']), ('wait', [13, 14], 'b'*32))
        self.send(f, req, 255)
        f.attune_position = self.site(255)['position']
        self.assertFalse(click(f, QUEST, self.site(255)).rules)
        self.assertEqual(f.open[QUEST].ctx['run'].it['tradeItems'], [dict(eventItemId=STONE)])
        self.assertFalse(f.on_scene_return(QUEST, 19, 0, [1, 0, 0]).rules)
        req, = f.on_scene_return(QUEST, 20, 0, [1, 0, 0, 0]).rules
        self.assertEqual((req['op'], req['eventItem'], req['choice']), ('complete', STONE, 0))
        self.send(f, req, None)
        self.assertIn(QUEST, f.mirror.completed)
        self.assertNotIn(QUEST, f.mirror.active)

    def test_valid_login_and_stale_item_bytes(self):
        for seq, value in [(1, 16), (2, 16), (3, 1), (255, 17)]:
            f = self.flow(seq)
            self.assertEqual(f.mirror.login_packets()[0][2][26:32], bytes((0, value, 0, 0, 0, 0)))
            stage = self.runtime.stages[QUEST, seq]
            self.assertIs(self.runtime._current(f, QUEST), stage)
            for raw in {0, 1, 16, 17, 32} - {value}:
                f.mirror.active[QUEST]['vars'][1] = raw
                self.assertIsNone(self.runtime._current(f, QUEST))
            for bad in ({}, {'UI8BH': True}, {'UI8BL': False}, dict(COUNTS[seq], UI8AH=1)):
                self.assertIsNone(rt._progress(stage, dict(journal(seq), counters=bad), reply=True))

    def test_outside_is_only_a_hint_even_after_moving_closer(self):
        f = self.flow(2)
        for distance in (9.001, 15, 23, 40, 80):
            f.attune_position = (POINT[0], POINT[1] + distance, POINT[2])
            response = self.runtime.signal(f, 'probe', LAMP)
            self.assertEqual([p[0] for p in response.packets], ['EventStart', 'EventPlay'])
            self.assertFalse(response.rules)
            self.assertTrue(f.open[QUEST].ctx['msq_hint'])
            f.attune_position = tuple(POINT)
            self.assertFalse(f.on_scene_return(QUEST, 7, 0, [0, 0]).rules)
            self.assertFalse(f.open)
            self.assertEqual(f.mirror.active[QUEST]['seq'], 2)
        f.attune_position = (0, 0, 0)
        self.assertIsNone(self.runtime.signal(f, 'probe', LAMP))

    def test_boundary_wrong_tool_cancel_and_stale_reply(self):
        for seq in (1, 3, 255):
            self.assertIsNone(self.runtime.signal(self.flow(seq), 'probe', LAMP))
        f = self.flow(2)
        for item in (STONE, 2243, False, '2002243'):
            self.assertIsNone(self.runtime.signal(f, 'probe', item))
        f.attune_position = (POINT[0] + 9, POINT[1], POINT[2])
        for scene, status, args in [(7, 0x32, [0, 0]), (7, 0, [1, 0, 0]), (13, 0, [0, 0])]:
            self.assertFalse(self.runtime.signal(f, 'probe', LAMP).rules)
            self.assertFalse(f.on_scene_return(QUEST, scene, status, args).rules)
            self.assertFalse(f.open)
        self.assertFalse(self.runtime.signal(f, 'probe', LAMP).rules)
        f.attune_position = (POINT[0] + 9, POINT[1] + 1, POINT[2])
        self.assertFalse(f.on_scene_return(QUEST, 7, 0, [0, 0]).rules)
        f.attune_position = (POINT[0] + 9, POINT[1], POINT[2])
        self.runtime.signal(f, 'probe', LAMP)
        req, = f.on_scene_return(QUEST, 7, 0, [0, 0]).rules
        reply = dict(answered(f, req), entry=journal(3))
        self.assertTrue(self.runtime.matches_reply(f, reply))
        for bad in (journal(255), dict(journal(3), counters={'UI8BH': 1}), dict(journal(3), vars=[0]*6)):
            self.assertFalse(self.runtime.matches_reply(f, dict(reply, entry=bad)))
        f.mirror.active[QUEST]['vars'][1] = 17
        self.assertFalse(self.runtime.matches_reply(f, reply))

    def test_early_pickup_and_cancelled_trade(self):
        f = self.flow(3)
        session = self.start_cast(f)
        with mock.patch.object(rt.time, 'monotonic', return_value=51.99):
            self.assertFalse(station_flow.cast_finish(f, session).rules)
        self.assertEqual(f.mirror.active[QUEST]['seq'], 3)
        for scene, args in ((19, [0, 0, 0]), (20, [1, 0, 0, 0])):
            f = self.flow(255)
            self.assertFalse(click(f, QUEST, self.site(255)).rules)
            self.assertFalse(f.on_scene_return(QUEST, scene, 0, args).rules)
            self.assertFalse(f.open)
            self.assertEqual(f.mirror.active[QUEST]['seq'], 255)

    def test_manifest_rejects_mixed_items_radius_and_sites(self):
        for idx, bad in ((2, dict(radius=15)), (2, dict(probeItem=STONE)), (2, dict(instance=6830083)),
                         (2, dict(position=[-210.528, -197.694, 203.233])), (3, dict(eventAction=1)),
                         (3, dict(scenes=[14])), (4, dict(eventItem=LAMP)), (4, dict(heldFrom=3))):
            row = deepcopy(self.row)
            row['steps'][idx]['sites'][0].update(bad)
            with self.assertRaises(ValueError):
                rt._validate_row(row)
        with self.assertRaises(ValueError):
            rt._validate_site(68875, 'probe', self.site(2))


if __name__ == '__main__':
    unittest.main()
