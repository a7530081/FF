"""Offline NpcTrade tests using TC placements, synthetic journals and host replies."""
from copy import deepcopy
from functools import lru_cache
import os
from pathlib import Path
import struct
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_msq_runtime import SWITCHES, answered, click, ev, placement, rt, stage_flow


# e28-xdef-{hw-2,sb-2,shb-2,shb-4} definitions and their scenes/<id>.json.
# seq, territory, ENpcBase, Level, NpcTrade scene, EventItem
CASES = {
    67530: (1, 419, 1011222, 5583561, 2, 2001592),
    67531: (1, 418, 1012169, 5839396, 2, 2001593),
    68217: (2, 613, 1022959, 6948422, 4, 2002283),
    69154: (2, 815, 1029761, 8051944, 6, 2002565),
    69302: (3, 817, 1032513, 8260011, 15, 2002970),
    69310: (2, 844, 1033819, 8370922, 5, 2003003),
}
HELD = [0, 16, 0, 0, 0, 0]
FINAL_CLIPS = {69154: 8, 69310: 7}


@lru_cache(maxsize=len(CASES))
def rows(zone):
    return placement(zone).doc


def fixture(q=67531, before=False, *, with_clip=False):
    seq, zone, actor, instance, scene, item = CASES[q]
    table = ev.NpcTable(rows(zone))

    def npc(base, inst, scenes):
        row = table.by_instance[inst]
        return dict(kind='npc', actor=base, instance=inst, territory=zone,
                    position=list(row['position']), scenes=scenes, clips=[], fade=False)

    site = dict(npc(actor, instance, [scene, scene + 1]), eventItem=item)
    if with_clip:
        site['scenes'].append(FINAL_CLIPS[q])
        site['clips'] = [FINAL_CLIPS[q]]
    stage = dict(seq=seq, op='deliver', sites=[site], block='')
    rt._validate_stage(q, stage)
    final = dict(seq=255, op='blocked', sites=[], block='fixture')
    if q == 67531:
        final.update(op='complete', sites=[npc(1011192, 5581899, [5])], block='')
    steps = [stage, final]
    if before:
        prev = npc(*{67531: (1011192, 5581899, [0, 1]), 68217: (1021513, 6861911, [2])}[q])
        steps.insert(0, dict(seq=seq-1, op='accept' if seq == 1 else 'talk', sites=[prev], block=''))
    row = dict(id=q, name='fixture', level=80, previous=[68016 if q == 68217 else q-1], checks=[], clears=[],
               steps=steps, rewards=dict(items=[], optional=[], gil=496 if q == 67531 else 0, expFactor=0, block=''))
    plans = ev.QuestPlans(dict(quests=[rt._plan(row)]), scenes_new=True)
    plans.msq_runtime = rt.MsqRuntime({q: row})
    return stage_flow(plans, table, q, steps[0]['seq']), site


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        env = mock.patch.dict(os.environ, SWITCHES, clear=True)
        env.start()
        self.addCleanup(env.stop)

    def request(self, flow, q, site):
        seq, _, actor, instance, first, item = CASES[q]
        target = (1 << 32) | instance
        flow.attune_position = tuple(site['position'])
        self.assertIn(flow.table.by_instance[instance], flow.table.visible(flow.mirror, flow.plans))
        before = deepcopy(flow.mirror.active)
        start = flow.on_client(766, struct.pack('<QII', target, q, 0))
        self.assertEqual([p[0] for p in start.packets], ['EventStart', 'EventPlay'], start.notes)
        self.assertFalse(start.rules)
        self.assertEqual(struct.unpack_from('<QIH', start.packets[-1][2]), (target, q, first))
        run = flow.open[q].ctx['run']
        self.assertEqual(run.it['tradeItems'], [dict(eventItemId=item)])
        self.assertTrue(run.by_scene[first]['handsOverItems'])
        self.assertFalse(run.by_scene[first+1]['handsOverItems'])
        second = flow.on_client(486, struct.pack('<IHBBIII4x', q, first, 0, 3, 1, 0, 0))
        self.assertEqual([p[0] for p in second.packets], ['EventPlay'], second.notes)
        self.assertEqual(struct.unpack_from('<QIH', second.packets[0][2]), (target, q, first+1))
        self.assertFalse(second.rules)
        result = flow.on_client(710, struct.pack('<IHBBII', q, first+1, 0, 2, 0, 0))
        expected = dict(type='quest-op', op='deliver', questId=q, seq=seq, npc=actor,
                        instance=instance, scene=first+1, scenes=[first, first+1], result=1,
                        eventItem=item, tradeResult=1)
        if site['clips']:
            clip = FINAL_CLIPS[q]
            self.assertEqual([p[0] for p in result.packets], ['EventPlay'], result.notes)
            self.assertEqual(struct.unpack_from('<QIH', result.packets[0][2]), (target, q, clip))
            self.assertTrue(run.by_scene[clip]['isCutscene'])
            self.assertFalse(run.by_scene[clip]['handsOverItems'])
            self.assertFalse(result.rules or result.finished)
            self.assertEqual(flow.mirror.active, before)
            self.assertTrue(flow.using_cutscene_hold())
            result = flow.on_client(710, struct.pack('<IHBBII', q, clip, 0, 2, 0, 0))
            expected.update(scene=clip, scenes=[first, first+1, clip], cutsceneDone=[clip])
        self.assertFalse(result.packets)
        req, = result.rules
        self.assertEqual(req, dict(expected, ctx=req['ctx']))
        self.assertFalse(flow.on_scene_return(q, expected['scene'], 0, [0, 0]).rules)
        self.assertEqual(flow.mirror.active, before)
        return req

    def test_login_two_scenes_then_authoritative_clear(self):
        for q in CASES:
            with self.subTest(q=q):
                flow, site = fixture(q)
                self.assertEqual(flow.mirror.login_packets()[0][2][26:32], bytes(HELD))
                req = self.request(flow, q, site)
                msg = answered(flow, req)
                result = flow.on_rules(msg)
                self.assertEqual(result.finished, [q], result.notes)
                payload, = [p[2] for p in result.packets if p[0] == 'UpdateQuest']
                self.assertEqual(payload[14:20], bytes(6))
                self.assertEqual(flow.mirror.active[q]['seq'], 255)
                self.assertEqual(flow.mirror.login_packets()[0][2][26:32], bytes(6))
                self.assertTrue(flow.on_rules(msg).ignored_reply)
                self.assertFalse(click(flow, q, site).rules or flow.open)

    def test_final_clip_before_delivery_and_host_authorization(self):
        for q in FINAL_CLIPS:
            with self.subTest(q=q):
                flow, site = fixture(q, with_clip=True)
                first = answered(flow, self.request(flow, q, site))
                self.assertEqual(flow.on_rules(dict(first, accepted=False, entry=None)).finished, [q])
                self.assertEqual(flow.mirror.active[q]['vars'], HELD)
                msg = answered(flow, self.request(flow, q, site))
                self.assertTrue(flow.on_rules(first).ignored_reply)
                self.assertEqual(flow.mirror.active[q]['vars'], HELD)
                self.assertEqual(flow.on_rules(msg).finished, [q])
                self.assertEqual(flow.mirror.active[q]['vars'], [0]*6)
                self.assertTrue(flow.on_rules(msg).ignored_reply)

    def test_delivery_clip_cancellation_skip_replay_and_extra_choices(self):
        for q, clip in FINAL_CLIPS.items():
            first = CASES[q][4]
            for played, scene, status, args in (
                    (0, first, 0, [0, 0, 0]), (0, first, 0, [1, 0]), (0, clip, 0, [0, 0]),
                    (1, first+1, 0, [1, 0, 0]), (1, first+1, 1, [0, 0]), (1, clip, 0, [0, 0]),
                    (2, first+1, 0, [0, 0]), (2, clip, 0, [1, 0, 0]), (2, clip, 1, [0, 0]),
                    (2, clip, 0, [0]), (2, clip, 0, [0, 0, 0, 0])):
                with self.subTest(q=q, played=played, scene=scene, status=status, args=args):
                    flow, site = fixture(q, with_clip=True)
                    before = deepcopy(flow.mirror.active)
                    click(flow, q, site)
                    if played:
                        self.assertFalse(flow.on_scene_return(q, first, 0, [1, 0, 0]).rules)
                    if played == 2:
                        self.assertFalse(flow.on_scene_return(q, first+1, 0, [0, 0]).rules)
                    result = flow.on_scene_return(q, scene, status, args)
                    self.assertEqual(result.finished, [q])
                    self.assertFalse(result.rules or flow.open)
                    self.assertFalse(flow.on_scene_return(q, clip, 0, [0, 0]).rules)
                    self.assertEqual(flow.mirror.active, before)

    def test_accept_or_talk_enters_delivery(self):
        for q in (67531, 68217):
            with self.subTest(q=q):
                flow, site = fixture(q, before=True)
                prev = flow.plans.msq_runtime.routes[q]['steps'][0]
                self.assertFalse(click(flow, q, prev['sites'][0]).rules)
                if q == 67531:
                    self.assertFalse(flow.on_scene_return(q, 0, 0, [1, 0, 0]).rules)
                req, = flow.on_scene_return(q, prev['sites'][0]['scenes'][-1], 0, [0, 0]).rules
                msg = answered(flow, req)
                before = deepcopy(flow.mirror.active)
                for bad in (dict(vars=[0]*6), dict(vars=[0, 1, 0, 0, 0, 0]), dict(counters={}),
                            dict(counters={'UI8BH': True}), dict(counters={'UI8BH': 2}), dict(seq=255),
                            dict(batchSeen=[]), dict(vars={'UI8BH': 1})):
                    self.assertTrue(flow.on_rules(dict(msg, entry=dict(msg['entry'], **bad))).ignored_reply, bad)
                    self.assertEqual(flow.mirror.active, before)
                result = flow.on_rules(msg)
                self.assertEqual(result.finished, [q])
                payload, = [p[2] for p in result.packets if p[0] == 'UpdateQuest']
                self.assertEqual(payload[14:20], bytes(HELD))
                trade = self.request(flow, q, site)
                self.assertEqual(trade['ctx'], req['ctx'] + 1)
                self.assertEqual(flow.on_rules(answered(flow, trade)).finished, [q])
                if q == 67531:
                    report, = flow.plans.msq_runtime.stages[q, 255]['sites']
                    flow.attune_position = report['position']
                    self.assertFalse(click(flow, q, report).rules)
                    reward, = flow.on_scene_return(q, 5, 0, [1, 0, 0, 0]).rules
                    self.assertEqual(reward['op'], 'complete')
                    self.assertEqual(flow.on_rules(answered(flow, reward)).finished, [q])
                    self.assertIn(q, flow.mirror.completed)
                    self.assertNotIn(q, flow.mirror.active)

    def test_invalid_login_and_stale_counter(self):
        flow, site = fixture()
        entry = dict(quest=67531, seq=1, slot=1, vars=HELD, counters={'UI8BH': 1})
        for bad in (dict(counters={}), dict(counters={'UI8BH': 0}), dict(counters={'UI8BH': 1.0}),
                    dict(vars=[0]*6), dict(vars=[0, 16, 0, 0, 0, True]), dict(vars={'UI8BH': 1}),
                    dict(vars=[1, 16, 0, 0, 0, 0]), dict(batchSeen=[])):
            flow.mirror.apply_entry(dict(entry, **bad))
            start = click(flow, 67531, site)
            self.assertEqual(start.finished, [67531], bad)
            self.assertFalse(start.rules or flow.open)
        flow.mirror.apply_entry(dict(entry, seq=255, vars=[0]*6))
        self.assertIsNone(flow.plans.msq_runtime._current(flow, 67531))

    def test_cancel_skip_replay_and_stale_second_scene(self):
        q = 67531
        for confirm, scene, status, params in (
                (False, 2, 1, [1, 0, 0]), (False, 2, 0, []), (False, 2, 0, [1, 0]),
                (False, 2, 0, [0, 0, 0]), (False, 2, 0, [2, 0, 0]), (False, 2, 0, [True, 0, 0]),
                (False, 2, 0, [1, 0, 0, 0]), (False, 3, 0, [0, 0]), (True, 2, 0, [1, 0, 0]),
                (True, 3, 1, [0, 0]), (True, 3, 0, [1, 0, 0])):
            with self.subTest(confirm=confirm, scene=scene, status=status, params=params):
                flow, site = fixture()
                before = deepcopy(flow.mirror.active)
                click(flow, q, site)
                if confirm:
                    self.assertFalse(flow.on_scene_return(q, 2, 0, [1, 0, 0]).rules)
                result = flow.on_scene_return(q, scene, status, params)
                self.assertEqual(result.finished, [q])
                self.assertFalse(result.rules or flow.open)
                self.assertEqual(flow.mirror.active, before)
        for change in ('move', 'missing', 'item', 'outcome'):
            flow, site = fixture()
            click(flow, q, site)
            flow.on_scene_return(q, 2, 0, [1, 0, 0])
            if change == 'move':
                flow.attune_position = None
            elif change == 'missing':
                flow.mirror.active[q]['vars'] = [0]*6
            elif change == 'item':
                site['eventItem'] -= 1
            else:
                flow.open[q].ctx['run'].outcome.clear()
            result = flow.on_scene_return(q, 3, 0, [0, 0])
            self.assertEqual(result.finished, [q])
            self.assertFalse(result.rules)

    def test_refusal_retry_and_bad_clear(self):
        q = 67531
        flow, site = fixture()
        first = answered(flow, self.request(flow, q, site))
        before = deepcopy(flow.mirror.active)
        self.assertEqual(flow.on_rules(dict(first, accepted=False, entry=None)).finished, [q])
        self.assertEqual(flow.mirror.active, before)
        msg = answered(flow, self.request(flow, q, site))
        self.assertTrue(flow.on_rules(first).ignored_reply)
        self.assertTrue(flow.on_rules(dict(msg, tradeDone=True)).ignored_reply)
        for bad in (dict(seq=1), dict(vars=HELD), dict(counters={'UI8BH': 1}),
                    dict(counters={'UI8BH': False}), dict(batchSeen=[])):
            self.assertTrue(flow.on_rules(dict(msg, entry=dict(msg['entry'], **bad))).ignored_reply, bad)
            self.assertEqual(flow.mirror.active, before)
        with mock.patch.dict(flow.mirror.active[q], vars=[0]*6):
            self.assertTrue(flow.on_rules(msg).ignored_reply)
        msg['entry']['counters'] = {'UI8BH': 0}
        self.assertEqual(flow.on_rules(msg).finished, [q])

    def test_delivery_schema(self):
        flow, site = fixture()
        stage = flow.plans.msq_runtime.stages[67531, 1]
        for bad in (dict(op='talk'), dict(seq=0), dict(seq=255), dict(counter='UI8AL'),
                    dict(block='closed'), dict(sites=[]), dict(sites=[site, site]),
                    dict(sites=[{k: v for k, v in site.items() if k != 'eventItem'}])):
            with self.assertRaises(ValueError):
                rt._validate_stage(67531, dict(stage, **bad))
        for bad in (dict(eventItem=True), dict(eventItem=2001593.0), dict(eventItem=1999999),
                    dict(eventItem=3000000), dict(kind='eobj'), dict(fade=True, clips=[3]), dict(clips=[2]),
                    dict(scenes=[2, 4]), dict(scenes=[2]), dict(scenes=[2, 3, 4]), dict(count=1),
                    dict(scenes=[2, 3, 4], clips=[4], fade=True), dict(scenes=[2, 3, 4], clips=[3]),
                    dict(scenes=[2, 3, 4], clips=[3, 4]), dict(scenes=[2, 3, 5], clips=[5]),
                    dict(scenes=[2, 3, 4, 5], clips=[5])):
            with self.assertRaises(ValueError):
                rt._validate_stage(67531, dict(stage, sites=[dict(site, **bad)]))


if __name__ == '__main__':
    unittest.main()
