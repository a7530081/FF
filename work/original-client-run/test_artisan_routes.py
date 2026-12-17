"""Synthetic clients only. No window, process launch, user save or game sockets."""
import copy
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import artisan_routes as art
import event_flow as ef
import inventory_flow as inv
import quest_trial as trial
from bridge_front import BridgeConn

DATA = HERE.parents[1] / 'data/original-client'
ENV = dict(OF_SCENES_NEW='1', OF_DOH='1', OF_DOH_INTRO='1', OF_QUEST_TRIAL='',
           OF_UNLOCK_ROUTE_TRIAL='', OF_EXPANSION_QUEST_TRIAL='')


def slot(bag, index, item, qty):
    return dict(c=bag, s=index, item=item, qty=qty, hq=False, cond=30000, primary=bag != 2000)


def entry(qid, seq=255):
    return dict(quest=qid, seq=seq, slot=7, flags=0, acceptJob=7, vars=[0]*6)


class ArtisanRoutes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.routes = {q['questId']: q for q in json.loads(art._MANIFEST.read_bytes())['quests']}
        cls.tables = {z: ef.NpcTable.load_runtime(str(DATA), z) for z in (128, 129, 131, 132, 133)}
        with patch.dict(os.environ, ENV):
            cls.plans = ef.QuestPlans.load(str(DATA / 'quests/playable.json'))
            cls.added = trial.apply(cls.plans)

    def setUp(self):
        env = patch.dict(os.environ, ENV)
        env.start()
        self.addCleanup(env.stop)

    def make(self, qid, seq=0, *, leading=True, plans=None):
        route = self.routes[qid]
        row = next(s for s in route['steps'] if s['seq'] == seq)
        guild = self.plans.artisan_routes.routes[qid]['guild']
        mirror = ef.QuestMirror()
        mirror.apply_sync(dict(level=12, jobId=7, artisanEligible=[guild],
                               completed=[guild] if leading and qid != guild else [],
                               active=[entry(qid)] if seq else []))
        docs = trial.scene_docs(ef.sf.SceneDocs(str(DATA / 'quests/scenes')))
        f = ef.EventFlow(self.tables[row['territory']], plans or self.plans, mirror, scene_docs=docs)
        f.attune_position = list(row['position'])
        f.bag = inv.InventoryMirror(dict(gil=40, slots=[slot(2000, 0, 1, 40)]))
        f.unlock_inventory = lambda: f.bag
        return f, row

    @staticmethod
    def target(row):
        return (1 << 32) | row['instance']

    def begin(self, flow, qid, row):
        flow.attune_position = list(row['position'])
        self.assertIn(flow.table.by_instance[row['instance']], flow.table.visible(flow.mirror, flow.plans))
        start = flow.on_talk(self.target(row), qid)
        self.assertEqual([p[0] for p in start.packets], ['EventStart', 'EventPlay'], start.notes)
        self.assertFalse(start.rules)
        self.assertEqual(flow.open[qid].ctx['run'].cur, row['scenes'][0])

    def request(self, flow, qid, row):
        self.begin(flow, qid, row)
        scene, = row['scenes']
        args = [1, 0] if row['seq'] else [1]
        step = flow.on_scene_return(qid, scene, 0, args+[7, 9])
        self.assertFalse(step.finished, step.notes)
        self.assertFalse(step.packets)
        self.assertEqual(len(step.rules), 1, step.notes)
        expect = dict(type='quest-op', op=row['op'], questId=qid, npc=row['npc'],
                      instance=row['instance'], seq=row['seq'], scene=scene,
                      scenes=[scene], result=1, ctx=flow.open[qid].pending_ctx)
        if row['op'] == 'complete':
            expect['choice'] = -1 if row['seq'] else 0
        self.assertEqual(step.rules[0], expect)
        self.assertEqual(flow.open[qid].waiting, 'rules')
        self.assertFalse(flow.on_scene_return(qid, scene, 0, args+[7, 9]).rules)
        self.assertFalse(flow.on_talk(self.target(row), qid).rules)
        self.assertEqual(flow.open[qid].pending_ctx, expect['ctx'])
        return step.rules[0]

    def reply(self, request):
        qid, op = request['questId'], request['op']
        guild = self.routes[qid]['kind'] == 'guild-join'
        report = request['seq'] == 255
        reward = None
        if report:
            expected = self.plans.get(qid)['rewards']
            items = [dict(item=i['itemId'], qty=i['count']) for i in expected['items']]
            changed = [slot(3500 if i == 0 else 0, 0, d['item'], d['qty']) for i, d in enumerate(items)]
            total = expected['gil'] + 40
            if expected['gil']:
                changed.append(slot(2000, 0, 1, total))
            loot = dict(type='inv-loot', source='quest', bnpcName=0, accepted=True, reason=None,
                        drops=items, changed=changed, itemLevel=0, gil=total)
            reward = dict(exp=0, gil=expected['gil'], items=items, loot=loot)
        return dict(type='quest-result', ctx=request['ctx'], op=op, questId=qid, accepted=True,
                    reason=None, slot=-1 if guild else 7, entry=entry(qid) if op == 'accept' else None,
                    cleared=report, completeFlag=op == 'complete', reward=reward, updated=[])

    def deliver(self, f, msg):
        steps = []
        bridge = SimpleNamespace(evflow=f, link=None, inv_mirror=f.bag, _events_apply=steps.append,
                                 _events_spawn=lambda: None)
        BridgeConn._events_rules(bridge, msg)
        self.assertEqual(len(steps), 1)
        return steps[0]

    def test_authentic_placements_and_complete_journals(self):
        self.assertEqual(self.added, list(art.ALLOWED))
        total = tools = 0
        for guild, intro in zip(art.ALLOWED[::2], art.ALLOWED[1::2]):
            f, row = self.make(guild)
            self.assertFalse(ef._available(f.plans, f.mirror, intro))
            for qid in (guild, intro):
                for row in self.routes[qid]['steps']:
                    with self.subTest(qid=qid, seq=row['seq']):
                        before = copy.deepcopy(f.bag.slots)
                        msg = self.reply(self.request(f, qid, row))
                        self.assertEqual(f.bag.slots, before)
                        step = self.deliver(f, msg)
                        self.assertFalse(step.ignored_reply)
                        self.assertEqual(step.finished, [qid], step.notes)
                        self.assertEqual(sum(p[0] == 'EventFinish' for p in step.packets), 1)
                        self.assertNotIn(qid, f.open)
                        if qid == guild:
                            self.assertNotIn('UpdateQuest', [p[0] for p in step.packets])
                            self.assertIn(guild, f.mirror.completed)
                            self.assertTrue(ef._available(f.plans, f.mirror, intro))
                        elif row['seq'] == 0:
                            self.assertEqual(f.mirror.active[intro]['seq'], 255)
                            self.assertNotIn(intro, f.mirror.completed)
                        else:
                            self.assertIn(intro, f.mirror.completed)
                            self.assertNotIn(intro, f.mirror.active)
                            self.assertEqual(f.bag.gil, 40+f.plans.get(intro)['rewards']['gil'])
                            self.assertEqual(f.bag.slots[3500, 0]['item'], msg['reward']['items'][0]['item'])
                            if intro == 66643:
                                self.assertEqual(row['scenes'], [2])
                                self.assertEqual((f.bag.slots[0, 0]['item'], f.bag.slots[0, 0]['qty']), (2585, 99))
                            tools += 1
                        self.assertTrue(self.deliver(f, msg).ignored_reply)
                        self.assertFalse(f.plans.artisan_routes.sync_inventory(f, msg))
                        total += 1
            self.assertEqual(f.mirror.completed, {guild, intro})
        self.assertEqual((total, tools), (33, 11))

    def test_questhost_sample_fisher(self):
        # Shape from the offline QuestHost.ResultMessage fixture. Use the pending
        # context per step, never infer the tool slot from the occupation number.
        f, _ = self.make(66670)
        f.bag = inv.InventoryMirror(dict(gil=920, slots=[slot(2000, 0, 1, 920)]))
        log = dict(quest=66643, slot=0, flags=0, acceptJob=7, seq=255, vars=[0]*6,
                   counters={}, reportEmoteConfirmed=False)
        items = [dict(item=2571, qty=1), dict(item=2585, qty=99)]
        loot = dict(type='inv-loot', source='quest', bnpcName=0, accepted=True, reason=None,
                    drops=items, changed=[slot(3500, 10, 2571, 1), slot(0, 0, 2585, 99)],
                    itemLevel=0, gil=920)
        reward = dict(exp=48, gil=0, items=items, loot=loot)
        replies = [dict(op='complete', questId=66670, slot=-1, entry=None, cleared=False,
                        completeFlag=True, reward=None),
                   dict(op='accept', questId=66643, slot=0, entry=log, cleared=False,
                        completeFlag=False, reward=None),
                   dict(op='complete', questId=66643, slot=0, entry=None, cleared=True,
                        completeFlag=True, reward=reward)]
        for receipt in replies:
            qid = receipt['questId']
            row = self.routes[qid]['steps'][int(receipt['cleared'])]
            request = self.request(f, qid, row)
            response = dict(receipt, type='quest-result', ctx=request['ctx'], accepted=True,
                            updated=[], reason=None)
            self.assertEqual(self.deliver(f, response).finished, [qid])
        self.assertEqual(f.mirror.completed, {66670, 66643})
        self.assertFalse(f.mirror.active)
        self.assertEqual(f.bag.gil, 920)
        self.assertEqual(f.bag.slots[3500, 10], loot['changed'][0])
        self.assertEqual(f.bag.slots[0, 0], loot['changed'][1])
        self.assertFalse(ef._available(f.plans, f.mirror, 66643))

    def test_bridge_spawn_rechecks_instance_and_actor(self):
        qid = 65720
        row = self.routes[qid]['steps'][0]
        mirror = ef.QuestMirror()
        mirror.apply_sync(dict(level=12, jobId=7, artisanEligible=[qid]))
        bridge = SimpleNamespace(a=SimpleNamespace(territory=row['territory']), link=None, evmirror=mirror,
                                 inv_mirror=inv.InventoryMirror(dict(slots=[])), L=lambda _: None)
        with patch.dict(os.environ, OF_NPC_SPAWN='1', OF_QUEST_SCENE_FLAGS='1'):
            flow = BridgeConn._events_build(bridge)
            self.assertIs(flow.unlock_inventory(), bridge.inv_mirror)
            flow.attune_position = list(row['position'])
            x, _, z = flow.attune_position
            ef.spawn_batch(flow.table, mirror, ef.SimpleAlloc(), plans=flow.plans, origin=(x, z), radius=.1)
            key = ('npc', row['instance'])
            actor = flow.table.entity_of[key]
            for mapping, index in ((flow.table.entity_of, key), (flow.table.spawned, actor)):
                self.assertFalse(flow.on_talk(actor, qid).finished)
                original = mapping.pop(index)
                cancelled = flow.on_scene_return(qid, 0, 0, [1, 0, 0])
                self.assertEqual(cancelled.finished, [qid])
                self.assertFalse(cancelled.rules)
                mapping[index] = original
            self.assertEqual(flow.on_talk((1 << 32) | actor, qid).finished, [qid])
            self.assertFalse(flow.on_talk(actor, qid).finished)
            rule, = flow.on_scene_return(qid, 0, 0, [1, 0, 0]).rules
            self.assertEqual((rule['npc'], rule['instance']), (row['npc'], row['instance']))

    def test_disabled_and_legacy_selection(self):
        for name in ENV:
            if name in art._SWITCHES:
                with patch.dict(os.environ, {name: ''}):
                    self.assertFalse(trial.enabled())
                    self.assertFalse(trial.apply(ef.QuestPlans(dict(quests=[]))))
        with patch.dict(os.environ, OF_QUEST_TRIAL='65720,65674,65643,65879,66670'):
            self.assertEqual(trial.ids(), [65643, 65879])
        loose = {int(p.stem) for p in (DATA/'quests/trial').glob('*.json') if p.stem.isdecimal()}
        self.assertFalse(set(art.ALLOWED) & loose)
        with patch.dict(os.environ, OF_EXPANSION_QUEST_TRIAL='67136', OF_UNLOCK_ROUTE_TRIAL='66957',
                        OF_E27_GLAMOUR='1', OF_QUEST_ALLOW_HANDOVER='1', OF_QUEST_VARS='1'):
            plans = ef.QuestPlans(dict(quests=[]))
            self.assertEqual(trial.apply(plans), [67136, 66957, *art.ALLOWED])
            f, row = self.make(65720, plans=plans)
            self.assertEqual(self.deliver(f, self.reply(self.request(f, 65720, row))).finished, [65720])

    def test_real_trial_selection_is_independent_of_introductions(self):
        handins = {q['quest'] for q in json.loads((DATA/'systems/doh-stage1/stage1.json').read_bytes())['quests']
                   if q['kind'] == 'item-hand-over'}
        self.assertEqual(len(handins), 33)
        for flag in ('', '1'):
            with patch.dict(os.environ, OF_QUEST_TRIAL='65643,65949', OF_DOH_INTRO=flag, OF_DOH_HANDIN='1'):
                plans = ef.QuestPlans.load(str(DATA / 'quests/playable.json'))
                self.assertEqual(trial.ids(), [65643, 65949])
                added = trial.apply(plans)
                self.assertEqual(set(added), {65643, 65949} | (set(art.ALLOWED) if flag else set()))
                self.assertTrue(all(plans.get(q) is not None for q in (65643, 65949)))
                self.assertFalse(handins.intersection(plans.quests))
                self.assertEqual(hasattr(plans, 'artisan_routes'), bool(flag))
                self.assertFalse(trial.apply(plans))

    def test_relog_keeps_turn_in_and_drops_the_join(self):
        f, row = self.make(66643, 255)
        f.mirror.apply_sync(dict(level=12, jobId=7, artisanEligible=[66670], completed=[66670],
                                active=[entry(66643)]))
        self.assertFalse(ef._available(f.plans, f.mirror, 66670))
        self.assertFalse(ef._available(f.plans, f.mirror, 66643))
        self.assertEqual(f.on_talk(self.target(row), 66643).finished, [])
        wrong = f.on_scene_return(66643, 1, 0, [1, 0, 0])
        self.assertFalse(wrong.rules)
        self.assertEqual(wrong.finished, [66643])
        self.assertEqual(self.deliver(f, self.reply(self.request(f, 66643, row))).finished, [66643])
        f.mirror.apply_sync(dict(level=12, jobId=7, artisanEligible=[], completed=[66670, 66643]))
        self.assertEqual(f.on_talk(self.target(row), 66643).finished, [66643])
        self.assertEqual(f.bag.slots[0, 0]['qty'], 99)

    def test_ledger_proof_is_required_for_offers(self):
        for value in (None, False, [], ['65720'], [True, 65720], [66670]):
            f, row = self.make(65720)
            f.mirror.apply_sync(dict(level=90, jobId=7, artisanEligible=value))
            self.assertFalse(ef._available(f.plans, f.mirror, 65720))
            self.assertEqual(f.on_talk(self.target(row), 65720).finished, [65720])
        f, row = self.make(65674, leading=False)
        self.assertFalse(ef._available(f.plans, f.mirror, 65674))
        self.assertEqual(f.on_talk(self.target(row), 65674).finished, [65674])
        f, row = self.make(65674, 255)
        self.begin(f, 65674, row)
        f.mirror.artisan_eligible.clear()
        self.assertFalse(f.on_scene_return(65674, 1, 0, [1, 0, 0, 0]).rules)

    def test_cancel_wrong_scene_and_aborted_params(self):
        for qid in art.ALLOWED:
            for row in self.routes[qid]['steps']:
                for scene, status, params in [(row['scenes'][0], 0, [0, 0, 0]),
                                               (row['scenes'][0], 1, object()),
                                               (99, 0, [1, 0, 0]), (row['scenes'][0], 0, [1, 0]),
                                               (row['scenes'][0], 0, [True, 7, 9])]:
                    f, _ = self.make(qid, row['seq'])
                    self.begin(f, qid, row)
                    step = f.on_scene_return(qid, scene, status, params)
                    self.assertFalse(step.rules, (qid, scene, params))
                    self.assertEqual(step.finished, [qid])
                    self.assertEqual([p[0] for p in step.packets], ['EventFinish'])
                    self.assertFalse(any('flow error' in n for n in step.notes))

    def test_site_and_npc_role_rechecked_at_return(self):
        qid = 66643
        for fault in ('movement', 'wrong-zone', 'stage', 'role', 'invalid-position', 'inactive'):
            f, row = self.make(qid, 255)
            f.table = copy.deepcopy(f.table)
            self.begin(f, qid, row)
            if fault == 'movement':
                f.attune_position[1] += 6.01
            elif fault == 'wrong-zone':
                f.table.territory = 128
            elif fault == 'stage':
                f.mirror.active[qid]['seq'] = 1
            elif fault == 'role':
                actor = f.table.by_instance[row['instance']]
                next(h for h in actor['handlers'] if h.get('questId') == qid)['role'] = 'issuer'
            elif fault == 'invalid-position':
                f.attune_position[0] = float('nan')
            else:
                f.mirror.active.clear()
            denied = f.on_scene_return(qid, 2, 0, [1, 0, 0, 0])
            self.assertFalse(denied.rules)
            self.assertEqual(denied.finished, [qid])

    def test_malformed_or_duplicate_host_response(self):
        for qid in (65720, 65674, 66643):
            for row in self.routes[qid]['steps']:
                f, _ = self.make(qid, row['seq'])
                receipt = self.reply(self.request(f, qid, row))
                old = copy.deepcopy((f.bag.slots, f.mirror.completed, f.mirror.active))
                for field, value in [('ctx', -1), ('slot', 30), ('questId', 65539), ('updated', [entry(65539)]),
                                     ('accepted', 1), ('op', 'grant'), ('completeFlag', not receipt['completeFlag'])]:
                    response = dict(receipt, **{field: value})
                    self.assertTrue(self.deliver(f, response).ignored_reply, (qid, field))
                    self.assertEqual(old, (f.bag.slots, f.mirror.completed, f.mirror.active))
                self.assertEqual(self.deliver(f, receipt).finished, [qid])
                self.assertTrue(self.deliver(f, receipt).ignored_reply)

    def test_host_refusal_no_credit(self):
        for qid, seq in ((65720, 0), (65674, 0), (65674, 255)):
            f, row = self.make(qid, seq)
            request = self.request(f, qid, row)
            reply = dict(type='quest-result', ctx=request['ctx'], questId=qid, op=request['op'], accepted=False,
                         reason='unverified', entry=None, updated=[], cleared=False, completeFlag=False, reward=None)
            before = copy.deepcopy((f.bag.slots, f.mirror.active, f.mirror.completed))
            step = self.deliver(f, reply)
            self.assertEqual(step.finished, [qid])
            self.assertEqual(before, (f.bag.slots, f.mirror.active, f.mirror.completed))

    def test_reward_fields_and_inventory_consolidation(self):
        f, row = self.make(66643, 255)
        f.bag.slots[0, 0] = slot(0, 0, 2585, 5)
        receipt = self.reply(self.request(f, 66643, row))
        changed = receipt['reward']['loot']['changed']
        self.assertTrue(self.deliver(f, receipt).ignored_reply)
        changed[1]['qty'] += 5
        for field, value in [('c', 1000), ('s', 100), ('item', 2586), ('qty', 103), ('hq', True)]:
            bad = copy.deepcopy(receipt)
            bad['reward']['loot']['changed'][1][field] = value
            self.assertTrue(self.deliver(f, bad).ignored_reply)
            self.assertEqual(f.bag.slots[0, 0]['qty'], 5)
        self.assertEqual(self.deliver(f, receipt).finished, [66643])
        self.assertEqual(f.bag.slots[0, 0]['qty'], 104)
        # A late duplicate may not overwrite a more recent inventory update.
        f.bag.slots[0, 0]['qty'] = 103
        self.assertTrue(self.deliver(f, receipt).ignored_reply)
        self.assertEqual(f.bag.slots[0, 0]['qty'], 103)

    def test_reward_rejects_unavailable_inventory_or_inconsistent_totals(self):
        f, row = self.make(65674, 255)
        f.bag = None
        self.assertEqual(f.on_talk(self.target(row), 65674).finished, [65674])
        f, row = self.make(65674, 255)
        receipt = self.reply(self.request(f, 65674, row))
        old = copy.deepcopy(f.bag.slots)
        for case in ('gil', 'tool-quantity', 'condition', 'drop', 'exp', 'loot', 'duplicate'):
            candidate = copy.deepcopy(receipt)
            reward = candidate['reward']
            loot = reward['loot']
            if case == 'gil':
                loot['gil'] += 3
                loot['changed'][-1]['qty'] += 3
            elif case == 'tool-quantity':
                f.bag.slots[3500, 0] = slot(3500, 0, loot['changed'][0]['item'], 1)
                loot['changed'][0]['qty'] = 2
            elif case == 'condition':
                loot['changed'][0]['cond'] = '30'
            elif case == 'drop':
                reward['items'][0]['qty'] = True
            elif case == 'exp':
                reward['exp'] = -1
            elif case == 'loot':
                del reward['loot']
            else:
                loot['changed'].append(dict(loot['changed'][0]))
            self.assertTrue(self.deliver(f, candidate).ignored_reply, case)
            self.assertIn(65674, f.mirror.active)
            if case == 'tool-quantity':
                self.assertEqual(f.bag.slots.pop((3500, 0))['qty'], 1)
            self.assertEqual(f.bag.slots, old)
        self.assertEqual(self.deliver(f, receipt).finished, [65674])

    def test_no_overlay_on_damaged_or_colliding_sources(self):
        for failure in ('manifest', 'scene', 'collision', 'npc'):
            plans = ef.QuestPlans(dict(quests=[]))
            if failure == 'collision':
                plans.quests[65720] = dict(untouched=True)
            original = art._read
            def read(path):
                if failure == 'manifest' and path == art._MANIFEST:
                    return b'{}'
                if failure == 'scene' and 'scenes' in path.parts and path.stem == '66643':
                    return b'{}'
                if failure == 'npc' and 'npcs' in path.parts and path.stem == '132':
                    return b'{"npcs": []}'
                return original(path)
            with patch.object(art, '_read', read):
                self.assertFalse(art.apply(plans, lambda _: None))
                self.assertFalse(hasattr(plans, 'artisan_routes'))
                self.assertEqual(plans.quests, {65720: {'untouched': True}} if failure == 'collision' else {})


if __name__ == '__main__':
    unittest.main()
