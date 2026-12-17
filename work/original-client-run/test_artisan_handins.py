"""Replay only synthetic, already interpreted choices. Never drive a client, host or save."""
import copy
import itertools
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import artisan_handins as ah
import artisan_routes as art
import event_flow as ef
from inventory_flow import InventoryMirror
import quest_trial as trial

TABLE = json.loads(ah._MANIFEST.read_bytes())['quests']
IDS = tuple(row['questId'] for row in TABLE)
ENV = dict(OF_DOH='1', OF_DOH_INTRO='1', OF_SCENES_NEW='1', OF_DOH_HANDIN=','.join(map(str, IDS)),
           OF_QUEST_TRIAL='', OF_EXPANSION_QUEST_TRIAL='', OF_UNLOCK_ROUTE_TRIAL='', OF_E27_GLAMOUR='')


def slot(container, index, item, qty, hq=False):
    return dict(c=container, s=index, item=item, qty=qty, hq=hq, cond=30000 if item else 0, primary=container != 2000)


def pick(container, index, item, before, quantity, hq=False):
    return dict(container=container, slot=index, itemId=item, beforeCount=before, quantity=quantity, hq=hq)


def answer(req, **fields):
    msg = dict(type='quest-result', ctx=req['ctx'], op=req['op'], questId=req['questId'],
               accepted=True, reason=None, slot=-1, entry=None, cleared=False,
               completeFlag=False, reward=None, updated=[])
    msg.update(fields)
    return msg


def award(req, items, changed, gil=0, total=115, exp=100):
    drops = [dict(item=item, qty=count) for item, count in items]
    loot = dict(type='inv-loot', source='quest', bnpcName=0, accepted=True, reason=None,
                drops=copy.deepcopy(drops), changed=changed, itemLevel=0, gil=total)
    return answer(req, slot=0, cleared=True, completeFlag=True,
                  reward=dict(exp=exp, gil=gil, items=drops, loot=loot))


class HandInReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.dict(os.environ, ENV):
            cls.plans = ef.QuestPlans.load(str(art._CLIENT / 'quests/playable.json'))
            assert trial.apply(cls.plans) == list(art.ALLOWED)
            cls.book = cls.plans.artisan_routes.handin_replay(cls.plans)
            assert tuple(cls.book.routes) == IDS and len(IDS) == 32
            cls.tables = {z: ef.NpcTable.load_runtime(str(art._CLIENT), z) for z in (128, 129, 131, 132, 133)}

    def setUp(self):
        env = patch.dict(os.environ, ENV)
        env.start()
        self.addCleanup(env.stop)
        self.time = 100.0

    def start(self, qid=65741, seq=255, stacks=None):
        route = self.book.routes[qid]
        self.q = q = route['source']
        self.row = row = route['steps'][int(bool(seq))]
        mirror = ef.QuestMirror()
        self.entry = dict(quest=qid, seq=255, slot=0, vars=[0]*6, flags=0, acceptJob=route['job'],
                          counters={}, reportEmoteConfirmed=False)
        completed = list(q['previous'])
        while completed[-1] in self.book.routes:
            completed += self.book.routes[completed[-1]]['source']['previous']
        completed.append(self.plans.artisan_routes.routes[completed[-1]]['guild'])
        mirror.apply_sync(dict(level=10, jobId=route['job'], active=[self.entry] if seq else [], completed=completed))
        docs = ef.sf.SceneDocs(str(art._CLIENT / 'quests/scenes'))
        f = self.flow = ef.EventFlow(self.tables[row['territory']], self.plans, mirror, scene_docs=docs)
        f.attune_position = list(row['position'])
        f._ctx = itertools.count(46)
        if stacks is None:
            stacks = [slot(0, 0, 5361, 4), slot(0, 1, 5056, 1)]
        f.bag = InventoryMirror(dict(gil=115, slots=[slot(2000, 0, 1, 115)] + stacks))
        f.unlock_inventory = lambda: f.bag
        actor = f.table.by_instance[row['instance']]
        f.open[qid] = self.session = ef.Session('Quest', qid, (1 << 32) | row['instance'],
                                               base=row['npc'], npc=actor, seq=seq, slot=0 if seq else None)
        self.session.waiting = 'return'
        self.trade = self.book.begin(f, self.session, clock=lambda: self.time)
        self.assertIsNotNone(self.trade)

    def select(self, selected=None):
        if selected is None:
            selected = (pick(0, 0, 5361, 4, 1),)
        return ah.Decision(self.session, (self.row['scenes'][0],), True, selected)

    def confirm(self, choice=-1, ctx=46):
        return ah.Decision(self.session, tuple(self.row['scenes']), True, selection_ctx=ctx, choice=choice)

    def cancelled(self, ctx=46):
        return ah.Decision(self.session, (self.row['scenes'][0],), False, selection_ctx=ctx)

    def selected(self, choices=None):
        req = self.trade.request(self.select(choices))
        self.assertEqual(req['op'], 'artisan-select')
        self.assertFalse(self.trade.request(self.confirm()))
        receipt = answer(req)
        self.assertEqual(self.trade.receive(receipt), receipt)
        self.assertIsNone(self.trade.receive(receipt))
        return req

    @staticmethod
    def host_sample(req):
        # QuestHost: a carpenter already has 115 gil, a stack of four and one unrelated item.
        return award(req, [(5380, 30), (2961, 1)],
                     [slot(0, 0, 5361, 3), slot(0, 2, 5380, 30), slot(3202, 0, 2961, 1)])

    def test_carpenter_host_fixture_and_duplicate(self):
        self.start()
        old = copy.deepcopy(self.flow.bag.slots)
        self.assertEqual(self.selected(), dict(type='quest-op', ctx=46, op='artisan-select', questId=65741,
                         npc=1000153, instance=1141132, seq=255, scene=1, scenes=[1], result=1,
                         selection=[pick(0, 0, 5361, 4, 1)]))
        confirm = self.trade.request(self.confirm())
        self.assertEqual(confirm, dict(type='quest-op', ctx=47, op='artisan-confirm', questId=65741,
                         npc=1000153, instance=1141132, seq=255, scene=100, scenes=[1, 100], result=1,
                         choice=-1, selectionCtx=46))
        receipt = self.host_sample(confirm)
        checked = self.trade.receive(receipt)
        self.assertEqual(checked, receipt)
        self.assertIsNone(self.trade.receive(receipt))
        self.assertIsNone(self.trade.request(self.confirm()))
        self.assertEqual(self.flow.bag.slots, old)
        # Apply only the checked synthetic reply, to a copy owned by this test.
        copy_bag = copy.deepcopy(self.flow.bag)
        copy_bag.apply(checked['reward']['loot']['changed'])
        self.assertEqual(copy_bag.slots[0, 0]['qty'], 3)
        self.assertEqual(copy_bag.slots[0, 1], old[0, 1])
        self.assertEqual(copy_bag.slots[0, 2]['qty'], 30)
        self.assertEqual(copy_bag.slots[3202, 0]['item'], 2961)
        self.assertEqual(copy_bag.gil, 115)

    def test_offers_selections_and_rewards_for_all_sites(self):
        for route in self.book.routes.values():
            qid = route['questId']
            with self.subTest(qid=qid):
                self.start(qid, 0)
                offer = self.trade.request(ah.Decision(self.session, tuple(self.row['scenes']), True))
                self.assertEqual((offer['op'], offer['seq'], offer['npc'], offer['scene'], offer['scenes']),
                                 ('artisan-offer', 0, self.q['issuer'], self.row['scenes'][-1], self.row['scenes']))
                self.assertNotIn('choice', offer)
                self.assertIsNone(self.trade.receive(answer(offer, slot=0, entry=dict(self.entry, seq=1))))
                self.assertIsNotNone(self.trade.receive(answer(offer, slot=0, entry=self.entry)))
                req, = self.q['requirements']
                count = 3 if route['tradeKind'] == 'slots-3' else 1
                per = req['count'] // count
                fixtures = [slot(1, 2+n, req['item'], per, n == 1) for n in range(count)]
                choices = tuple(pick(1, 2+n, req['item'], per, per, n == 1) for n in range(count))
                self.start(qid, stacks=fixtures)
                msg = self.selected(choices)
                self.assertEqual((msg['npc'], msg['scene'], msg['seq']), (self.q['target'], self.row['scenes'][0], 255))
                reward = self.q['reward']
                opts = reward['optionalItems']
                if opts:
                    self.assertIsNone(self.trade.request(self.confirm(-1)))
                choice = (1 if qid % 2 else opts[1]['itemId']) if opts else -1
                confirm = self.trade.request(self.confirm(choice))
                self.assertEqual((confirm['scene'], confirm['choice']), (self.row['scenes'][-1], choice))
                gains = reward['items'] + opts[1:2]
                changed = [slot(1, 2+n, 0, 0) for n in range(count)]
                changed.extend(slot(0, 10+n, g['itemId'], g['count']) for n, g in enumerate(gains))
                gil = reward['gil']
                if gil:
                    changed.append(slot(2000, 0, 1, gil + 115))
                result = award(confirm, [(g['itemId'], g['count']) for g in gains], changed, gil, gil+115)
                self.assertEqual(self.trade.receive(result), result)

    def test_raw_success_moves_and_unrelated_sessions_are_not_selection(self):
        self.start()
        wrong = copy.copy(self.session)
        for value in ([1], [1, 0, 0, 0], {'srcC': 0, 'srcS': 0, 'srcQ': 1},
                      dict(scene=1, status=0, params=[1, 0, 0]), self.confirm(),
                      ah.Decision(wrong, (1,), True, self.select().selection),
                      ah.Decision(self.session, (100,), True, self.select().selection),
                      ah.Decision(self.session, (1,), 1, self.select().selection)):
            self.assertIsNone(self.trade.request(value))
        self.assertIsNone(self.book.begin(self.flow, self.session))
        for selected in ((), (object(),), ({'itemId': 5361, 'quantity': 1},), self.select().selection * 2):
            self.assertIsNone(self.trade.request(self.select(selected)))
        for key, value in [('itemId', 5056), ('slot', False), ('slot', 1), ('quantity', True),
                           ('quantity', 4), ('beforeCount', 3), ('hq', 1), ('hq', True),
                           ('container', 1000), ('extra', 0)]:
            bad = dict(self.select().selection[0], **{key: value})
            self.assertIsNone(self.trade.request(self.select((bad,))))
        self.assertIsNone(self.trade.request(self.cancelled(None)))
        self.assertIsNone(self.trade.request(self.select()))
        self.assertEqual(self.flow.bag.slots[0, 0]['qty'], 4)

    def test_cancel_after_selected_is_bound_and_does_not_settle(self):
        self.start()
        pending = self.trade.request(self.select())
        pending['selection'][0]['slot'] = 1
        for altered in (answer(pending, ctx=45), answer(pending, entry=self.entry), answer(pending, cleared=True),
                        answer(pending, slot=0), answer(pending, op='artisan-confirm'), answer(pending, accepted=1)):
            self.assertIsNone(self.trade.receive(altered))
        self.assertIsNotNone(self.trade.receive(answer(pending)))
        self.assertEqual(self.trade.selection[0]['slot'], 0)
        self.assertIsNone(self.trade.request(self.cancelled(45)))
        self.assertIsNone(self.trade.request(self.confirm(ctx=47)))
        self.assertIsNone(self.trade.request(self.confirm(choice=0)))
        cancel = self.trade.request(self.cancelled())
        self.assertEqual(cancel, dict(type='quest-op', op='artisan-cancel', questId=65741, ctx=47,
                         npc=1000153, instance=1141132, seq=255, scene=1, scenes=[1], result=0, selectionCtx=46))
        self.assertIsNotNone(self.trade.receive(answer(cancel)))
        self.assertIsNone(self.trade.request(self.confirm()))
        self.assertEqual(self.flow.bag.slots[0, 0]['qty'], 4)
        self.assertIn(65741, self.flow.mirror.active)

    def test_triple_slot_and_fisher_host_fixtures(self):
        # Host changed rows carry the final content, including rewards in vacated slots.
        self.start(65675, stacks=[slot(3200, i, 2219, 1) for i in range(3)])
        selected = tuple(pick(3200, i, 2219, 1, 1) for i in range(3))
        self.assertIsNone(self.trade.request(self.select(selected[:1]*3)))
        self.assertIsNone(self.trade.request(self.select(selected[:2])))
        self.selected(selected)
        self.assertIsNone(self.trade.request(self.confirm(99999)))
        req = self.trade.request(self.confirm(5823))
        result = award(req, [(2328, 1), (5823, 3)], [slot(3200, 0, 2328, 1), slot(3200, 1, 0, 0),
                       slot(3200, 2, 0, 0), slot(2000, 0, 1, 309), slot(0, 1, 5823, 3)], 194, 309, 498)
        self.assertEqual(self.trade.receive(result), result)

        self.start(66644, stacks=[slot(0, 0, 2585, 99), slot(0, 1, 4870, 5)])
        self.flow.bag.apply([slot(2000, 0, 1, 0)])
        self.assertIsNone(self.trade.request(self.select((pick(0, 1, 4870, 5, 1),))))
        self.selected((pick(0, 1, 4870, 5, 5),))
        req = self.trade.request(self.confirm())
        result = award(req, [(2959, 1)], [slot(0, 1, 0, 0), slot(2000, 0, 1, 115),
                       slot(3202, 0, 2959, 1)], 115, 115, 100)
        self.assertEqual(self.trade.receive(result), result)

    def test_stale_position_selection_actor_or_context(self):
        for fault in ('distance', 'moved', 'relogin', 'session', 'actor', 'job', 'level', 'slot', 'seq',
                      'prerequisite', 'expired', 'clock', 'same-ctx', 'foreign-ctx', 'stack', 'balance',
                      'different-item', 'zone', 'wrong-kind', 'other-request', 'clear-context', 'wrong-target'):
            with self.subTest(fault=fault):
                self.start()
                self.selected()
                f = self.flow
                if fault == 'distance':
                    f.attune_position[0] += 6.01
                elif fault == 'moved':
                    f.attune_position[2] += .26
                elif fault == 'relogin':
                    f.bag = copy.deepcopy(f.bag)
                elif fault == 'session':
                    f.open[65741] = copy.copy(self.session)
                elif fault == 'actor':
                    self.session.ctx['npc'] = copy.deepcopy(self.session.ctx['npc'])
                elif fault == 'job':
                    f.mirror.job_id += 1
                elif fault == 'level':
                    f.mirror.level += 1
                elif fault == 'slot':
                    f.mirror.active[65741]['slot'] = 1
                elif fault == 'seq':
                    f.mirror.active[65741]['seq'] = 1
                elif fault == 'prerequisite':
                    f.mirror.completed.clear()
                elif fault == 'expired':
                    self.time += 61
                elif fault == 'clock':
                    self.time -= 1
                elif fault == 'same-ctx':
                    f._ctx = itertools.count(46)
                elif fault == 'foreign-ctx':
                    self.session.pending_ctx = 99
                elif fault == 'stack':
                    f.bag.slots[0, 0]['qty'] = 3
                elif fault == 'balance':
                    f.bag.gil += 1
                elif fault == 'different-item':
                    f.bag.slots[0, 1]['qty'] = 5
                elif fault == 'zone':
                    f.table = self.tables[129]
                elif fault == 'wrong-kind':
                    self.session.kind = 'Shop'
                elif fault == 'clear-context':
                    del self.session.ctx['artisan_replay']
                elif fault == 'other-request':
                    f.open[65540] = self.session
                else:
                    self.session.target += 1
                self.assertIsNone(self.trade.request(self.confirm()))

    def test_inventory_quality_grade_and_bag_identity(self):
        for key, value in [('cond', 29999), ('glamour', 22), ('stains', [1, 0]), ('hq', True)]:
            self.start()
            self.flow.bag.slots[0, 0][key] = value
            self.assertIsNone(self.trade.request(self.select()))
        self.start(66644, stacks=[slot(0, 1, 4870, 5, True)])
        self.assertIsNone(self.trade.request(self.select((pick(0, 1, 4870, 5, 5, True),))))
        for container, pos, count in [(1000, 0, 4), (3200, 1, 4), (0, 35, 4), (0, 0, 1000)]:
            self.start(stacks=[slot(container, pos, 5361, count)])
            self.assertIsNone(self.trade.request(self.select((pick(container, pos, 5361, count, 1),))))
        self.start(stacks=[slot(0, 0, 5361, 1), slot(0, 3, 5361, 4, True)])
        self.selected((pick(0, 3, 5361, 4, 1, True),))
        result = self.host_sample(self.trade.request(self.confirm()))
        self.assertIsNone(self.trade.receive(result))
        result['reward']['loot']['changed'][0] = slot(0, 3, 5361, 3, True)
        self.assertEqual(self.trade.receive(result), result)

    def test_confirmation_requires_exact_payment_and_grants(self):
        self.start()
        self.selected()
        result = self.host_sample(self.trade.request(self.confirm()))
        for key, value in [('slot', 2), ('entry', self.entry), ('ctx', 46), ('op', 'complete'), ('questId', 65745),
                           ('updated', [self.entry]), ('accepted', 1), ('completeFlag', False), ('cleared', False)]:
            self.assertIsNone(self.trade.receive(dict(result, **{key: value})), key)
        for index, key, value in [(0, 'qty', 2), (0, 's', 1), (0, 'item', 0), (0, 'hq', True),
                                  (1, 'qty', 31), (1, 's', 1), (1, 'cond', True), (1, 'qty', 29),
                                  (2, 'c', 3200), (2, 'item', 2960), (2, 'qty', True), (2, 'hq', 0)]:
            candidate = copy.deepcopy(result)
            candidate['reward']['loot']['changed'][index][key] = value
            self.assertIsNone(self.trade.receive(candidate), (index, key))
        for operation in ('payment', 'missing', 'bonus', 'duplicate', 'gil', 'drop', 'mask', 'exit'):
            candidate = copy.deepcopy(result)
            loot = candidate['reward']['loot']
            if operation == 'payment':
                del loot['changed'][0]
            elif operation == 'missing':
                del loot['changed'][1]
            elif operation == 'bonus':
                loot['changed'].append(slot(0, 7, 5056, 4))
            elif operation == 'duplicate':
                loot['changed'].append(slot(0, 0, 5361, 3))
            elif operation == 'gil':
                loot['gil'] = 120
            elif operation == 'drop':
                loot['drops'][1]['qty'] = True
            elif operation == 'mask':
                loot['changed'][2]['glamour'] = 1
            else:
                loot['accepted'] = False
            self.assertIsNone(self.trade.receive(candidate), operation)
        self.assertEqual(self.trade.receive(result), result)

    def test_full_stack_payment_can_free_a_reward_slot(self):
        self.start(stacks=[slot(0, 2, 5361, 1)])
        self.selected((pick(0, 2, 5361, 1, 1),))
        req = self.trade.request(self.confirm())
        result = award(req, [(5380, 30), (2961, 1)], [slot(0, 2, 5380, 30), slot(3202, 0, 2961, 1)])
        with patch.dict(os.environ, OF_E27_GLAMOUR='1'):
            self.assertIsNone(self.trade.receive(result))
            shirt = result['reward']['loot']['changed'][1]
            shirt.update(glamour=0, stains=[44, 0])
            self.assertIsNone(self.trade.receive(result))
            shirt.update(stains=[43, 0])
            self.assertEqual(self.trade.receive(result), result)

    def test_refusal_and_live_result_isolation(self):
        self.start()
        self.selected()
        req = self.trade.request(self.confirm())
        result = self.host_sample(req)
        baseline = copy.deepcopy((self.flow.bag.slots, self.flow.mirror.active, self.flow.mirror.completed))
        for op in ('artisan-offer', 'artisan-select', 'artisan-confirm', 'artisan-cancel'):
            self.assertTrue(self.flow.on_rules(dict(result, op=op)).ignored_reply)
        refused = answer(req, accepted=False, reason='reward-bag-full')
        self.assertEqual(self.trade.receive(refused), refused)
        self.assertIsNone(self.trade.receive(result))
        self.assertEqual((self.flow.bag.slots, self.flow.mirror.active, self.flow.mirror.completed), baseline)

    def test_profile_and_quest_collisions_fail_closed(self):
        replay = self.plans.artisan_routes.handin_replay
        for profile in ('', '1', 'all', '65741,', ' 65741', '65741, 65675', '66149', '65741,66149',
                        '65741,65741', '65675', '65741,65676', '99999', '０６５７４１', '66670'):
            with patch.dict(os.environ, OF_DOH_HANDIN=profile):
                self.assertIsNone(replay(self.plans), profile)
        for flag in art._SWITCHES:
            with patch.dict(os.environ, {flag: ''}):
                self.assertIsNone(replay(self.plans))
        with patch.dict(os.environ, OF_DOH_HANDIN='65675,65741'):
            self.assertEqual(set(replay(self.plans).routes), {65741, 65675})
        with patch.dict(self.plans.quests, {65741: dict(questId=65741)}):
            self.assertIsNone(replay(self.plans))
        self.assertFalse(set(IDS) & self.plans.quests.keys())
        self.start()
        with patch.dict(os.environ, OF_DOH_HANDIN='1'):
            self.assertIsNone(self.trade.request(self.select()))

    def test_modified_sources_never_enable_exchange(self):
        original = ah._read
        for target in ('handin-plans.json', 'stage1.json', '65741.json'):
            with patch.object(ah, '_read', lambda p: b'{}' if p.name == target else original(p)):
                self.assertIsNone(self.plans.artisan_routes.handin_replay(self.plans))
        with patch.object(ah, '_ITEMS', '0'*64):
            self.assertIsNone(self.plans.artisan_routes.handin_replay(self.plans))


if __name__ == '__main__':
    unittest.main()
