"""Offline appearance route checks with local sources, synthetic journal entries and a fake bag."""
import copy
import json
import os
from pathlib import Path
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import event_flow as ef
import inventory_flow as inventory
import quest_trial as trial
import unlock_routes as unlock

CLIENT = HERE.parents[1] / 'data/original-client'
IDS = (66957, 68553, 66235)
ENV = dict(OF_SCENES_NEW='1', OF_E27_GLAMOUR='1', OF_QUEST_ALLOW_HANDOVER='1', OF_QUEST_VARS='1',
           OF_QUEST_VARS_SEED='on', OF_QUEST_TRIAL='', OF_EXPANSION_QUEST_TRIAL='',
           OF_UNLOCK_ROUTE_TRIAL=','.join(map(str, IDS)))


def journal(q, seq):
    held = (q, seq) in ((66957, 1), (68553, 255))
    return dict(quest=q, slot=3, seq=seq, flags=0, acceptJob=8, vars=[0, 16 if held else 0, 0, 0, 0, 0])


def slot(s, item=4745, qty=2, c=0, hq=False):
    return dict(c=c, s=s, item=item, qty=qty, hq=hq, cond=0, primary=0)


class UnlockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.routes = {q['questId']: q for q in json.loads(unlock._MANIFEST.read_bytes())['quests']}
        cls.tables = {t: ef.NpcTable.load_runtime(str(CLIENT), t) for t in (140, 156)}
        with patch.dict(os.environ, ENV):
            cls.plans = ef.QuestPlans.load(str(CLIENT / 'quests/playable.json'))
            cls.added = trial.apply(cls.plans)

    def setUp(self):
        env = patch.dict(os.environ, ENV)
        env.start()
        self.addCleanup(env.stop)

    def flow(self, q, ix=0, inventory_slots=None, plans=None):
        route = self.routes[q]
        row = route['steps'][ix]
        mirror = ef.QuestMirror()
        mirror.level, mirror.job_id = 15, 8  # Category 1 includes crafting classes.
        if row['seq']:
            mirror.apply_entry(journal(q, row['seq']))
        docs = trial.scene_docs(ef.sf.SceneDocs(str(CLIENT / 'quests/scenes')))
        f = ef.EventFlow(self.tables[row['territory']], plans or self.plans, mirror, scene_docs=docs)
        f.attune_position = list(row['position'])
        f.inventory = inventory.InventoryMirror(dict(slots=[slot(0)] if inventory_slots is None else inventory_slots))
        f.unlock_inventory = lambda: f.inventory
        return f, row

    @staticmethod
    def target(row):
        return (1 << 32) | row['instance']

    def start(self, f, q, row):
        f.attune_position = list(row['position'])
        self.assertIn(f.table.by_instance[row['instance']], f.table.visible(f.mirror, f.plans))
        start = f.on_talk(self.target(row), q)
        self.assertEqual([p[0] for p in start.packets], ['EventStart', 'EventPlay'], start.notes)
        self.assertFalse(start.rules)
        self.assertEqual(f.open[q].ctx['run'].cur, row['scenes'][0])

    def request(self, f, q, row):
        self.start(f, q, row)
        for i, scene in enumerate(row['scenes']):
            role = f.open[q].ctx['run'].by_scene[scene]['role']
            args = [1] if role in ('offer', 'item-hand-over') else [1, 0] if role == 'reward' else []
            step = f.on_scene_return(q, scene, 0, args + [7, 9])
            self.assertFalse(step.finished, step.notes)
            if i+1 < len(row['scenes']):
                self.assertEqual([p[0] for p in step.packets], ['EventPlay'])
                self.assertEqual(f.open[q].ctx['run'].cur, row['scenes'][i+1])
                self.assertFalse(step.rules)
        self.assertEqual(len(step.rules), 1, step.notes)
        rule, = step.rules
        expected = dict(type='quest-op', questId=q, seq=row['seq'], npc=row['npc'], instance=row['instance'],
                        scene=row['scenes'][-1], scenes=row['scenes'], op=row['op'], result=1, ctx=f.open[q].pending_ctx)
        if row['op'] == 'complete':
            expected['choice'] = -1
        if row['eventItem']:
            expected['eventItem'] = row['eventItem']
        if row['item']:
            expected.update(item=4745, qty=1)
        self.assertEqual(rule, expected)
        self.assertEqual(f.open[q].waiting, 'rules')
        self.assertFalse(step.packets)
        return rule

    def reply(self, request):
        q = request['questId']
        done = request['op'] == 'complete'
        seq = self.plans.next_seq(q, request['seq'])
        reward = None
        if done:
            drops = [dict(item=i['itemId'], qty=i['count']) for i in self.plans.get(q)['rewards']['items']]
            changed = [slot(k+1, **d) for k, d in enumerate(drops)]
            if q == 66235:
                changed.append(slot(0, qty=1))
            reward = dict(items=drops, loot=dict(type='inv-loot', source='quest', accepted=True, drops=drops,
                                                  changed=changed, itemLevel=0))
        return dict(type='quest-result', questId=q, ctx=request['ctx'], op=request['op'], accepted=True,
                    slot=3, entry=None if done else journal(q, seq), cleared=done, completeFlag=done, reward=reward)

    def test_switches_and_catalog_boundaries(self):
        self.assertEqual(self.added, list(IDS))
        self.assertEqual(self.plans.unlock_routes.routes, self.routes)
        for key in ('OF_SCENES_NEW', 'OF_E27_GLAMOUR', 'OF_QUEST_ALLOW_HANDOVER', 'OF_QUEST_VARS', 'OF_UNLOCK_ROUTE_TRIAL'):
            with patch.dict(os.environ, {key: ''}):
                self.assertFalse(trial.enabled())
                self.assertEqual(trial.apply(ef.QuestPlans(dict(quests=[]))), [])
        with patch.dict(os.environ, OF_QUEST_VARS_SEED='off'):
            self.assertFalse(trial.enabled())
        for value in ('all', '66957,', '66957, 66957', '66957,66958', '68554', '066235', '６６２３５'):
            with patch.dict(os.environ, OF_UNLOCK_ROUTE_TRIAL=value, OF_QUEST_TRIAL='66957,68553,66235'):
                self.assertFalse(trial.enabled())
                self.assertFalse(trial.ids())
        with patch.object(unlock, '_DIGEST', '0'*64):
            original = ef.QuestPlans(dict(quests=[]))
            self.assertFalse(trial.apply(original))
            self.assertFalse(original.quests)
        with patch.dict(os.environ, OF_UNLOCK_ROUTE_TRIAL=' 68553 ', OF_EXPANSION_QUEST_TRIAL='67136'):
            both = ef.QuestPlans(dict(quests=[]))
            self.assertEqual(trial.apply(both), [67136, 68553])
            self.assertNotIn(66957, both.unlock_routes)
            with patch.dict(os.environ, OF_UNLOCK_ROUTE_TRIAL='66957'):
                self.assertFalse(trial.apply(both))
                self.assertIn(68553, both.unlock_routes)
                self.assertNotIn(66957, both.quests)
            f, row = self.flow(68553, plans=both)
            reply = self.reply(self.request(f, 68553, row))
            self.assertEqual(f.on_rules(reply).finished, [68553])

    def test_all_three_chains_and_inventory_updates(self):
        steps = count = 0
        for q in IDS:
            f, _ = self.flow(q)
            for row in self.routes[q]['steps']:
                with self.subTest(q=q, seq=row['seq']):
                    before = copy.deepcopy(f.inventory.slots)
                    request = self.request(f, q, row)
                    self.assertEqual(before, f.inventory.slots)
                    self.assertFalse(f.on_talk(self.target(row), q).rules)
                    self.assertFalse(f.on_scene_return(q, request['scene'], 0, [1, 0, 0]).rules)
                    self.assertEqual(f.open[q].pending_ctx, request['ctx'])
                    reply = self.reply(request)
                    step = f.on_rules(reply)
                    self.assertEqual(step.finished, [q], step.notes)
                    self.assertEqual(sum(p[0] == 'EventFinish' for p in step.packets), 1)
                    if row['op'] == 'complete':
                        self.assertIn(q, f.mirror.completed)
                        self.assertNotIn(q, f.mirror.active)
                        self.assertFalse(f.plans.unlock_routes.sync_inventory(f, dict(reply)))
                        self.assertTrue(f.plans.unlock_routes.sync_inventory(f, reply))
                        self.assertEqual(f.inventory.slots[0, 0]['qty'], 1 if q == 66235 else 2)
                        self.assertFalse(f.plans.unlock_routes.sync_inventory(f, reply))
                    else:
                        self.assertEqual(f.mirror.active[q]['vars'], reply['entry']['vars'])
                        self.assertFalse(f.plans.unlock_routes.sync_inventory(f, reply))
                    self.assertTrue(f.on_rules(reply).ignored_reply)
                    self.assertFalse(f.plans.unlock_routes.sync_inventory(f, reply))
                    steps += 1
                    count += len(row['scenes'])
        self.assertEqual((steps, count), (8, 13))

    def test_conditional_shared_issuer_and_mutual_exclusion(self):
        with patch.dict(os.environ, OF_UNLOCK_ROUTE_TRIAL='68553'):
            f, row = self.flow(68553)
            npc = f.table.by_instance[row['instance']]
            visible = lambda: npc in f.table.visible(f.mirror, f.plans)
            self.assertEqual(npc['spawn']['questIds'], [68554])
            self.assertTrue(visible())
            f.mirror.level = 14
            self.assertFalse(visible())
            f.mirror.level = 15
            f.mirror.apply_entry(journal(68553, 1))
            self.assertFalse(visible())
            f.mirror.apply_entry(journal(68553, 255))
            self.assertTrue(visible())
            f.mirror.active.clear()
            f.mirror.completed.add(66957)
            self.assertFalse(visible())
            f.mirror.apply_entry(journal(68554, 1))
            self.assertTrue(visible())  # existing visibility is untouched
            self.assertEqual(npc['spawn']['questIds'], [68554])
        for q, other in [(66957, 68553), (68553, 66957)]:
            for state in ('accepted', 'completed'):
                f, row = self.flow(q)
                if state == 'accepted':
                    f.mirror.apply_entry(journal(other, 1))
                else:
                    f.mirror.completed.add(other)
                self.assertFalse(ef._available(f.plans, f.mirror, q))
                denied = f.on_talk(self.target(row), q)
                self.assertEqual(denied.finished, [q])
                self.assertFalse(denied.rules)
        f, _ = self.flow(66235)
        f.mirror.completed.add(66957)
        self.assertTrue(ef._available(f.plans, f.mirror, 66235))

    def test_missing_native_handler_wrong_target_or_site(self):
        for bad in ('handler', 'role', 'distance', 'zone', 'target', 'position'):
            f, row = self.flow(68553)
            f.table = copy.deepcopy(f.table)
            actor = f.table.by_instance[row['instance']]
            link, = [h for h in actor['handlers'] if h.get('questId') == 68553]
            if bad == 'handler':
                link['handlerId'] = 68554
            elif bad == 'role':
                link['role'] = 'involved'
            elif bad == 'distance':
                f.attune_position[1] += 6.01
            elif bad == 'zone':
                f.table.territory = 156
            elif bad == 'position':
                actor['position'][0] += .03
            target = (1 << 32) | row['npc'] if bad == 'target' else self.target(row)
            step = f.on_talk(target, 68553)
            self.assertEqual(step.finished, [68553])
            self.assertFalse(step.rules)
            self.assertNotIn('EventPlay', [p[0] for p in step.packets])

    def test_trade_cancel_missing_or_stale_stages_never_settle(self):
        for q, ix in ((66957, 1), (68553, 2), (66235, 1)):
            for status, args in ((0, [0, 0, 0]), (0, [0, 0]), (0, [1]), (0, [1, 1, 0, 0]),
                                 (0, [True, 0, 0]), (0x32, object())):
                f, row = self.flow(q, ix)
                self.start(f, q, row)
                step = f.on_scene_return(q, row['scenes'][0], status, args)
                self.assertFalse(step.rules)
                self.assertEqual(step.finished, [q])
                self.assertFalse(any('flow error' in note for note in step.notes))
            for reason in ('skip', 'cancel', 'slot', 'switch', 'moved', 'item'):
                f, row = self.flow(q, ix)
                self.start(f, q, row)
                if reason != 'skip':
                    first = f.on_scene_return(q, row['scenes'][0], 0, [1, 0, 0])
                    self.assertFalse(first.rules)
                if reason == 'slot':
                    f.mirror.active[q]['slot'] += 1
                if reason == 'moved':
                    f.attune_position[2] += 7
                if reason == 'item':
                    if q == 66235:
                        f.inventory.slots.clear()
                    else:
                        f.mirror.active[q]['vars'][1] = 0
                args = [] if q == 66957 else [1, 0]
                with patch.dict(os.environ, {'OF_QUEST_VARS_SEED':'off'} if reason == 'switch' else {}):
                    last = f.on_scene_return(q, row['scenes'][1], 0x32 if reason == 'cancel' else 0, args + [0, 0])
                self.assertEqual(last.finished, [q], reason)
                self.assertFalse(last.rules)
                self.assertNotIn(q, f.mirror.completed)
                self.assertIn(q, f.mirror.active)

    def test_trade_source_and_seed_checked_at_entry_and_reply(self):
        for q, ix in ((66957, 0), (66957, 1), (68553, 0), (68553, 1), (66235, 0)):
            f, row = self.flow(q, ix)
            reply = self.reply(self.request(f, q, row))
            forged = copy.deepcopy(reply)
            forged['entry']['vars'][1] ^= 16
            self.assertTrue(f.on_rules(forged).ignored_reply)
            self.assertIn(q, f.open)
            self.assertEqual(f.on_rules(reply).finished, [q])
        for bag in ([], [slot(0, hq=True)], [slot(0, c=1000)], [slot(35)], [slot(0, qty=0)],
                    [slot(0, item=2002416)]):
            f, row = self.flow(66235, 1, bag)
            self.assertEqual(f.on_talk(self.target(row), 66235).finished, [66235])
        for q, ix in ((66957, 1), (68553, 2)):
            f, row = self.flow(q, ix, [slot(0, item=2001238 if q == 66957 else 2002416)])
            f.mirror.active[q]['vars'][1] = 0
            self.assertEqual(f.on_talk(self.target(row), q).finished, [q])

    def test_no_deduction_on_rejected_delayed_or_malformed_completion(self):
        q = 66235
        f, row = self.flow(q, 1)
        request = self.request(f, q, row)
        reply = self.reply(request)
        before = copy.deepcopy(f.inventory.slots)
        for key, value in [('ctx', 100), ('questId', 68553), ('slot', 5), ('completeFlag', False),
                           ('op', 'accept'), ('entry', journal(q, 255)), ('accepted', 1), ('reward', None)]:
            altered = dict(reply, **{key:value})
            self.assertTrue(f.on_rules(altered).ignored_reply)
            self.assertFalse(f.plans.unlock_routes.sync_inventory(f, altered))
        for field, value in [('drops', []), ('accepted', False), ('changed', [slot(0, qty=2)]),
                             ('changed', [slot(0, qty=0)]), ('changed', [slot(0, qty=1)]),
                             ('changed', [slot(35)]), ('source', 'coffer')]:
            altered = copy.deepcopy(reply)
            altered['reward']['loot'][field] = value
            self.assertTrue(f.on_rules(altered).ignored_reply)
            self.assertFalse(f.plans.unlock_routes.sync_inventory(f, altered))
        f.mirror.active[q]['vars'][1] = 16
        self.assertTrue(f.on_rules(reply).ignored_reply)
        f.mirror.active[q]['vars'][1] = 0
        rejected = dict(type='quest-result', op='complete', questId=q, ctx=request['ctx'],
                        accepted=False, reason='reward-bag-full')
        self.assertEqual(f.on_rules(rejected).finished, [q])
        self.assertTrue(f.on_rules(reply).ignored_reply)
        self.assertFalse(f.plans.unlock_routes.sync_inventory(f, reply))
        self.assertEqual(f.inventory.slots, before)
        self.assertIn(q, f.mirror.active)
        self.assertNotIn(q, f.mirror.completed)

    def test_optional_spawn_rechecks_both_maps_and_survives_no_fallback(self):
        from bridge_front import BridgeConn
        q = 68553
        row = self.routes[q]['steps'][0]
        mirror = ef.QuestMirror()
        mirror.level = 15
        bridge = SimpleNamespace(a=SimpleNamespace(territory=140), link=None, evmirror=mirror,
                                 inv_mirror=inventory.InventoryMirror(dict(slots=[])), L=lambda _: None)
        with patch.dict(os.environ, OF_NPC_SPAWN='1'):
            f = BridgeConn._events_build(bridge)
            self.assertIs(f.unlock_inventory(), bridge.inv_mirror)
            f.attune_position = row['position']
            x, _, z = f.attune_position
            ef.spawn_batch(f.table, mirror, ef.SimpleAlloc(), plans=f.plans, origin=(x, z), radius=.1)
            key = ('npc', row['instance'])
            actor = f.table.entity_of[key]
            self.assertFalse(f.on_talk(actor, q).finished)
            self.assertFalse(f.on_scene_return(q, 0, 0, [1, 0, 0]).rules)
            del f.table.entity_of[key]
            stale = f.on_scene_return(q, 1, 0, [0, 0])
            self.assertEqual(stale.finished, [q])
            self.assertFalse(stale.rules)
            f.table.entity_of[key] = actor
            self.assertEqual(f.on_talk((1 << 32) | actor, q).finished, [q])
            self.assertFalse(f.on_talk(actor, q).finished)
            f.on_scene_return(q, 0, 0, [1, 0, 0])
            rule, = f.on_scene_return(q, 1, 0, [0, 0]).rules
            self.assertEqual(rule['instance'], row['instance'])
            self.assertEqual(rule['npc'], row['npc'])

    def test_bridge_applies_same_slot_replacement_once(self):
        from bridge_front import BridgeConn
        q = 66235
        f, row = self.flow(q, 1, [slot(0, qty=1)])
        reply = self.reply(self.request(f, q, row))
        # Consuming the last bottle opens a slot for the first reward. There is
        # only one authoritative change for that slot, containing the new item.
        changed = reply['reward']['loot']['changed']
        changed.pop()
        changed[0]['s'] = 0
        steps = []
        bridge = SimpleNamespace(evflow=f, link=None, inv_mirror=f.inventory,
                                 _events_apply=steps.append, _events_spawn=lambda: None)
        BridgeConn._events_rules(bridge, reply)
        self.assertEqual(steps[0].finished, [q])
        self.assertEqual(f.inventory.slots[0, 0]['item'], 5735)
        self.assertEqual(f.inventory.slots[0, 0]['qty'], 3)
        f.inventory.slots[0, 0]['qty'] = 2
        BridgeConn._events_rules(bridge, reply)
        self.assertTrue(steps[1].ignored_reply)
        self.assertEqual(f.inventory.slots[0, 0]['qty'], 2)


if __name__ == '__main__':
    unittest.main()
