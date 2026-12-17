"""Replay the reviewed route data against real local NPC and scene tables, with synthetic answers only."""
import copy
import itertools
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import event_flow as ef
import expansion_quests as ex
import expansion_scene_proof as proof
import quest_trial as trial
import station_flow as stn

DATA = HERE.parents[1] / 'data/original-client'
REVIEWED = (67125, 67127, 67132, 67136, 67149, 67178, 67778, 67891, 69546, 69549, 69550, 70062)
ALL = REVIEWED + (67122, 67129, 67121, 67128)
ENV = {'OF_SCENES_NEW': '1', 'OF_QUEST_TRIAL': '', 'OF_E27_EXPANSION_NPCS': '1',
       'OF_EXPANSION_SCENE_PROOF': '1',
       'OF_QUEST_VARS': '1', 'OF_QUEST_VARS_SEED': 'table', 'OF_QUEST_ITEM_RECEIPTS': '1',
       'OF_QUEST_ALLOW_HANDOVER': '1', 'OF_QUEST_EMOTE': '1', 'OF_QUEST_VARS_COMPLETE': 'all',
       'OF_HW_SUPPLY_397': '1', 'OF_HW_PATROL_401': '1', 'OF_QUEST_EOBJ': '1',
       'OF_QUEST_EOBJ_SPAWN': '1', 'OF_QUEST_EVENT_ENEMIES': '1',
       'OF_E27_HW_398': '1', 'OF_UNLOCK_ROUTE_TRIAL': '', 'OF_DOH_INTRO': '', ex.SWITCH: ','.join(map(str, ALL))}


def entry(q, seq, slot=4):
    values = [0, 16, 0, 0, 0, 0] if (q, seq) == (67122, 1) else [0]*6
    if (q, seq) == (67121, 255):
        values[1] = 48
    e = dict(quest=q, seq=seq, slot=slot, flags=0, acceptJob=25, vars=values)
    if q == 67128:
        e['patrolMask'] = 7 if seq == 255 else 0
    return e


class ExpansionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.routes = {q['questId']: q for q in json.loads(ex._MANIFEST.read_bytes())['quests']}
        for projection in json.loads(proof.CLIPS.read_bytes())['quests']:
            steps = cls.routes[projection['questId']]['steps']
            for item in projection['steps']:
                if item['clipIds']:
                    row, = (r for r in steps if r['seq'] == item['seq'])
                    row.update(item)
        cls.tables = {}
        with patch.dict(os.environ, ENV):
            cls.plans = ef.QuestPlans.load(str(DATA / 'quests/playable.json'))
            cls.added = trial.apply(cls.plans)
            for q in cls.routes.values():
                for row in q['steps']:
                    zone = row['territory']
                    if zone not in cls.tables:
                        cls.tables[zone] = ef.NpcTable.load_runtime(str(DATA), zone)

    def setUp(self):
        env = patch.dict(os.environ, ENV)
        env.start()
        self.addCleanup(env.stop)
        self.contexts = itertools.count(1)

    def flow_at(self, q, ix=0, mirror=None):
        route = self.routes[q]
        row = route['steps'][ix]
        if mirror is None:
            mirror = ef.QuestMirror()
            mirror.completed = set(route['previous'])
            mirror.level = route['level']
            mirror.job_id = 25
            if row['seq']:
                mirror.apply_entry(entry(q, row['seq']))
        docs = trial.scene_docs(ef.sf.SceneDocs(str(DATA / 'quests/scenes')))
        f = ef.EventFlow(self.tables[row['territory']], self.plans, mirror, scene_docs=docs)
        f._ctx = self.contexts
        f.attune_position = list(row['position'])
        return f, row

    @staticmethod
    def target(row):
        return (1 << 32) | row['instance']

    def start(self, f, q, row):
        first = f.on_talk(self.target(row), q)
        self.assertEqual([p[0] for p in first.packets], ['EventStart', 'EventPlay'], first.notes)
        self.assertFalse(first.rules)
        self.assertEqual(f.open[q].ctx['run'].cur, row['scenes'][0])

    def deliver(self, f, q, row, *, choice=None):
        self.start(f, q, row)
        for i, scene in enumerate(row['scenes']):
            self.assertEqual(f.using_cutscene_hold(), scene in row['cutscenes'])
            run = f.open[q].ctx['run']
            if (q, scene) == (67178, 4):
                self.assertEqual(run.by_scene[4]['cutscenes'], [dict(id=863)])
            args = []
            if row['op'] == 'accept' and i == 0:
                args = [1]
            if row['op'] == 'hand-over' and i == 0:
                args = [1, 2001573, 1, 0]
            if row['op'] == 'complete' and scene == row['scenes'][-1]:
                args = [1, 0 if choice is None else choice]
            step = f.on_scene_return(q, scene, 0, args + [9, 12])
            self.assertFalse(step.finished)
            if i + 1 < len(row['scenes']):
                self.assertEqual([p[0] for p in step.packets], ['EventPlay'])
                self.assertFalse(step.rules)
                self.assertEqual(run.cur, row['scenes'][i+1])
        self.assertEqual(len(step.rules), 1, step.notes)
        self.assertFalse(step.packets)
        rule, = step.rules
        expected = dict(type='quest-op', questId=q, op=row['op'], seq=row['seq'], npc=row['npc'],
                        instance=row['instance'], scene=row['scenes'][-1], scenes=row['scenes'], result=1,
                        ctx=f.open[q].pending_ctx)
        if (q, row['seq']) in ((67778, 2), (69546, 1), (69546, 255), (69550, 1)):
            expected['cutsceneDone'] = row['cutscenes']
        if row['op'] == 'hand-over':
            expected.update(raw=[1, 2001573, 1, 0], items=[dict(eventItemId=2001573, count=1)])
        if row['op'] == 'complete':
            items = self.routes[q]['optionalItems']
            expected['choice'] = -1 if not items else items.index(choice) if choice in items else (choice or 0)
        self.assertEqual(rule, expected)
        self.assertEqual(f.open[q].waiting, 'rules')
        return rule

    def reply(self, rule):
        q = rule['questId']
        complete = rule['op'] == 'complete'
        next_seq = self.plans.next_seq(q, rule['seq'])
        return dict(type='quest-result', questId=q, ctx=rule['ctx'], op=rule['op'], accepted=True, slot=4,
                    entry=None if complete else entry(q, next_seq), cleared=complete, completeFlag=complete,
                    updated=[], reward=None)

    def test_default_off_strict_selection_and_separate_legacy_ids(self):
        self.assertEqual(self.added, list(ALL))
        self.assertEqual(self.plans.expansion_quests.routes, self.routes)
        with patch.object(ex, '_manifest', side_effect=AssertionError('should not open any file')):
            for value in ('', ' ', 'all', '67136,', ',67136', '67136, 67136', '067136', '+67136',
                          '67136,,67178', '67136,67116', '６７１３６', '67137', '67136,99999'):
                os.environ[ex.SWITCH] = value
                self.assertFalse(trial.enabled(), value)
                self.assertEqual(trial.apply(ef.QuestPlans(dict(quests=[]))), [])
            os.environ[ex.SWITCH] = '67136'
            os.environ['OF_SCENES_NEW'] = '0'
            self.assertFalse(trial.enabled())
            self.assertEqual(trial.apply(ef.QuestPlans(dict(quests=[]))), [])
        os.environ.update(OF_SCENES_NEW='1', OF_QUEST_TRIAL='67116,67136,67119', OF_EXPANSION_QUEST_TRIAL=' 67136 , 67178 ')
        self.assertEqual(trial.ids(), [67116, 67119])
        self.assertEqual(ex.ids(), (67136, 67178))
        os.environ['OF_QUEST_TRIAL'] = ''
        plans = ef.QuestPlans(dict(quests=[]))
        self.assertEqual(trial.apply(plans), [67136, 67178])
        self.assertEqual(set(plans.quests), {67136, 67178})
        self.assertEqual(trial.apply(plans), [])
        self.assertNotIn(69546, plans.expansion_quests)

    def test_untrusted_manifest_or_missing_source_tree_loads_nothing(self):
        for key, value in [('_DIGEST', '0'*64), ('_DATA', HERE / 'no-such-xdef')]:
            with patch.object(ex, key, value):
                plans = ef.QuestPlans(dict(quests=[]))
                self.assertEqual(trial.apply(plans), [])
                self.assertFalse(plans.quests)
                self.assertFalse(hasattr(plans, 'expansion_quests'))

    def test_invalid_route_does_not_disable_other_selections(self):
        edited = ex._manifest()
        edited[70062]['steps'][0]['scenes'].pop()
        with patch.object(ex, '_manifest', return_value=edited):
            plans = ef.QuestPlans(dict(quests=[]))
            self.assertEqual(trial.apply(plans), [q for q in ALL if q != 70062])
            self.assertNotIn(70062, plans.quests)
            self.assertNotIn(70062, plans.expansion_quests)

    def test_reviewed_sources_are_sealed_per_quest(self):
        self.assertEqual(set(ex._REVIEWED), set(ALL))
        read = ex._read
        with patch.dict(os.environ, OF_EXPANSION_QUEST_TRIAL='67125,67127'):
            for bad, good in ((67125, 67127), (67127, 67125)):
                folder = ex._DATA / self.routes[bad]['lane']
                for source in (folder, folder / 'scenes', ex._ROOT / 'data/story/msq/quests'):
                    path = source / f'{bad}.json'
                    # Whitespace leaves valid JSON. Only the combined source digest detects this.
                    with self.subTest(bad=bad, source=source), \
                            patch.object(ex, '_read', lambda p: read(p) + (b' ' if p == path else b'')):
                        plans = ef.QuestPlans(dict(quests=[]))
                        messages = []
                        self.assertEqual(trial.apply(plans, messages.append), [good])
                        self.assertEqual(list(plans.quests), [good])
                        self.assertEqual(list(plans.expansion_quests.routes), [good])
                        self.assertEqual(list(plans.expansion_quests.docs), [good])
                        self.assertTrue(any(str(bad) in m and 'unavailable' in m for m in messages))
                plans = ef.QuestPlans(dict(quests=[]))
                plans.quests[bad] = existing = dict(questId=bad)
                self.assertEqual(trial.apply(plans), [good])
                self.assertIs(plans.get(bad), existing)
                self.assertNotIn(bad, plans.expansion_quests)

    def test_all_conversations_with_reentry_and_duplicate_replies(self):
        steps = scenes = 0
        for q in REVIEWED:
            mirror = None
            for ix, row in enumerate(self.routes[q]['steps']):
                with self.subTest(q=q, seq=row['seq']):
                    f, _ = self.flow_at(q, ix, mirror)
                    mirror = f.mirror
                    self.assertIn(f.table.by_instance[row['instance']], f.table.visible(mirror, self.plans))
                    before = copy.deepcopy(mirror.active)
                    request = self.deliver(f, q, row)
                    self.assertEqual(before, mirror.active)
                    self.assertFalse(f.on_talk(self.target(row), q).rules)
                    self.assertFalse(f.on_scene_return(q, row['scenes'][-1], 0, [1, 0, 0]).rules)
                    self.assertEqual(f.open[q].pending_ctx, request['ctx'])
                    reply = self.reply(request)
                    update = f.on_rules(reply)
                    self.assertEqual(update.finished, [q], update.notes)
                    self.assertEqual(sum(p[0] == 'EventFinish' for p in update.packets), 1)
                    self.assertNotIn(q, f.open)
                    duplicate = f.on_rules(reply)
                    self.assertTrue(duplicate.ignored_reply)
                    self.assertFalse(duplicate.packets)
                    if row['seq'] == 255:
                        self.assertIn(q, mirror.completed)
                        self.assertNotIn(q, mirror.active)
                        self.assertFalse(f.on_talk(self.target(row), q).rules)
                    else:
                        self.assertEqual(mirror.active[q]['seq'], self.routes[q]['steps'][ix+1]['seq'])
                    steps += 1
                    scenes += len(row['scenes'])
        self.assertEqual((steps, scenes), (36, 52))
        self.assertEqual(len(self.tables), 14)

    def test_action_gates_keep_the_original_conversations(self):
        self.assertEqual(self.routes[67122]['previous'], [67121])
        self.assertEqual(self.routes[67129]['previous'], [67128])
        self.assertNotIn('emote', ef.served_capabilities())
        self.assertIn('emote', ef.unsupported_capabilities(dict(questId=67129, capabilities=['emote'])))
        self.assertNotIn('emote', ef.unsupported_capabilities(self.plans.get(67129)))
        for key, value, disabled in [('OF_QUEST_VARS', '0', {67122, 67129, 67121, 67128}),
                                     ('OF_QUEST_VARS_SEED', 'off', {67122, 67121}),
                                     ('OF_QUEST_ITEM_RECEIPTS', '', {67122, 67121}),
                                     ('OF_QUEST_ALLOW_HANDOVER', '0', {67122, 67121}),
                                     ('OF_QUEST_EMOTE', '0', {67129}),
                                     ('OF_QUEST_VARS_COMPLETE', 'first', {67129, 67128}),
                                     ('OF_HW_SUPPLY_397', '0', {67121}),
                                     ('OF_HW_PATROL_401', '0', {67128}),
                                     ('OF_QUEST_EOBJ', '0', {67128}),
                                     ('OF_QUEST_EOBJ_SPAWN', '0', {67128}),
                                     ('OF_QUEST_EVENT_ENEMIES', '0', {67128})]:
            with self.subTest(key=key), patch.dict(os.environ, {key: value}):
                expected = [q for q in ALL if q not in disabled]
                self.assertEqual(list(ex.ids()), expected)
                plans = ef.QuestPlans(dict(quests=[]))
                self.assertEqual(trial.apply(plans), expected)
                for q in disabled:
                    f, row = self.flow_at(q)
                    self.assertEqual(f.on_talk(self.target(row), q).finished, [q])
                    self.assertNotIn(q, f.mirror.active)
        for q in (67122, 67129, 67121, 67128):
            with patch.dict(os.environ, OF_QUEST_TRIAL=str(q), OF_EXPANSION_QUEST_TRIAL=''):
                self.assertFalse(trial.enabled())

    def test_parcel_requires_both_scenes_and_one_authoritative_receipt(self):
        q = 67122
        mirror = None
        for ix, row in enumerate(self.routes[q]['steps']):
            f, _ = self.flow_at(q, ix, mirror)
            mirror = f.mirror
            before = copy.deepcopy(mirror.active)
            request = self.deliver(f, q, row)
            self.assertEqual(before, mirror.active)
            self.assertFalse(f.on_scene_return(q, row['scenes'][-1], 0, [0, 0]).rules)
            reply = self.reply(request)
            if ix < 2:
                bad = copy.deepcopy(reply)
                bad['entry']['vars'][1] ^= 16
                self.assertTrue(f.on_rules(bad).ignored_reply)
                self.assertEqual(mirror.active, before)
            self.assertEqual(f.on_rules(reply).finished, [q])
            self.assertTrue(f.on_rules(reply).ignored_reply)
        self.assertIn(q, mirror.completed)
        self.assertNotIn(q, mirror.active)

    def test_parcel_malformed_or_cancelled_never_consumes_the_item(self):
        q, raw = 67122, [1, 2001573, 1, 0]
        for scene, status, args in [(2, 0x32, object()), (3, 0, [0, 0]), (2, 0, []), (2, 0, [1, 0, 0]),
                                     (2, 0, raw + [0]), (2, 0, raw + [0, True]), (2, 0, raw + [0, 0, 0]),
                                     (2, 0, [False] + raw[1:]), (2, 0, [1, 2001574, 1, 0]),
                                     (2, 0, [1, 2001573, 2, 0]), (2, 0, [1, 2001573, 1, 1])]:
            with self.subTest(args=args):
                f, row = self.flow_at(q, 1)
                self.start(f, q, row)
                stopped = f.on_scene_return(q, scene, status, args)
                self.assertFalse(stopped.rules)
                self.assertEqual(stopped.finished, [q])
                self.assertEqual(f.mirror.active[q]['vars'][1], 16)
                self.assertFalse(f.on_scene_return(q, 3, 0, [0, 0]).rules)
        for bad in ('descriptor', 'changed', 'seed', 'slot', 'missing', 'cancel', 'again', 'switch', 'moved', 'extra'):
            with self.subTest(bad=bad):
                f, row = self.flow_at(q, 1)
                self.start(f, q, row)
                run = f.open[q].ctx['run']
                if bad == 'descriptor':
                    run.it['tradeItems'][0]['eventItemId'] += 1
                stage = f.on_scene_return(q, 2, 0, raw)
                self.assertFalse(stage.rules)
                if bad == 'descriptor':
                    self.assertEqual(stage.finished, [q])
                    continue
                self.assertEqual(run.cur, 3)
                if bad == 'changed':
                    run.it['tradeItems'][0]['count'] = 2
                if bad == 'seed':
                    f.mirror.active[q]['vars'][1] = 0
                if bad == 'slot':
                    f.mirror.active[q]['slot'] += 1
                if bad == 'missing':
                    del f.open[q].ctx['parcel']
                if bad == 'moved':
                    f.attune_position[0] += 10
                with patch.dict(os.environ, {'OF_QUEST_ITEM_RECEIPTS': '0'} if bad == 'switch' else {}):
                    ended = f.on_scene_return(q, 2 if bad == 'again' else 3, 0x32 if bad == 'cancel' else 0,
                                              [1, 0, 0] if bad == 'extra' else [0, 0])
                self.assertFalse(ended.rules)
                self.assertEqual(ended.finished, [q])
                self.assertEqual(f.mirror.active[q]['seq'], 1)

    @staticmethod
    def sentry_target(f, target, fallback=None):
        front = SimpleNamespace(evflow=f, rules_id=lambda _: fallback, L=lambda _: None)
        return stn.emote_target(front, target)

    def test_sentries_all_orders_only_advance_on_valid_host_updates(self):
        q = 67129
        rows = self.routes[q]['steps'][1:4]
        self.assertEqual([(r['npc'], r['instance']) for r in rows],
                         [(1013498, 5885258), (1012359, 5857497), (1012360, 5857501)])
        for order in itertools.permutations(rows):
            f, offer = self.flow_at(q)
            request = self.deliver(f, q, offer)
            self.assertEqual(f.on_rules(self.reply(request)).finished, [q])
            visited = set()
            for row in order:
                f.attune_position = row['position']
                before = copy.deepcopy(f.mirror.active)
                target = self.target(row)
                talk = f.on_talk(target, q)
                self.assertFalse(talk.rules)
                self.assertEqual(talk.finished, [q])
                self.assertFalse(any('flow error' in note for note in talk.notes))
                self.assertEqual(self.sentry_target(f, target), 'placed:%s:%s' % (row['npc'], row['instance']))
                self.assertEqual(f.mirror.active, before)
                visited.add(row['npc'])
                e = entry(q, 255 if len(visited) == 3 else 1)
                if e['seq'] == 1:
                    e['vars'][0] = 16 * len(visited) + int(1012359 in visited)
                    e['vars'][1] = int(1013498 in visited) + 16 * int(1012360 in visited)
                response = dict(type='quest-update', entry=e)
                result = f.on_rules(response)
                self.assertFalse(result.ignored_reply, result.notes)
                self.assertEqual(f.mirror.active[q]['seq'], e['seq'])
                self.assertEqual(f.mirror.active[q]['vars'], e['vars'])
                self.assertTrue(f.on_rules(response).ignored_reply)
                self.assertIsNone(self.sentry_target(f, target))
                self.assertNotIn(q, f.mirror.completed)
            f, row = self.flow_at(q, -1, f.mirror)
            request = self.deliver(f, q, row, choice=5825)
            self.assertEqual(f.on_rules(self.reply(request)).finished, [q])
            self.assertIn(q, f.mirror.completed)

    def test_sentries_reject_unknown_or_ambiguous_placements(self):
        q = 67129
        f, row = self.flow_at(q, 1)
        f.table = copy.deepcopy(f.table)
        instance = row['instance']
        npc = f.table.by_instance[instance]
        for target in (row['npc'], instance, (1 << 32) | row['npc'], (2 << 32) | instance,
                       (1 << 40) | self.target(row), 0):
            self.assertIsNone(self.sentry_target(f, target, 'placed:1013498:5885258'))
        # Other NPCs keep their existing target format and cannot count as a sentry.
        self.assertEqual(self.sentry_target(f, (1 << 32) | 5885259), '1013499')
        actor = 0x40001111
        f.table.spawned[actor] = ('npc', npc)
        self.assertIsNone(self.sentry_target(f, actor))
        f.table.entity_of[('npc', instance)] = actor
        self.assertEqual(self.sentry_target(f, actor), 'placed:1013498:5885258')
        for bad in ('zone', 'job', 'level', 'prerequisite', 'range', 'nan', 'role', 'gate', 'count', 'switch', 'slot'):
            with self.subTest(bad=bad):
                f, row = self.flow_at(q, 1)
                f.table = copy.deepcopy(f.table)
                npc = f.table.by_instance[instance]
                if bad == 'zone':
                    f.table.territory = 397
                if bad == 'job':
                    f.mirror.job_id = 36
                if bad == 'level':
                    f.mirror.level -= 1
                if bad == 'prerequisite':
                    f.mirror.completed.clear()
                if bad == 'range':
                    f.attune_position[1] += 6.01
                if bad == 'nan':
                    f.attune_position[0] = float('nan')
                if bad == 'role':
                    npc['handlers'] = []
                if bad == 'gate':
                    npc['spawn']['questIds'] = []
                if bad == 'count':
                    f.mirror.active[q]['vars'][0] = 16
                if bad == 'slot':
                    f.mirror.active[q]['slot'] = 30
                with patch.dict(os.environ, {'OF_QUEST_EMOTE': '0'} if bad == 'switch' else {}):
                    self.assertIsNone(self.sentry_target(f, self.target(row)))

    def test_sentries_reject_wrong_and_unrequested_progress(self):
        q = 67129
        f, row = self.flow_at(q, 1)
        before = copy.deepcopy(f.mirror.active)
        e = entry(q, 1)
        e['vars'][:2] = [16, 1]
        response = dict(type='quest-update', entry=e)
        self.assertTrue(f.on_rules(response).ignored_reply)
        self.assertEqual(self.sentry_target(f, self.target(row)), 'placed:1013498:5885258')
        bad_entries = [entry(q, 255), entry(q, 1), dict(e, slot=5), dict(e, seq=True), dict(e, vars=[16, 1]),
                       dict(e, vars=[17, 0, 0, 0, 0, 0]), dict(e, vars=[16, 1, 1, 0, 0, 0])]
        for msg in [dict(response, entry=bad) for bad in bad_entries] + [
                dict(response, type='quest-result', questId=q, op='emote'),
                dict(response, reward=dict(gil=545)), dict(response, completeFlag=True)]:
            self.assertTrue(f.on_rules(msg).ignored_reply)
            self.assertEqual(f.mirror.active, before)
        self.assertFalse(f.on_rules(response).ignored_reply)

    def test_new_placement_pack_is_optional_and_preserves_prior_routes(self):
        old = (67136, 67178, 67891, 69546, 69549, 69550, 70062)
        with patch.dict(os.environ, OF_E27_EXPANSION_NPCS='0'):
            self.assertEqual(ex.ids(), old)
            reduced = ef.QuestPlans(dict(quests=[]))
            self.assertEqual(trial.apply(reduced), list(old))
            self.assertEqual(tuple(reduced.quests), old)
            for q in (67125, 67127, 67132, 67149, 67778, 67121, 67122, 67128, 67129):
                with patch.dict(os.environ, OF_EXPANSION_QUEST_TRIAL=str(q)):
                    self.assertFalse(trial.enabled())
                    self.assertEqual(trial.apply(ef.QuestPlans(dict(quests=[]))), [])
        # An existing session cannot lose its guards by reapplying with another selection.
        with patch.dict(os.environ, OF_EXPANSION_QUEST_TRIAL='67127'):
            self.assertFalse(trial.apply(reduced))
            self.assertEqual(tuple(reduced.quests), old)
        with patch.dict(os.environ, OF_EXPANSION_QUEST_TRIAL='67125,67126'):
            self.assertFalse(trial.enabled())

    def test_67149_requires_explicit_territory_and_quest_selection(self):
        previous = tuple(q for q in ALL if q != 67149)
        for off in ('', '0', 'true'):
            with patch.dict(os.environ, OF_E27_HW_398=off):
                self.assertEqual(ex.ids(), previous)
                plans = ef.QuestPlans(dict(quests=[]))
                self.assertEqual(trial.apply(plans), list(previous))
                self.assertNotIn(67149, plans.quests)
                with patch.dict(os.environ, OF_EXPANSION_QUEST_TRIAL='67149'):
                    self.assertFalse(trial.enabled())
        with patch.dict(os.environ, OF_QUEST_TRIAL='67149', OF_EXPANSION_QUEST_TRIAL=''):
            self.assertFalse(trial.enabled())
        with patch.dict(os.environ, OF_EXPANSION_QUEST_TRIAL='67149'):
            self.assertEqual(ex.ids(), (67149,))
            f, row = self.flow_at(67149)
            f.mirror.completed.clear()
            self.assertNotIn(f.table.by_instance[row['instance']], f.table.visible(f.mirror, f.plans))
            self.assertEqual(f.on_talk(self.target(row), 67149).finished, [67149])
            f.mirror.completed.add(67148)
            self.start(f, 67149, row)
            self.assertFalse(f.on_scene_return(67149, 0, 0, [1, 0, 0]).rules)
            with patch.dict(os.environ, OF_E27_HW_398='0'):
                ended = f.on_scene_return(67149, 1, 0, [0, 0])
                self.assertEqual(ended.finished, [67149])
                self.assertFalse(ended.rules)
            self.assertNotIn(67149, f.mirror.active)

    def test_67149_all_five_choices_use_the_original_sequence_and_one_host_reply(self):
        q = 67149
        route = self.routes[q]
        self.assertEqual(route['previous'], [67148])
        self.assertEqual(route['optionalItems'], [10983, 11007, 11031, 11055, 11079])
        self.assertEqual([(r['territory'], r['seq'], r['instance'], r['scenes']) for r in route['steps']],
                         [(398, 0, 5856606, [0, 1]), (398, 1, 5864394, [4]), (398, 255, 5802613, [8])])
        for index, item in enumerate(route['optionalItems']):
            previous = None
            for ix, row in enumerate(route['steps']):
                f, _ = self.flow_at(q, ix, previous)
                previous = f.mirror
                request = self.deliver(f, q, row, choice=item if row['seq'] == 255 else None)
                self.assertEqual(request.get('choice'), index if row['seq'] == 255 else None)
                response = self.reply(request)
                self.assertEqual(f.on_rules(response).finished, [q])
                self.assertTrue(f.on_rules(response).ignored_reply)
            self.assertIn(q, previous.completed)
            self.assertNotIn(q, previous.active)

    def test_placement_requires_native_quest_link_at_the_current_stage(self):
        for q in (67125, 67127, 67132, 67149, 67778):
            for ix in range(len(self.routes[q]['steps'])):
                f, row = self.flow_at(q, ix)
                f.table = copy.copy(f.table)
                f.table.by_instance = dict(f.table.by_instance)
                actor = copy.deepcopy(f.table.by_instance[row['instance']])
                f.table.by_instance[row['instance']] = actor
                self.start(f, q, row)
                link, = [h for h in actor['handlers'] if h.get('questId') == q]
                link['handlerId'] += 1
                reply = f.on_scene_return(q, row['scenes'][0], 0, [1, 0, 0])
                self.assertEqual(reply.finished, [q])
                self.assertFalse(reply.rules)
                self.assertFalse(any('flow error' in note for note in reply.notes))
            f, row = self.flow_at(q)
            self.start(f, q, row)
            with patch.dict(os.environ, OF_E27_EXPANSION_NPCS='0'):
                reply = f.on_scene_return(q, 0, 0, [1, 0, 0])
                self.assertEqual(reply.finished, [q])
                self.assertFalse(reply.rules)

    def test_67778_scene_four_requires_the_ordered_clips_and_one_finished_scene(self):
        q = 67778
        f, row = self.flow_at(q, 2)
        self.assertEqual((row['territory'], row['instance'], row['npc']), (418, 6210943, 1016807))
        self.start(f, q, row)
        self.assertTrue(f.waiting_scene_return())
        self.assertTrue(f.using_cutscene_hold())
        run = f.open[q].ctx['run']
        self.assertEqual([c['id'] for c in run.by_scene[4]['cutscenes']], [1171, 1172])
        self.assertFalse(f.on_yield(q, 4, 1, []).rules)
        self.assertFalse(f.release_all().rules)
        self.assertFalse(f.on_scene_return(q, 4, 0, [0, 0]).rules)
        self.assertEqual(f.mirror.active[q]['seq'], 2)
        for scene, status, args in [(4, 0x32, object()), (4, 0, []), (4, 0, [0]), (4, 0, [1, 0, 0]),
                                    (2, 0, [0, 0]), (6, 0, [0, 0])]:
            f, row = self.flow_at(q, 2)
            self.start(f, q, row)
            step = f.on_scene_return(q, scene, status, args)
            self.assertFalse(step.rules)
            self.assertEqual(step.finished, [q])
            self.assertFalse(any('flow error' in note for note in step.notes))
        f, row = self.flow_at(q, 2)
        self.start(f, q, row)
        run = f.open[q].ctx['run']
        original = run.on_return

        def lost_confirmation(scene, args):
            result = original(scene, args)
            run.outcome.pop('cutsceneDone')
            return result

        with patch.object(run, 'on_return', side_effect=lost_confirmation):
            incomplete = f.on_scene_return(q, 4, 0, [7, 8])
        self.assertEqual(incomplete.finished, [q])
        self.assertFalse(incomplete.rules)
        original_read = ex._read

        def reordered(path):
            data = original_read(path)
            if path == HERE.parents[1] / 'data/story/scenes/67778.json':
                script = json.loads(data)
                scene, = [s for s in script['scenes'] if s['scene'] == 4]
                steps = scene['steps']
                steps[1], steps[3] = steps[3], steps[1]
                return json.dumps(script).encode()
            return data

        with patch.object(ex, '_read', side_effect=reordered), patch.dict(os.environ, OF_EXPANSION_QUEST_TRIAL='67778'):
            self.assertEqual(trial.apply(ef.QuestPlans(dict(quests=[]))), [])

    def test_unavailable_actor_phase_and_wrong_job(self):
        for q in ALL:
            for bad in ('prev', 'level', 'job', 'limited', 'done', 'stage', 'actor', 'zone', 'position', 'distance', 'nan'):
                with self.subTest(q=q, bad=bad):
                    f, row = self.flow_at(q)
                    target = self.target(row)
                    if bad == 'prev':
                        f.mirror.completed.clear()
                    elif bad == 'level':
                        f.mirror.level -= 1
                    elif bad == 'job':
                        f.mirror.job_id = 8
                    elif bad == 'limited':
                        f.mirror.job_id = 36
                    elif bad == 'done':
                        f.mirror.completed.add(q)
                    elif bad == 'stage':
                        f.mirror.apply_entry(entry(q, 2))
                    elif bad == 'actor':
                        target = (1 << 32) | row['npc']  # by-base fallback is not proof of this placement
                    elif bad == 'zone':
                        f.table = copy.copy(f.table)
                        f.table.territory += 1
                    elif bad == 'position':
                        f.attune_position = None
                    elif bad == 'distance':
                        f.attune_position[1] += 6.01
                    elif bad == 'nan':
                        f.attune_position[2] = float('nan')
                    step = f.on_talk(target, q)
                    self.assertFalse(step.rules)
                    self.assertNotIn(q, f.open)
                    self.assertEqual(step.finished, [q])
                    self.assertNotIn('EventPlay', [p[0] for p in step.packets])
                    self.assertFalse(any('flow error' in note for note in step.notes))

    def test_live_placement_and_exact_range_boundary(self):
        q = 69546
        f, row = self.flow_at(q, 1)
        f.attune_position[1] += 6
        self.deliver(f, q, row)
        for bad in ('instance', 'territory', 'location', 'spawn', 'slot'):
            f, row = self.flow_at(q, 1)
            f.table = copy.copy(f.table)
            f.table.by_instance = dict(f.table.by_instance)
            npc = copy.deepcopy(f.table.by_instance[row['instance']])
            f.table.by_instance[row['instance']] = npc
            self.start(f, q, row)
            if bad == 'instance':
                npc['instanceId'] += 1
            elif bad == 'territory':
                npc['levelRow']['territory'] += 1
            elif bad == 'location':
                npc['position'][0] += .03
            elif bad == 'spawn':
                npc['spawn']['questIds'] = []
            elif bad == 'slot':
                f.mirror.active[q].pop('slot')
            out = f.on_scene_return(q, row['scenes'][0], 0, [0, 0])
            self.assertEqual(out.finished, [q])
            self.assertFalse(out.rules, bad)
            self.assertFalse(any('flow error' in note for note in out.notes))

    def test_partial_cancelled_unexpected_and_stale_returns(self):
        q = 70062
        for scene, status, params in [(0, 0, [0, 0, 0]), (0, 0, [1]), (0, 0, [1, 0]),
                                      (0, 0, [True, 0, 0]), (0, 0, [1, 1, 0, 0]),
                                      (0, 0x32, object()), (1, 0, [0, 0]), (2, 0, [0, 0])]:
            f, row = self.flow_at(q)
            self.start(f, q, row)
            stop = f.on_scene_return(q, scene, status, params)
            self.assertEqual(stop.finished, [q])
            self.assertFalse(stop.rules)
            self.assertFalse(any('flow error' in note for note in stop.notes))
        for reason in ('cancel', 'moved', 'switch-off', 'changed', 'predecessor', 'duplicate', 'bad-talk'):
            with self.subTest(reason=reason):
                f, row = self.flow_at(q)
                self.start(f, q, row)
                self.assertFalse(f.on_scene_return(q, 0, 0, [1, 0, 0]).rules)
                if reason == 'bad-talk':
                    bad = f.on_scene_return(q, 1, 0, [0, 0, 0])
                else:
                    self.assertFalse(f.on_scene_return(q, 1, 0, [0, 0]).rules)
                    if reason == 'moved':
                        f.attune_position[1] += 7
                    if reason == 'changed':
                        f.mirror.apply_entry(entry(q, 255))
                    if reason == 'predecessor':
                        f.mirror.completed.clear()
                    with patch.dict(os.environ, {ex.SWITCH: ''} if reason == 'switch-off' else {}):
                        bad = f.on_scene_return(q, 1 if reason == 'duplicate' else 2,
                                                0x32 if reason == 'cancel' else 0, [0, 0])
                self.assertFalse(bad.rules)
                self.assertEqual(bad.finished, [q])
                self.assertFalse(f.on_scene_return(q, 2, 0, [0, 0]).rules)

    def test_reward_choice_and_slot_change(self):
        for q in (67125, 67127, 67132, 67149, 67778, 69546, 69550, 67122, 67129):
            items = self.routes[q]['optionalItems']
            for choice in (len(items)-1, items[-1]):
                f, row = self.flow_at(q, -1)
                msg = self.deliver(f, q, row, choice=choice)
                self.assertEqual(msg['choice'], len(items)-1)
            for args in ([], [1], [0, 0], [1, len(items)], [1, 0xffffffff], [1, -1], [1, True]):
                f, row = self.flow_at(q, -1)
                self.start(f, q, row)
                for scene in row['scenes'][:-1]:
                    self.assertFalse(f.on_scene_return(q, scene, 0, [0, 0]).rules)
                step = f.on_scene_return(q, row['scenes'][-1], 0, args + [0, 0])
                self.assertEqual(step.finished, [q])
                self.assertFalse(step.rules)
                self.assertNotIn(q, f.mirror.completed)
            f, row = self.flow_at(q, -1)
            self.start(f, q, row)
            for scene in row['scenes'][:-1]:
                self.assertFalse(f.on_scene_return(q, scene, 0, [0, 0]).rules)
            f.mirror.active[q]['slot'] += 1
            self.assertFalse(f.on_scene_return(q, row['scenes'][-1], 0, [1, 0, 0, 0]).rules)

    def test_late_or_malformed_receipts_cannot_touch_the_journal(self):
        q = 67136
        for ix in range(3):
            f, row = self.flow_at(q, ix)
            request = self.deliver(f, q, row)
            good = self.reply(request)
            before = copy.deepcopy(f.mirror.active)
            invalid = [dict(ctx=99), dict(questId=69546), dict(accepted=1), dict(op='interact'),
                       dict(slot=31), dict(type='quest-update'), dict(updated=[entry(q, 255)])]
            if ix != 2:
                invalid.extend([dict(entry=entry(q, 2)), dict(entry=entry(q, 1, slot=3)),
                                dict(entry=dict(good['entry'], vars=None)), dict(completeFlag=True)])
            else:
                invalid.extend([dict(cleared=False), dict(completeFlag=False), dict(entry=entry(q, 1))])
            for changes in invalid:
                rejected = f.on_rules(dict(good, **changes))
                self.assertTrue(rejected.ignored_reply, changes)
                self.assertFalse(rejected.packets)
                self.assertEqual(f.mirror.active, before)
                self.assertNotIn(q, f.mirror.completed)
                self.assertIn(q, f.open)
            refused = f.on_rules(dict(type='quest-result', op=request['op'], questId=q, ctx=request['ctx'],
                                      accepted=False, reason='requirements'))
            self.assertEqual(refused.finished, [q])
            self.assertTrue(f.on_rules(good).ignored_reply)
            self.assertEqual(before, f.mirror.active)
            self.assertNotIn(q, f.mirror.completed)
        self.assertTrue(self.plans.expansion_quests.matches_reply(f, dict(type='quest-result', questId=65643, ctx=501)))


if __name__ == '__main__':
    unittest.main()
