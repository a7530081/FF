"""Run with the project's Python -I -S -B. No server, save or client is started."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = ROOT / 'work/codex/integration'
sys.path[:0] = [str(HERE), str(WORK / 'expansion-quest'), str(ROOT / 'work/original-client-run')]
import scene_audit as audit
import verify_plans
from scene_flow import SceneRun


def route(q):
    return verify_plans.candidate(q, LANES[q])


INDEX = json.loads((WORK / 'expansion-gaps/quests.json').read_text('utf-8-sig'))
LANES = {r['id']: r['lane'] for r in INDEX['rows']}
# Preserve the original 17 + 7 candidate cohort when a zone subsequently opens.
IDS = {67984, 67985, 67988, 67990, 67992, 67998, 68007, 68053, 68054, 68057, 68063, 68067,
       68075, 68077, 68081, 68877, 69158, 69298, 69937, 70287, 70413, 70416, 70446, 70454}
BLOCKED = {67984: [9], 67988: [5], 68054: [8], 69158: [8], 69298: [2],
           70287: [3, 4, 5], 70413: [9], 70446: [2, 4], 70454: [6]}


class Tests(unittest.TestCase):
    def test_final_fade_is_per_interaction_and_follows_the_actual_order(self):
        def scene(n, *methods):
            return dict(scene=n, steps=[dict(method=m, i=i) for i, m in enumerate(methods)])
        route = [dict(seq=0, scenes=[7, 3]), dict(seq=1, scenes=[9]), dict(seq=255, scenes=[4])]
        raw = dict(scenes=[scene(3, 'FadeIn', 'return'), scene(4, 'FadeIn', 'return'),
                           scene(9, 'FadeIn', 'FadeOut', 'WaitForFade', 'Skip', 'return'),
                           scene(7, 'FadeOut', 'return')])
        self.assertEqual(audit.terminal_fade_sites(route, raw), [dict(seq=1, scene=9, i=1)])
        route[0]['scenes'].reverse()
        self.assertEqual(audit.terminal_fade_sites(route, raw)[0], dict(seq=0, scene=7, i=0))
        for change in (dict(condition='branch'), dict(i=True), dict(i=-1)):
            doc = deepcopy(raw)
            doc['scenes'][2]['steps'][1].update(change)
            with self.assertRaisesRegex(ValueError, 'ambiguous-fade'):
                audit.terminal_fade_sites(route, doc)
        raw['scenes'][2] = scene(9, 'FadeOut', 'return', 'FadeIn')
        with self.assertRaisesRegex(ValueError, 'ambiguous-fade'):
            audit.terminal_fade_sites(route, raw)

    def test_terminal_fade_index_matches_independent_sources(self):
        rows = json.loads((ROOT / 'data/original-client/quests/expansion-routes.json').read_bytes())['quests']
        fades = {}
        for row in rows:
            q = row['questId']
            raw = json.loads((ROOT / f'data/story/scenes/{q}.json').read_bytes())
            sites = audit.terminal_fade_sites(row['steps'], raw)
            self.assertEqual(row['terminalFadeSites'], sites)
            if sites:
                fades[q] = sites
        overlays = {row['questId'] for row in rows if row['requiresSceneProof']}
        self.assertEqual((len(rows), len(fades), sum(len(v) for v in fades.values())), (19, 17, 24))
        self.assertEqual(set(fades) & overlays, {67988, 70287})
        self.assertEqual(overlays - fades.keys(), {67984, 69298})
        self.assertEqual(fades[70287], [dict(seq=1, scene=3, i=222)])
        self.assertEqual(fades[68081], [dict(seq=0, scene=1, i=129)])
        self.assertEqual([r['seq'] for r in fades[68053]], [0, 1, 2, 255])

    def test_unassigned_movies_and_missing_narrative(self):
        self.assertEqual(len(IDS), 24)
        for q in sorted(IDS):
            with self.subTest(quest=q):
                r = route(q)
                original = deepcopy(r)
                verdict = audit.audit(r)
                self.assertEqual(verdict['ok'], q not in BLOCKED, verdict)
                self.assertEqual(verdict['unmapped'], BLOCKED.get(q, []))
                self.assertEqual(audit.trial_overlay(r) is not None, q in (67984, 67988))
                self.assertEqual(original, r)
        # 69158 has assigned the three clips to a non-advancing conversation.
        self.assertIn('omitted-clip:10', audit.audit(route(69158))['risks'])
        self.assertIn('conditional-clip:9', audit.audit(route(70413))['risks'])
        # Unused empty handlers are not missing dialogue.
        self.assertEqual(audit.audit(route(68063))['empty'], [21, 22, 33, 34])
        self.assertEqual(audit.audit(route(68081))['empty'], [4, 5, 9, 10])

    def test_previously_missed_sequences(self):
        for q, omitted in [(69546, [4, 8]), (69550, [5]), (70062, [3, 5])]:
            r = route(q)
            self.assertEqual(audit.audit(r)['unmapped'], omitted)
            self.assertFalse(audit.audit(r)['ok'])
            self.assertIsNone(audit.trial_overlay(r))

    def test_original_rewards_with_movie(self):
        for q, n, clip in [(67178, 4, 863), (68877, 11, 2015), (69937, 16, 2648)]:
            result = audit.audit(route(q))
            self.assertTrue(result['ok'])
            movie, = result['clips']
            self.assertEqual((movie['scene'], movie['seq'], movie['clipIds']), (n, 255, [clip]))

    def test_success_cancellation_replay_wrong_order(self):
        for q, first, last, movie in [(67984, 9, 10, 1383), (67988, 5, 6, 1385)]:
            r = route(q)
            step = audit.trial_overlay(r)
            self.assertEqual(step['scenes'], [first, last])
            self.assertEqual(step['cutscenes'], [first])
            self.assertEqual(step['clipIds'], [movie])
            self.assertEqual(step['interaction']['playPlan'], step['playPlan'])
            self.assertFalse(audit.audit(r)['ok'])
            for choice in ([1, 0], [0]):
                run = SceneRun(q, step['interaction'], q, step['instance'], npc=step['npc'])
                self.assertFalse(run.start().rules)
                self.assertEqual(run.cur, first)
                change = run.on_return(first, [])
                self.assertFalse(change.rules or change.travel or change.finished)
                self.assertEqual(run.outcome['cutsceneDone'], [first])
                self.assertEqual(run.cur, last)
                end = run.on_return(last, choice)
                self.assertTrue(run.done)
                self.assertEqual(end.finished, [q])
                self.assertFalse(end.travel)
                self.assertEqual([op['op'] for op in end.rules], ['complete'] if choice[0] else [])
                self.assertFalse(run.on_return(last, [1, 0]).rules)
            early = SceneRun(q, step['interaction'], q, step['instance'], npc=step['npc'])
            early.start()
            self.assertFalse(early.on_return(last, [1, 0]).rules)
            self.assertNotIn('cutsceneDone', early.outcome)

    def test_changed_sources_and_route_do_not_inherit_approval(self):
        r = route(67984)
        for key, value in [('instance', 6708348), ('npc', 1019465), ('seq', 1), ('scenes', [9, 10]),
                           ('position', [1, 2, 3]), ('playPlan', []), ('cutscenes', [10])]:
            bad = deepcopy(r)
            bad['steps'][-1][key] = value
            self.assertIsNone(audit.trial_overlay(bad), key)
        docs, digest = audit._sources(r)
        with patch.object(audit, '_sources', return_value=(docs, '0' * 64)):
            self.assertIsNone(audit.trial_overlay(r))
        for change in ('source', 'returns', 'actor', 'clip', 'region', 'decode'):
            x, mapping, book, raw = deepcopy(docs)
            if change == 'source':
                raw['scenes'].pop(9)
            elif change == 'returns':
                raw['scenes'][9]['steps'][-1]['args'] = [1]
            elif change == 'actor':
                x['steps'][-1]['targetEnpc'][0]['enpcBaseId'] += 1
            elif change == 'clip':
                raw['scenes'][9]['steps'][1]['cutsceneIds'] = [2]
            elif change == 'region':
                x['zone']['popRanges'].append({})
            else:
                raw['decode']['stats']['unknown_ops'] = 1
            with patch.object(audit, '_sources', return_value=((x, mapping, book, raw), digest)):
                self.assertIsNone(audit.trial_overlay(r), change)

    def test_legacy_script_allows_only_a_direct_slot_and_a_proven_completion(self):
        r = route(67178)
        docs, digest = audit._sources(r)
        for case in ('expr', 'completion', 'duplicate'):
            x, mapping, book, raw = deepcopy(docs)
            steps = raw['scenes'][4]['steps']
            if case == 'expr':
                steps[1]['args'] = [dict(expr='p0.NCUT_heavna50110 + 1')]
            elif case == 'completion':
                steps[:] = [s for s in steps if s['method'] != 'QuestCompleted']
            else:
                mapping['interactions'].append(deepcopy(mapping['interactions'][-1]))
            with patch.object(audit, '_sources', return_value=((x, mapping, book, raw), digest)):
                self.assertFalse(audit.audit(r)['ok'])

    def test_reject_unsafe_selector_and_unknown_sources(self):
        for bad in (None, {}, dict(questId=True, lane='e28-xdef-sb-1'),
                    dict(questId=67984, lane='e28-xdef-sb-1/..')):
            with patch.object(audit, '_read', side_effect=AssertionError):
                self.assertFalse(audit.audit(bad)['ok'])
                self.assertIsNone(audit.trial_overlay(bad))
        with patch.object(audit, '_read', side_effect=FileNotFoundError):
            self.assertFalse(audit.audit(route(67984))['ok'])
            self.assertIsNone(audit.trial_overlay(route(67984)))

    def test_review_preserves_input_and_only_changes_approved_steps(self):
        changed = {67984: {255: ([9, 10], [9], [1383])},
                   67988: {255: ([5, 6], [5], [1385])},
                   69298: {255: ([2, 3], [3], [2233])},
                   70287: {1: ([2, 3], [], []), 255: ([4, 5, 6], [5], [3180])}}
        for q in sorted(IDS):
            with self.subTest(q=q):
                r = route(q)
                original = deepcopy(r)
                steps = audit.reviewed_steps(r)
                self.assertEqual(r, original)
                if q not in changed:
                    self.assertIsNone(steps)
                    continue
                self.assertIsNone(audit.reviewed_steps(dict(r, steps=steps)))
                self.assertFalse(audit.audit(r)['ok'])
                self.assertEqual(len(steps), len(r['steps']))
                for old, new in zip(r['steps'], steps):
                    if old['seq'] not in changed[q]:
                        self.assertEqual(new, old)
                        continue
                    self.assertEqual(new['original'], old)
                    for key in ('seq', 'op', 'npc', 'instance', 'position', 'territory'):
                        self.assertEqual(new[key], old[key])
                    ids, movies, clips = changed[q][new['seq']]
                    self.assertEqual((new['scenes'], new['cutscenes'], new['clipIds']), (ids, movies, clips))
                    it = new['interaction']
                    self.assertEqual(it['headScene'], ids[0])
                    self.assertEqual(it['playPlan'], new['playPlan'])
                    self.assertEqual([p['playAfter'] for p in it['playPlan']], [None, *ids[:-1]])
                    self.assertTrue(all(p['when'] is None for p in it['playPlan']))
                    self.assertEqual([s['scene'] for s in it['scenes']], ids)
                    self.assertEqual([s['scene'] for s in it['scenes'] if s['isCutscene']], movies)
                    self.assertEqual([c['id'] for s in it['scenes'] for c in s['cutscenes']], clips)
                    self.assertEqual(it['hasCutscene'], bool(movies))
                    self.assertEqual(it['actor']['id'], new['npc'])
                    self.assertFalse(it['needsFadeOrZoneMove'])
                steps[-1]['original']['position'].clear()
                steps[0]['scenes'].clear()
                self.assertEqual(r, original)

    def test_replay_reviewed_chains_success_cancel_skip_repeat_and_abort(self):
        for q, seq, roles in [(69298, 255, ['talk', 'reward']), (70287, 1, ['talk', 'talk']),
                              (70287, 255, ['talk', 'cutscene', 'reward'])]:
            step, = (s for s in audit.reviewed_steps(route(q)) if s['seq'] == seq)
            it = step['interaction']
            self.assertEqual([s['role'] for s in it['scenes']], roles)
            self.assertEqual([s['scene'] for s in it['scenes'] if s.get('localFade')],
                             [4] if q == 70287 and seq == 255 else [])
            self.assertFalse(any(s['fadeOutWithoutFadeIn'] for s in it['scenes']))

            def start():
                run = SceneRun(q, it, q, step['instance'], npc=step['npc'])
                self.assertFalse(run.start().rules)
                return run

            ids = step['scenes']
            for i in range(len(ids)):
                run = start()
                for n in ids[:i]:
                    self.assertFalse(run.on_return(n, []).rules)
                # Skip a scene or repeat a stale one. This must never award a quest.
                wrong = ids[i+1] if i+1 < len(ids) else ids[i-1]
                self.assertFalse(run.on_return(wrong, [1, 0]).rules)
                self.assertTrue(run.done)
                self.assertFalse(run.on_return(ids[-1], [1, 0]).rules)
                run = start()
                for n in ids[:i]:
                    run.on_return(n, [])
                self.assertFalse(run.abort().rules)
                self.assertFalse(run.on_return(ids[-1], [1, 0]).rules)

            for answer in ([[], [0]] if seq == 1 else [[0], [], [1, 2 if q == 69298 else 0]]):
                run = start()
                for n in ids[:-1]:
                    self.assertEqual(run.cur, n)
                    partial = run.on_return(n, [])
                    self.assertFalse(partial.rules or partial.travel or partial.finished or run.done)
                self.assertEqual(run.cur, ids[-1])
                end = run.on_return(ids[-1], answer)
                self.assertTrue(run.done)
                self.assertFalse(end.travel or run.outcome.get('zoneMoveAfter'))
                expected = ['talk'] if seq == 1 and not answer else ['complete'] if answer[:1] == [1] else []
                self.assertEqual([r['op'] for r in end.rules], expected)
                if expected == ['complete']:
                    self.assertEqual(end.rules[0]['choice'], answer[1])
                self.assertFalse(run.on_return(ids[-1], [1, 0]).rules)

    def test_review_rejects_changed_source_unsafe_transfer_and_preprojected_data(self):
        for q in (69298, 70287):
            r = route(q)
            for key, wrong in [('seq', 2), ('instance', 1), ('territory', 1), ('position', []),
                               ('npc', 1), ('interaction', {}), ('clipIds', []), ('original', {})]:
                changed = deepcopy(r)
                changed['steps'][1][key] = wrong
                self.assertIsNone(audit.reviewed_steps(changed), (q, key))
            docs, pin = audit._sources(r)
            with patch.object(audit, '_sources', return_value=(docs, '0' * 64)):
                self.assertIsNone(audit.reviewed_steps(r))
            for change in ('warp', 'region', 'conditional-return', 'reward', 'speaker', 'move', 'todo'):
                x, dispatch, book, raw = deepcopy(docs)
                first = raw['scenes'][2]['steps']
                if change == 'warp':
                    first.insert(-1, dict(method='ContinueEventBGMUntilWarp', args=[]))
                elif change == 'region':
                    x['zone']['popRanges'].append({})
                elif change == 'conditional-return':
                    first[-1]['condition'] = 'ret#1'
                elif change == 'reward':
                    last = raw['scenes'][3 if q == 69298 else 6]['steps']
                    next(s for s in last if s['method'] == 'QuestCompleted')['condition'] = None
                elif change == 'speaker':
                    next(s for s in first if s['method'] == 'Talk')['speakerKey'] = 'UNKNOWN'
                elif change == 'move':
                    dispatch['interactions'][1]['needsFadeOrZoneMove'] = True
                else:
                    book['objectives']['todos'][0]['levelDetails'][0]['object'] += 1
                with patch.object(audit, '_sources', return_value=((x, dispatch, book, raw), pin)):
                    self.assertIsNone(audit.reviewed_steps(r), (q, change))
        for bad in (None, {}, dict(questId='70287'), dict(questId=69298, lane='other', steps=[])):
            self.assertIsNone(audit.reviewed_steps(bad))


if __name__ == '__main__':
    unittest.main()
