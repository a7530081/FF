"""Offline multi-target MSQ tests. Real placement tables, in-memory journal and host replies."""
from copy import deepcopy
from functools import lru_cache
import os
from pathlib import Path
import struct
import sys
from types import SimpleNamespace
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_msq_runtime import SWITCHES, answered, click, ev, placement, rt, stage_flow, station_flow


# One group of five recruits and one group of three event objects. Use the
# placements themselves, not the nearby Level 51 objective map markers.
CASES = {
    68173: (1, 255, 635, 60, 67997, 'talk', [(1021168+i, 6840320+i, 2+i) for i in range(5)]),
    69304: (3, 4, 813, 80, 69303, 'interact', [(2010278+2*i, 8260365+i, 16+2*i) for i in range(3)]),
}


@lru_cache(maxsize=2)
def rows(zone):
    return placement(zone).doc


def fixture(q=68173, counter='UI8AL'):
    seq, nxt, zone, level, prior, op, targets = CASES[q]
    table = ev.NpcTable(rows(zone))
    npc = op == 'talk'
    objects = {r['instanceId']: r for r in table.doc.get('eobjs', [])}
    sites = []
    for actor, instance, scene in targets:
        row = (table.by_instance if npc else objects)[instance]
        sites.append(dict(kind='npc' if npc else 'eobj', actor=actor, instance=instance, territory=zone,
                          position=list(row['position']), scenes=[scene], clips=[], fade=False))
    stage = dict(seq=seq, op=op, sites=sites, counter=counter, block='')
    rt._validate_stage(q, stage)
    route = dict(id=q, name='fixture', level=level, previous=[prior], checks=[], clears=[],
                 steps=[stage, dict(seq=nxt, op='blocked', sites=[], block='fixture')],
                 rewards=dict(items=[], optional=[], gil=0, expFactor=0))
    plans = ev.QuestPlans(dict(quests=[rt._plan(route)]), scenes_new=True)
    plans.msq_runtime = rt.MsqRuntime({q: route})
    return stage_flow(plans, table, q, seq), sites


class MultiTargetTests(unittest.TestCase):
    def setUp(self):
        env = mock.patch.dict(os.environ, SWITCHES, clear=True)
        env.start()
        self.addCleanup(env.stop)

    def request(self, flow, q, site, target=None):
        flow.attune_position = tuple(site['position'])
        target = target or ((1 << 32) | site['instance'])
        start = flow.on_client(766, struct.pack('<QII', target, q, 0))
        self.assertEqual([p[0] for p in start.packets], ['EventStart', 'EventPlay'], start.notes)
        self.assertFalse(start.rules)
        n, = site['scenes']
        self.assertEqual(struct.unpack_from('<QIH', start.packets[1][2]), (target, q, n))
        step = flow.on_client(710, struct.pack('<IHBBII', q, n, 0, 2, 0, 0))
        req, = step.rules
        expected = dict(type='quest-op', op=CASES[q][5], questId=q, seq=CASES[q][0], ctx=req['ctx'],
                        npc=0, instance=site['instance'], scene=n, scenes=[n], result=1)
        expected[site['kind']] = site['actor']
        self.assertEqual(req, expected)
        self.assertFalse(step.packets)
        return req

    def reject_click(self, flow, q, site):
        flow.attune_position = tuple(site['position'])
        step = click(flow, q, site)
        self.assertEqual([p[0] for p in step.packets], ['EventStart', 'EventFinish'])
        self.assertFalse(step.rules or flow.open)
        self.assertFalse(flow.on_scene_return(q, site['scenes'][0], 0, [0, 0]).rules)

    def test_unordered_npc_progress_and_login(self):
        q = 68173
        for counter, unit in (('UI8AL', 1), ('UI8AH', 16)):
            with self.subTest(counter=counter):
                flow, sites = fixture(q, counter)
                done = []
                for i in (3, 2, 4, 0, 1):
                    site = sites[i]
                    self.assertIn(flow.table.by_instance[site['instance']], flow.table.visible(flow.mirror, flow.plans))
                    msg = answered(flow, self.request(flow, q, site))
                    done.append(site['instance'])
                    result = flow.on_rules(msg)
                    self.assertEqual(result.finished, [q], result.notes)
                    self.assertTrue(flow.on_rules(msg).ignored_reply)
                    payload, = [p[2] for p in result.packets if p[0] == 'UpdateQuest']
                    active = flow.mirror.active[q]
                    if len(done) < len(sites):
                        self.assertEqual(active['seq'], 1)
                        self.assertEqual(active['batchSeen'], sorted(done))
                        self.assertEqual(payload[14:20], bytes([unit*len(done)]) + bytes(5))
                        self.assertNotIn(flow.table.by_instance[site['instance']], flow.table.visible(flow.mirror, flow.plans))
                        if len(done) == 2:
                            flow, sites = fixture(q, counter)
                            flow.mirror.apply_sync(dict(jobId=19, level=60, completed=[67997], active=[msg['entry']]))
                            msg['entry']['batchSeen'].clear()
                            self.assertEqual(flow.mirror.active[q]['batchSeen'], sorted(done))
                            self.assertEqual(flow.mirror.login_packets()[0][2][26:32], payload[14:20])
                        self.reject_click(flow, q, site)
                    else:
                        self.assertEqual(active['seq'], 255)
                        self.assertNotIn('batchSeen', active)
                        self.assertEqual(payload[14:20], bytes(6))

    def test_objects_spawn_click_retire_and_do_not_return(self):
        q = 69304
        flow, sites = fixture(q)
        front = SimpleNamespace(evflow=flow, a=SimpleNamespace(territory=813), in_world=True,
                                zoning=False, next_id=0x40000030, free=[14, 15, 16],
                                c=mock.Mock(), L=mock.Mock(), send=mock.Mock())
        self.assertEqual(station_flow.spawn_objects(front), 3, front.L.call_args_list)
        self.assertEqual(station_flow.spawn_objects(front), 0)
        for completed, i in enumerate((2, 0, 1), 1):
            site = sites[i]
            key = 'eobj', site['instance']
            aid = flow.table.entity_of[key]
            msg = answered(flow, self.request(flow, q, site, aid))
            self.assertEqual(flow.on_rules(msg).finished, [q])
            self.assertEqual(station_flow.spawn_objects(front), 0)
            self.assertNotIn(key, flow.table.entity_of)
            self.assertNotIn(aid, flow.table.spawned)
            self.assertEqual(len(flow.table.msq_spawned), 3-completed)
            self.assertEqual(front.send.call_count, completed)
            self.reject_click(flow, q, site)
        self.assertEqual(flow.mirror.active[q]['seq'], 4)
        self.assertNotIn('batchSeen', flow.mirror.active[q])
        self.assertEqual(front.c.ipc.call_count, 3)

    def test_bad_reply_never_consumes_pending_step(self):
        q = 69304
        flow, sites = fixture(q)
        first = answered(flow, self.request(flow, q, sites[2]))
        self.assertEqual(flow.on_rules(first).finished, [q])
        good = answered(flow, self.request(flow, q, sites[0]))
        ids = [s['instance'] for s in sites]
        before = deepcopy(flow.mirror.active)
        for bad in (dict(seq=4, vars=[0]*6), dict(vars=[1]+[0]*5), dict(vars=[32]+[0]*5),
                    dict(vars=[2, 1, 0, 0, 0, 0]), dict(vars=[2.0]+[0]*5), dict(vars={'UI8AL': 2}),
                    dict(batchSeen=ids[:2]), dict(batchSeen=ids[1:]), dict(batchSeen=[ids[2], ids[0]]),
                    dict(batchSeen=[ids[2]]*2), dict(batchSeen=[1, ids[2]]), dict(batchSeen=None)):
            with self.subTest(bad=bad):
                reply = dict(good, entry=dict(good['entry'], **bad))
                self.assertTrue(flow.on_rules(reply).ignored_reply)
                self.assertEqual(flow.mirror.active, before)
        self.assertTrue(flow.on_rules(first).ignored_reply)
        self.assertEqual(flow.on_rules(good).finished, [q])
        last = answered(flow, self.request(flow, q, sites[1]))
        for bad in (dict(seq=3, batchSeen=ids, vars=[3]+[0]*5), dict(batchSeen=[]),
                    dict(batchSeen=ids), dict(vars=[3]+[0]*5), dict(seq=255)):
            self.assertTrue(flow.on_rules(dict(last, entry=dict(last['entry'], **bad))).ignored_reply)
        self.assertEqual(flow.on_rules(last).finished, [q])

    def test_login_spawns_only_unfinished_objects_and_preserves_shared_npc(self):
        flow, sites = fixture(69304)
        entry = answered(flow, self.request(flow, 69304, sites[1]))['entry']
        flow, sites = fixture(69304)
        flow.mirror.apply_sync(dict(jobId=19, level=80, completed=[69303], active=[entry]))
        front = SimpleNamespace(evflow=flow, a=SimpleNamespace(territory=813), in_world=True,
                                zoning=False, next_id=0x40000030, free=[14, 15, 16],
                                c=mock.Mock(), L=mock.Mock(), send=mock.Mock())
        self.assertEqual(station_flow.spawn_objects(front), 2)
        self.assertEqual(set(flow.table.msq_spawned), {sites[0]['instance'], sites[2]['instance']})
        self.reject_click(flow, 69304, sites[1])
        # Even when the optional base-layer spawner has questUses, it must
        # not resurrect an object owned by the multi-target stage.
        obj = next(r for r in flow.table.doc['eobjs'] if r['instanceId'] == sites[1]['instance'])
        flow.table.doc = dict(flow.table.doc, eobjs=[dict(obj, questUses=[dict(questId=69304)])])
        alloc = mock.Mock()
        ev.spawn_batch(flow.table, flow.mirror, alloc, plans=flow.plans, include_npcs=False, include_eobjs=True)
        alloc.take.assert_not_called()

        flow, sites = fixture(68173)
        msg = answered(flow, self.request(flow, 68173, sites[0]))
        self.assertEqual(flow.on_rules(msg).finished, [68173])
        n = flow.table.by_instance[sites[0]['instance']]
        ids = flow.plans.msq_runtime.visible_ids(flow.table, n, [68173, 12345], flow.mirror)
        self.assertEqual(ids, [12345])

    def test_invalid_login_snapshot_blocks_the_stage(self):
        q = 68173
        flow, sites = fixture(q)
        original = answered(flow, self.request(flow, q, sites[0]))['entry']
        del flow.open[q]
        for bad in (dict(batchSeen=[]), dict(batchSeen=None), dict(batchSeen=[1]), dict(batchSeen='invalid'),
                    dict(vars=[0]*6), dict(vars=[True]+[0]*5), dict(vars=[16]+[0]*5),
                    dict(batchSeen=[sites[0]['instance']]*2, vars=[2]+[0]*5)):
            flow.mirror.apply_entry(dict(original, **bad))
            self.reject_click(flow, q, sites[1])
        del original['batchSeen']
        flow.mirror.apply_entry(original)
        self.reject_click(flow, q, sites[1])

    def test_refused_and_stale_progress(self):
        q = 68173
        flow, sites = fixture(q)
        first = answered(flow, self.request(flow, q, sites[0]))
        refusal = dict(first, accepted=False, entry=None)
        self.assertEqual(flow.on_rules(refusal).finished, [q])
        self.assertNotIn('batchSeen', flow.mirror.active[q])
        pending = answered(flow, self.request(flow, q, sites[1]))
        flow.mirror.apply_entry(first['entry'])
        self.assertTrue(flow.on_rules(pending).ignored_reply)
        self.assertEqual(flow.mirror.active[q]['batchSeen'], [sites[0]['instance']])

    def test_scene_bound_to_chosen_object_and_distance(self):
        q = 69304
        for fault in ('remote', 'scene', 'moved', 'resync', 'cutscene'):
            with self.subTest(fault=fault):
                flow, sites = fixture(q)
                site = sites[1]
                if fault == 'remote':
                    self.assertEqual(click(flow, q, site).finished, [q])
                    continue
                if fault == 'cutscene':
                    site.update(scenes=[18, 19], clips=[19])
                flow.attune_position = site['position']
                self.assertFalse(click(flow, q, site).finished)
                if fault == 'moved':
                    flow.attune_position = sites[0]['position']
                if fault == 'resync':
                    flow.mirror.active[q].update(batchSeen=[sites[0]['instance']], vars=[1]+[0]*5)
                answer = flow.on_scene_return(q, 16 if fault == 'scene' else 18, 0, [0, 0])
                self.assertFalse(answer.rules)
                if fault == 'cutscene':
                    self.assertEqual([p[0] for p in answer.packets], ['EventPlay'])
                    req, = flow.on_scene_return(q, 19, 0, [0, 0]).rules
                    self.assertEqual((req['scenes'], req['cutsceneDone']), ([18, 19], [19]))
                else:
                    self.assertEqual(answer.finished, [q])

    def test_group_schema(self):
        flow, sites = fixture()
        stage = flow.plans.msq_runtime.stages[68173, 1]
        for bad in (dict(counter='UI8BL'), dict(counter=None), dict(sites=sites[:1]),
                    dict(sites=sites*2), dict(seq=0), dict(seq=255), dict(op='wait'),
                    dict(op='interact'), dict(block='closed')):
            with self.assertRaises(ValueError):
                rt._validate_stage(68173, dict(stage, **bad))
        for bad in (dict(actor=sites[1]['actor']), dict(instance=sites[1]['instance']),
                    dict(territory=813), dict(kind='eobj'), dict(position=[0, 0, float('nan')]),
                    dict(clips=[9])):
            with self.assertRaises(ValueError):
                rt._validate_stage(68173, dict(stage, sites=[dict(sites[0], **bad), *sites[1:]]))
        with self.assertRaises(ValueError):
            rt._validate_stage(68173, {k: v for k, v in stage.items() if k != 'counter'})


if __name__ == '__main__':
    unittest.main()
