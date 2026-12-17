"""Offline tests for the 5.x projection using existing EventFlow and synthetic host replies."""
import copy
import itertools
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import event_flow as ef
import expansion_quests as ex
import expansion_scene_proof as proof
import quest_trial as trial
from test_expansion_quests import ENV, entry

DATA = ex._DATA.parent
CHANGED = ((69546, 1), (69546, 255), (69550, 1))


class SceneChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = patch.dict(os.environ, dict(ENV, OF_EXPANSION_SCENE_PROOF='1'), clear=True)
        env.start()
        cls.addClassCleanup(env.stop)
        cls.plans = ef.QuestPlans.load(str(DATA / 'quests/playable.json'))
        if trial.apply(cls.plans) != list(ex.ALLOWED):
            raise AssertionError('expected all 16 existing routes')
        cls.base = ex._manifest()
        cls.active = cls.plans.expansion_quests
        cls.tables = {}
        for qid in (69546, 69550, 67778, 70062):
            for row in cls.active.routes[qid]['steps']:
                area = row['territory']
                if area not in cls.tables:
                    cls.tables[area] = ef.NpcTable.load_runtime(str(DATA), area)

    def at(self, q, seq, mirror=None):
        route = self.active.routes[q]
        row, = (r for r in route['steps'] if r['seq'] == seq)
        if mirror is None:
            mirror = ef.QuestMirror()
            mirror.level, mirror.job_id = route['level'], 25
            mirror.completed = set(route['previous'])
            if seq:
                mirror.apply_entry(entry(q, seq))
        docs = trial.scene_docs(ef.sf.SceneDocs(str(DATA / 'quests/scenes')))
        f = ef.EventFlow(self.tables[row['territory']], self.plans, mirror, scene_docs=docs)
        f._ctx = itertools.count(1)
        f.attune_position = list(row['position'])
        return f, row

    def open(self, q, seq, mirror=None):
        f, row = self.at(q, seq, mirror)
        step = f.on_talk((1 << 32) | row['instance'], q)
        self.assertFalse(step.rules)
        self.assertIn(q, f.open, step.notes)
        run = f.open[q].ctx['run']
        self.assertEqual(run.cur, row['scenes'][0])
        return f, row, run

    def last(self, q, seq):
        f, row, run = self.open(q, seq)
        self.assertFalse(f.using_cutscene_hold())
        progress = f.on_scene_return(q, row['scenes'][0], 0, [9, 12])
        self.assertFalse(progress.rules, progress.notes)
        self.assertFalse(progress.finished)
        self.assertEqual(run.cur, row['scenes'][1])
        self.assertTrue(f.using_cutscene_hold())
        self.assertTrue(f.waiting_scene_return())
        self.assertNotIn('cutsceneDone', run.outcome)
        return f, row, run

    def test_opt_in_preserves_base_manifest_and_unrelated_routes(self):
        self.assertEqual(self.base, ex._manifest())
        self.assertEqual(len(self.active.routes), 16)
        for q in self.base:
            if q not in proof.QUESTS:
                self.assertEqual(self.active.routes[q], self.base[q])
            else:
                self.assertEqual(self.active.routes[q]['steps'][0], self.base[q]['steps'][0])
                self.assertEqual(self.active.routes[q]['optionalItems'], self.base[q]['optionalItems'])
        self.assertEqual(self.active.routes[69550]['steps'][-1], self.base[69550]['steps'][-1])
        for value in ('0', '', 'true'):
            with patch.dict(os.environ, {proof.SWITCH: value}), patch.object(proof, 'CLIPS', HERE/'absent'):
                plans = ef.QuestPlans(dict(quests=[]))
                expected = [qid for qid in ex.ALLOWED if qid not in proof.QUESTS]
                self.assertEqual(trial.apply(plans), expected)
                with patch.dict(os.environ, {ex.SWITCH:'69546,69550'}):
                    self.assertFalse(ex.ids())
                    self.assertFalse(trial.enabled())
        for selected in ('69546', '69550', '70062', '69546,69546'):
            with patch.dict(os.environ, {ex.SWITCH: selected}):
                plans = ef.QuestPlans(dict(quests=[]))
                self.assertEqual(trial.apply(plans), [int(selected)] if ',' not in selected else [])
        with patch.dict(os.environ, OF_SCENES_NEW='0'):
            self.assertFalse(ex.ids())

    def test_reject_changed_sources_only_for_dependent_routes(self):
        original = ex._read
        for path in (proof.CLIPS, ex._ROOT/'data/story/scenes/69550.json', ex._ROOT/'data/story/msq/quests/69546.json',
                     ex._DATA/'e28-xdef-shb-4/69546.json', ex._DATA/'e28-xdef-shb-4/scenes/69550.json'):
            with self.subTest(path=path.name), patch.object(ex, '_read', side_effect=lambda p: original(p) + (b' ' if p == path else b'')):
                plans = ef.QuestPlans(dict(quests=[]))
                blocked = set(proof.QUESTS) if path == proof.CLIPS else {int(path.stem)}
                expected = [q for q in ex.ALLOWED if q not in blocked]
                self.assertEqual(trial.apply(plans), expected)
                self.assertEqual(list(plans.quests), expected)
                self.assertEqual(list(plans.expansion_quests.docs), expected)
                for q in set(proof.QUESTS) - blocked:
                    self.assertEqual(plans.expansion_quests.routes[q], self.active.routes[q])
            self.assertEqual(self.base, ex._manifest())
        damaged = copy.deepcopy(self.base)
        damaged[69546]['steps'][1]['instance'] += 1
        with patch.object(ex, '_manifest', return_value=damaged):
            self.assertEqual(trial.apply(ef.QuestPlans(dict(quests=[]))), [q for q in ex.ALLOWED if q != 69546])

    def test_both_routes_wait_for_the_expected_clip_and_host(self):
        for q, expected in ((69546, [[0,1], [3,4], [8,9]]), (69550, [[0,1], [4,5], [11]])):
            mirror = None
            for seq, numbers in zip((0, 1, 255), expected):
                f, row, run = self.open(q, seq, mirror)
                mirror = f.mirror
                before = copy.deepcopy(mirror.active)
                self.assertEqual(row['scenes'], numbers)
                for scene in numbers:
                    is_clip = scene in row['cutscenes']
                    self.assertEqual(f.waiting_scene_return(), is_clip)
                    self.assertEqual(f.using_cutscene_hold(), is_clip)
                    if is_clip:
                        self.assertEqual([v['id'] for v in run.by_scene[scene]['cutscenes']], row['clipIds'])
                    args = [1] if scene == 0 else [1, 2] if scene in (9, 11) else []
                    out = f.on_scene_return(q, scene, 0, args+[9,12])
                    self.assertFalse(out.finished, out.notes)
                    if scene != numbers[-1]:
                        self.assertFalse(out.rules)
                        self.assertNotIn('cutsceneDone', run.outcome)
                self.assertEqual(mirror.active, before)
                self.assertFalse(f.using_cutscene_hold())
                request, = out.rules
                wanted = dict(type='quest-op', questId=q, ctx=f.open[q].pending_ctx, op=row['op'], seq=seq,
                              scene=numbers[-1], scenes=numbers, npc=row['npc'], instance=row['instance'], result=1)
                if row['cutscenes']:
                    wanted.update(cutsceneDone=row['cutscenes'])
                    self.assertEqual(run.outcome['cutsceneDone'], row['cutscenes'])
                if seq == 255:
                    wanted.update(choice=2)
                self.assertEqual(request, wanted)
                self.assertFalse(f.on_scene_return(q, scene, 0, [1,2,9,12]).rules)
                answer = dict(type='quest-result', op=row['op'], questId=q, ctx=request['ctx'], accepted=True,
                              slot=4, entry=None if seq == 255 else entry(q, 1 if seq == 0 else 255),
                              cleared=seq == 255, completeFlag=seq == 255, updated=[], reward=None)
                self.assertTrue(f.on_rules(dict(answer, ctx=99)).ignored_reply)
                self.assertEqual(f.on_rules(answer).finished, [q])
                self.assertTrue(f.on_rules(answer).ignored_reply)
            self.assertIn(q, mirror.completed)

    def test_cancelled_or_out_of_order_never_progress(self):
        for q, seq in CHANGED:
            for why in ('first-cancel', 'skip', 'extra', 'repeat', 'cancel', 'timeout', 'moved', 'switch',
                        'changed-slot', 'incomplete', 'wrong-clip', 'bad-target', 'precredited'):
                with self.subTest(q=q, seq=seq, why=why):
                    f, row, run = self.open(q, seq)
                    first, last = row['scenes']
                    if why in ('first-cancel','skip','extra'):
                        step = f.on_scene_return(q, last if why == 'skip' else first, int(why == 'first-cancel'),
                                                 [1,9,12] if why == 'extra' else [9,12])
                    else:
                        self.assertFalse(f.on_scene_return(q, first, 0, [9,12]).rules)
                        args = [1,0,9,12] if seq == 255 else [9,12]
                        if why == 'changed-slot':
                            f.mirror.active[q]['slot'] += 1
                        if why == 'moved':
                            f.attune_position[0] += 6.01
                        if why == 'wrong-clip':
                            run.by_scene[last]['cutscenes'][0]['id'] += 1
                        if why == 'bad-target':
                            f.open[q].target = row['instance']
                        if why == 'precredited':
                            run.outcome['cutsceneDone'] = [last]
                        if why == 'incomplete':
                            args = [1]
                        with patch.dict(os.environ, {proof.SWITCH:'0'} if why == 'switch' else {}):
                            step = (f.release_all() if why == 'timeout' else
                                    f.on_scene_return(q, first if why == 'repeat' else last,
                                                      0x32 if why == 'cancel' else 0, args))
                    self.assertFalse(step.rules)
                    self.assertNotIn(q, f.open)
                    self.assertFalse(f.on_scene_return(q, last, 0, [9,12]).rules)
                    self.assertEqual(f.mirror.active[q]['seq'], seq)
                    self.assertNotIn(q, f.mirror.completed)
                    self.assertFalse(any('flow error' in n for n in step.notes))

    def test_scene_9_requires_a_valid_reward(self):
        for args in ([], [1], [0, 2], [1, 4], [1, True], [1, -1], [1, 0xffffffff]):
            f, row, run = self.last(69546, 255)
            stopped = f.on_scene_return(69546, 9, 0, args + [9,12])
            self.assertFalse(stopped.rules)
            self.assertEqual(stopped.finished, [69546])
            self.assertNotIn('cutsceneDone', run.outcome)
        for index, item in enumerate(self.active.routes[69546]['optionalItems']):
            for value in (index, item):
                f, row, run = self.last(69546, 255)
                op, = f.on_scene_return(69546, 9, 0, [1,value,9,12]).rules
                self.assertEqual((op['choice'], op['cutsceneDone']), (index, [9]))

    def test_lost_runner_confirmation_cannot_be_inferred(self):
        for q, seq in CHANGED:
            f, row, run = self.last(q, seq)
            original = run.on_return
            def lose(scene, args):
                step = original(scene, args)
                run.outcome.clear()
                return step
            with patch.object(run, 'on_return', side_effect=lose):
                step = f.on_scene_return(q, row['scenes'][-1], 0, [1,0,9,12] if seq == 255 else [9,12])
            self.assertFalse(step.rules)
            self.assertEqual(step.finished, [q])

    def test_67778_and_70062_keep_existing_semantics(self):
        f, row, run = self.open(67778, 2)
        self.assertEqual([v['id'] for v in run.by_scene[4]['cutscenes']], [1171,1172])
        op, = f.on_scene_return(67778, 4, 0, [0,0]).rules
        self.assertEqual((op['scenes'], op['cutsceneDone']), ([4],[4]))
        f, row, run = self.open(70062, 0)
        self.assertFalse(f.on_scene_return(70062, 0, 0, [1,0,0]).rules)
        self.assertFalse(f.on_scene_return(70062, 1, 0, [0,0]).rules)
        self.assertEqual([v['id'] for v in run.by_scene[2]['cutscenes']], [2810,2811,2812])
        self.assertTrue(f.waiting_scene_return())
        op, = f.on_scene_return(70062, 2, 0, [0,0]).rules
        self.assertEqual((op['op'],op['scenes']), ('accept',[0,1,2]))
        self.assertNotIn('cutsceneDone', op)


if __name__ == '__main__':
    unittest.main()
