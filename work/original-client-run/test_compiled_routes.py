"""Local route replay via EventFlow, with synthetic journal/scene returns and no service."""
import copy
import itertools
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compiled_routes as compiled
import expansion_quests as ex
import event_flow as ef
import quest_trial as trial
import test_expansion_quests as legacy

ENV = {key: '1' for key in compiled.GATES}
PROOF = 'OF_EXPANSION_SCENE_PROOF'
DATA = ex._DATA.parent


class RouteTests(unittest.TestCase):
    flow_at = legacy.ExpansionTests.flow_at
    start = legacy.ExpansionTests.start
    target = staticmethod(legacy.ExpansionTests.target)
    reply = legacy.ExpansionTests.reply

    @classmethod
    def setUpClass(cls):
        env = patch.dict(os.environ, dict(ENV, OF_EXPANSION_SCENE_PROOF='1'), clear=True)
        env.start()
        cls.addClassCleanup(env.stop)
        cls.routes = compiled.manifest(ex._DATA, ex._read)
        cls.plans = ef.QuestPlans.load(str(DATA / 'quests/playable.json'))
        cls.added = trial.apply(cls.plans)
        cls.overlay = [q for q, r in cls.routes.items() if r['requiresSceneProof']]
        cls.fades = {q: r['terminalFadeSites'] for q, r in cls.routes.items() if r['terminalFadeSites']}
        cls.reports = [q for q, r in cls.routes.items() if r['steps'][-1]['cutscenes']]
        cls.before_reward = [q for q in cls.reports if cls.routes[q]['steps'][-1]['scenes'][-1]
                             not in cls.routes[q]['steps'][-1]['cutscenes']]
        zones = {s['territory'] for r in cls.routes.values() for s in r['steps']}
        cls.tables = {t: ef.NpcTable.load_runtime(str(DATA), t) for t in zones}

    def setUp(self):
        self.contexts = itertools.count(1)

    def test_manifest_gates_and_legacy_selection(self):
        self.assertEqual((len(self.routes), len(self.overlay)), (19, 4))
        self.assertEqual((len(self.reports), len(self.before_reward)), (6, 3))
        self.assertEqual((len(self.fades), sum(map(len, self.fades.values()))), (17, 24))
        self.assertEqual(set(self.overlay) | self.fades.keys(), set(self.routes))
        self.assertEqual(set(self.overlay) & self.fades.keys(), {67988, 70287})
        self.assertEqual(self.fades[70287], [dict(seq=1, scene=3, i=222)])
        self.assertEqual(self.fades[68081], [dict(seq=0, scene=1, i=129)])
        self.assertEqual(self.added, list(self.routes))
        self.assertEqual(ex.ids(), tuple(self.added))
        self.assertEqual(trial.apply(self.plans), [])
        for invalid in ('all', str(self.added[0]), ','.join([str(legacy.ALL[0])] * 2)):
            with patch.dict(os.environ, {ex.SWITCH: invalid}):
                self.assertEqual(ex.ids(), ())
                self.assertEqual(trial.apply(ef.QuestPlans(dict(quests=[]))), [])
        for gate in compiled.GATES:
            with self.subTest(gate=gate), patch.dict(os.environ, {gate: 'true'}), \
                    patch.object(ex, '_read', side_effect=AssertionError('closed route gate read data')):
                self.assertEqual(ex.ids(), ())
                self.assertEqual(trial.apply(ef.QuestPlans(dict(quests=[]))), [])
        with patch.dict(os.environ, {PROOF: '0', trial.SWITCH: ','.join(map(str, self.routes))}):
            self.assertEqual(trial.ids(), [])
            self.assertEqual(ex.ids(), ())
            self.assertTrue(set(self.routes) <= set(ex.reserved_ids()))
            self.assertEqual(trial.apply(ef.QuestPlans(dict(quests=[]))), [])
        with patch.dict(os.environ, legacy.ENV):
            self.assertEqual(trial.apply(ef.QuestPlans(dict(quests=[]))), list(legacy.ALL) + self.added)
            with patch.object(compiled, 'MANIFEST_SHA256', '0' * 64):
                self.assertEqual(trial.apply(ef.QuestPlans(dict(quests=[]))), list(legacy.ALL))
            with patch.object(ex, '_DIGEST', '0' * 64):
                self.assertEqual(trial.apply(ef.QuestPlans(dict(quests=[]))), self.added)

    def test_selection_checks_do_not_reread_sources_or_bypass_installation_checks(self):
        with patch.object(ex, '_read', wraps=ex._read) as read:
            for _ in range(25):
                self.assertTrue(trial.enabled())
                self.assertEqual(ex.ids(), tuple(self.added))
                self.assertEqual(set(ex.reserved_ids()), set(legacy.ALL) | set(self.added))
            self.assertEqual(read.call_count, 1)
            with patch.dict(os.environ, {PROOF: '0'}):
                self.assertEqual(ex.ids(), ())
                self.assertTrue(set(self.routes) <= set(ex.reserved_ids()))
                self.assertEqual(read.call_count, 1)
            read.side_effect = ValueError('changed manifest')
            self.assertEqual(trial.apply(ef.QuestPlans(dict(quests=[]))), [])
            self.assertEqual(read.call_count, 2)

    def test_fade_order_resets_only_at_the_next_interaction(self):
        early = dict(method='FadeIn', kind='fade', i=0)
        late = dict(method='FadeOut', kind='fade', i=1)
        skip = dict(method='Skip', args=[dict(define='SKIP_FINALIZE_AUTO_FADEIN')])
        done = dict(method='return')
        data = {8: [early, late, skip, done], 3: [early, done]}
        # Playback may differ from numeric order. A new NPC click cannot restore the previous one.
        self.assertEqual(compiled._terminal_fade_sites([dict(seq=1, scenes=[8, 3])], data), [])
        self.assertEqual(compiled._terminal_fade_sites([dict(seq=1, scenes=[8]), dict(seq=255, scenes=[3])], data),
                         [dict(seq=1, scene=8, i=1)])
        for ambiguous in ([dict(early, condition='maybe'), late, done],
                          [early, dict(late, condition='maybe'), done],
                          [dict(done, condition='exit'), late, done], [done, late, done],
                          [early, dict(late, i=True), done], [early, dict(late, i=0), done],
                          [early, dict(late, method='Other'), done], [early, late]):
            with self.subTest(calls=ambiguous), self.assertRaises(ValueError):
                compiled._terminal_fade_sites([dict(seq=1, scenes=[8])], {8: ambiguous})

    def test_fade_evidence_requires_exact_order_identity_and_types(self):
        q = 67985
        a, b = self.fades[q]
        for invalid in (None, [], [a], [b, a], [a, a], [dict(a, seq=False), b], [dict(a, scene=True), b],
                        [dict(a, i=a['i']-1), b], [dict(a, extra=0), b], [dict(seq=0, scene=1), b]):
            row = dict(self.routes[q], terminalFadeSites=invalid)
            with self.subTest(sites=invalid), self.assertRaises(ValueError):
                ex._load(row)
        without = self.routes[q].copy()
        del without['terminalFadeSites']
        self.assertFalse(compiled.enabled(without))
        # A mismatched terminal fade on a basic route cannot suppress the reviewed siblings.
        routes = dict(self.routes)
        routes[q] = dict(routes[q], terminalFadeSites=[])
        with patch.object(compiled, 'manifest', return_value=routes):
            self.assertEqual(trial.apply(ef.QuestPlans(dict(quests=[]))), [i for i in self.added if i != q])

    def test_terminal_only_gate_rechecked_before_progress(self):
        q = 67985
        f, row = self.flow_at(q)
        self.start(f, q, row)
        first, last = row['scenes']
        self.assertFalse(f.on_scene_return(q, first, 0, [1, 9, 12]).rules)
        with patch.dict(os.environ, {PROOF: '0'}):
            self.assertFalse(f.on_scene_return(q, last, 0, [9, 12]).rules)
        self.assertNotIn(q, f.open)
        self.assertNotIn(q, f.mirror.active)

    def test_reject_only_the_changed_route(self):
        q = self.before_reward[0]
        lane = ex._DATA / self.routes[q]['lane']
        read = ex._read
        expected = [key for key in self.added if key != q]
        for folder in (lane, lane / 'scenes', ex._ROOT / 'data/story/msq/quests', ex._ROOT / 'data/story/scenes'):
            path = folder / f'{q}.json'
            with self.subTest(folder=folder), patch.object(ex, '_read', lambda p: read(p) + (b' ' if p == path else b'')):
                plans = ef.QuestPlans(dict(quests=[]))
                self.assertEqual(trial.apply(plans), expected)
                self.assertIsNone(plans.get(q))
        plans = ef.QuestPlans(dict(quests=[]))
        plans.quests[q] = existing = {'questId': q}
        self.assertEqual(trial.apply(plans), expected)
        self.assertIs(plans.get(q), existing)
        for key in ('instance', 'clipIds', 'interaction', 'original'):
            routes = copy.deepcopy(self.routes)
            row = routes[q]['steps'][-1]
            if key == 'interaction':
                row[key]['actor']['id'] += 1
            elif key == 'original':
                row[key]['instance'] += 1
            elif key == 'clipIds':
                row[key][0] += 1
            else:
                row[key] += 1
            with self.subTest(key=key), patch.object(compiled, 'manifest', return_value=routes):
                self.assertEqual(trial.apply(ef.QuestPlans(dict(quests=[]))), expected)

    def deliver(self, f, q, row, answer):
        self.start(f, q, row)
        for i, scene in enumerate(row['scenes']):
            self.assertEqual(f.using_cutscene_hold(), scene in row['cutscenes'])
            run = f.open[q].ctx['run']
            role = run.by_scene[scene]['role']
            args = {'offer': [1], 'reward': answer}.get(role, [])
            result = f.on_scene_return(q, scene, 0, args + [9, 12])
            self.assertFalse(result.finished)
            if i + 1 < len(row['scenes']):
                self.assertFalse(result.rules)
                self.assertEqual(run.cur, row['scenes'][i+1])
                self.assertEqual([p[0] for p in result.packets], ['EventPlay'])
        self.assertEqual(len(result.rules), 1, result.notes)
        rule, = result.rules
        expected = dict(type='quest-op', questId=q, op=row['op'], seq=row['seq'], npc=row['npc'],
                        instance=row['instance'], scene=row['scenes'][-1], scenes=row['scenes'], result=1,
                        ctx=f.open[q].pending_ctx)
        if row['cutscenes']:
            expected['cutsceneDone'] = row['cutscenes']
            self.assertEqual(run.outcome.get('cutsceneDone'), row['cutscenes'])
        if row['op'] == 'complete':
            items = self.routes[q]['optionalItems']
            expected['choice'] = -1 if not items else items.index(answer[1]) if answer[1] in items else answer[1]
        self.assertEqual(rule, expected)
        self.assertFalse(result.packets)
        return rule

    def test_all_routes_across_zones_wait_for_an_authoritative_reply(self):
        steps = scenes = 0
        for q, route in self.routes.items():
            mirror = None
            answer = [1, route['optionalItems'][-1]] if route['optionalItems'] else [1]
            for i, row in enumerate(route['steps']):
                with self.subTest(q=q, seq=row['seq']):
                    f, _ = self.flow_at(q, i, mirror)
                    mirror = f.mirror
                    self.assertIn(f.table.by_instance[row['instance']], f.table.visible(mirror, self.plans))
                    before = copy.deepcopy(mirror.active)
                    rule = self.deliver(f, q, row, answer)
                    self.assertEqual(before, mirror.active)
                    self.assertNotIn(q, mirror.completed)
                    self.assertFalse(f.on_scene_return(q, row['scenes'][-1], 0, [1, 9, 12]).rules)
                    reply = self.reply(rule)
                    self.assertTrue(f.on_rules(dict(reply, ctx=reply['ctx'] + 1)).ignored_reply)
                    self.assertEqual(f.on_rules(reply).finished, [q])
                    self.assertTrue(f.on_rules(reply).ignored_reply)
                    if row['seq'] == 255:
                        self.assertIn(q, mirror.completed)
                        self.assertNotIn(q, mirror.active)
                    else:
                        self.assertEqual(mirror.active[q]['seq'], route['steps'][i+1]['seq'])
                    steps += 1
                    scenes += len(row['scenes'])
        self.assertEqual((steps, scenes), (65, 90))

    def test_extra_talk_and_local_fade_cannot_skip_the_next_scene(self):
        checked = 0
        for q in self.overlay:
            for i, row in enumerate(self.routes[q]['steps']):
                if 'original' not in row:
                    continue
                for n, scene in enumerate(row['scenes'][:-1]):
                    with self.subTest(q=q, seq=row['seq'], scene=scene):
                        f, _ = self.flow_at(q, i)
                        self.start(f, q, row)
                        before = copy.deepcopy(f.mirror.active)
                        for earlier in row['scenes'][:n]:
                            self.assertFalse(f.on_scene_return(q, earlier, 0, [9, 12]).rules)
                        # No intermediate talk or standalone clip accepts a reward answer.
                        result = f.on_scene_return(q, scene, 0, [1, 0, 9, 12])
                        self.assertFalse(result.rules)
                        self.assertNotIn(q, f.open)
                        self.assertEqual(before, f.mirror.active)
                        self.assertNotIn(q, f.mirror.completed)
                        checked += 1
        self.assertEqual(checked, 6)

    def test_stale_or_refused_reward_preserves_journal(self):
        for q in self.reports:
            f, row = self.flow_at(q, -1)
            before = copy.deepcopy(f.mirror.active)
            rule = self.deliver(f, q, row, [1, 0])
            reply = self.reply(rule)
            with patch.dict(os.environ, {compiled.SWITCH: '0'}):
                self.assertTrue(f.on_rules(reply).ignored_reply)
            self.assertTrue(f.on_rules(dict(reply, slot=3)).ignored_reply)
            self.assertTrue(f.on_rules(dict(reply, completeFlag=False)).ignored_reply)
            refused = dict(reply, accepted=False, cleared=False, completeFlag=False)
            self.assertEqual(f.on_rules(refused).finished, [q])
            self.assertTrue(f.on_rules(reply).ignored_reply)
            self.assertEqual(before, f.mirror.active)
            self.assertNotIn(q, f.mirror.completed)

    def test_recheck_site_and_handler_on_return(self):
        q = self.overlay[0]
        for change in ('previous', 'job', 'distance', 'target', 'handler', 'gate'):
            f, row = self.flow_at(q)
            self.start(f, q, row)
            npc = f.open[q].ctx['npc']
            with self.subTest(change=change), patch.dict(os.environ), patch.dict(npc):
                if change == 'previous':
                    f.mirror.completed.clear()
                elif change == 'job':
                    f.mirror.job_id = 0
                elif change == 'distance':
                    f.attune_position[0] += 7
                elif change == 'target':
                    f.open[q].target += 1
                elif change == 'handler':
                    npc['handlers'] = [dict(h, handlerId=q+1) if h.get('questId') == q else h for h in npc['handlers']]
                else:
                    os.environ[PROOF] = '0'
                step = f.on_scene_return(q, row['scenes'][0], 0, [1, 9, 12])
                self.assertFalse(step.rules)
                self.assertNotIn(q, f.open)
                self.assertNotIn(q, f.mirror.active)

    def test_reject_missing_or_forged_clip_acknowledgements(self):
        for q in self.reports:
            for change in ('abort', 'clip', 'outcome', 'order', 'decline', 'bad-choice'):
                with self.subTest(q=q, change=change):
                    f, row = self.flow_at(q, -1)
                    self.start(f, q, row)
                    run = f.open[q].ctx['run']
                    first, last = row['scenes'][0], row['scenes'][-1]
                    if change == 'clip':
                        run.by_scene[row['cutscenes'][0]]['cutscenes'][0]['id'] += 1
                    if change == 'outcome':
                        run.outcome['cutsceneDone'] = [first]
                    if change in ('decline', 'bad-choice'):
                        for scene in row['scenes'][:-1]:
                            self.assertFalse(f.on_scene_return(q, scene, 0, [9, 12]).rules)
                    scene = last if change == 'order' else run.cur
                    if change == 'order' and first == last:
                        scene -= 1
                    args = [0] if change == 'decline' else [1, 999999] if change == 'bad-choice' else [1] if scene == last else []
                    step = f.on_scene_return(q, scene, 1 if change == 'abort' else 0, args + [9, 12])
                    self.assertFalse(step.rules)
                    self.assertNotIn(q, f.open)
                    self.assertNotIn(q, f.mirror.completed)

    def test_preceding_clip_is_mandatory_even_with_a_valid_reward(self):
        for q in self.before_reward:
            f, row = self.flow_at(q, -1)
            self.start(f, q, row)
            last = row['scenes'][-1]
            for scene in row['scenes'][:-1]:
                self.assertFalse(f.on_scene_return(q, scene, 0, [9, 12]).rules)
            f.open[q].ctx['run'].outcome.pop('cutsceneDone')
            self.assertFalse(f.on_scene_return(q, last, 0, [1, 0, 9, 12]).rules)
            self.assertNotIn(q, f.mirror.completed)

    def test_index_and_empty_reward_answers(self):
        for q in self.reports:
            for answer in ([1, 0], [1, 0xffffffff]) if not self.routes[q]['optionalItems'] else ([1, 0],):
                f, row = self.flow_at(q, -1)
                self.deliver(f, q, row, answer)


if __name__ == '__main__':
    unittest.main()
