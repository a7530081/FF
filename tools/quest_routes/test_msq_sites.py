"""Regression tests for the local numeric journal/scene projection, without a host."""
from collections import Counter
from pathlib import Path
import re
import sys
import unittest

HERE = Path(__file__).resolve().parent
if not (HERE / 'msq_batch.py').is_file():
    # Isolated review copy: resolve compiler imports from this project only.
    sys.path.insert(0, str(HERE.parents[3] / 'tools/quest_routes'))
    for folder in ('msq27-steps', 'msq27-rewards'):
        sys.path.insert(0, str(HERE.parent / folder))
sys.path.insert(0, str(HERE))
import msq_batch as batch
import msq_sites as sites
import msq_steps
import msq_rewards


def context(q=67120):
    return batch.context(batch.ROOT, q)


def instruction(ctx, scene, method):
    return next(v for row in ctx['raw']['scenes'] if row['scene'] == scene
                for v in row['steps'] if v['method'] == method)


def binding(site):
    return [site[key] for key in ('kind', 'actor', 'instance', 'territory', 'position', 'scenes')]


class SiteTests(unittest.TestCase):
    def checked(self, stage):
        self.assertEqual(stage['block'], '')
        self.assertEqual(stage['op'], {0: 'accept', 255: 'complete'}[stage['seq']])
        self.assertEqual(len(stage['sites']), 1)
        return stage['sites'][0]

    def closed(self, stage, why):
        self.assertEqual(stage, dict(seq=stage['seq'], op='blocked', sites=[], block=why))

    def test_all_entries_are_explicit_and_numeric(self):
        # These counts cover only the local site checks. Eligibility, rewards
        # and middle objectives still have independent checks in the compiler.
        plans = Counter()
        for q in batch.inventory(batch.ROOT):
            ctx = context(q)
            for seq, make in ((0, sites.make_offer), (255, sites.make_report)):
                with self.subTest(q=q, seq=seq):
                    stage = make(ctx)
                    self.assertEqual(stage['seq'], seq)
                    if stage['block']:
                        self.assertRegex(stage['block'], r'^[a-z0-9-]+$')
                        self.closed(stage, stage['block'])
                        plans[seq, 0] += 1
                        continue
                    site = self.checked(stage)
                    self.assertEqual(set(site), set('kind actor instance territory position scenes clips fade'.split()))
                    self.assertIs(type(site['fade']), bool)
                    scenes = site['scenes']
                    self.assertEqual(len(scenes), len(set(scenes)))
                    self.assertEqual(site['clips'], [n for n in scenes if n in site['clips']])
                    if seq == 0:
                        self.assertEqual(scenes, list(range(len(scenes))))
                    if seq == 255 and len(scenes) == 2:
                        self.assertEqual(site['clips'], [scenes[0] + 1])
                    plans[seq, len(scenes)] += 1
        self.assertEqual(plans, {(0, 0): 1, (0, 1): 2, (0, 2): 687, (0, 3): 34,
                                 (255, 0): 103, (255, 1): 594, (255, 2): 27})

    def test_reserved_escort_never_shadows_dedicated_path(self):
        for make in (sites.make_offer, sites.make_report):
            self.closed(make(context(66726)), 'dedicated-escort')

    def test_ordinary_distinct_issuer_and_receiver(self):
        ctx = context()
        offer = self.checked(sites.make_offer(ctx))
        report = self.checked(sites.make_report(ctx))
        self.assertEqual(binding(offer)[:4], ['npc', 1011231, 5787359, 397])
        self.assertEqual(binding(report)[:4], ['npc', 1011236, 5787491, 397])
        self.assertEqual(offer['scenes'], [0, 1])
        self.assertEqual(report['scenes'], [25])

    def test_object_issuer_and_receivers_keep_layout_ids(self):
        offer = self.checked(sites.make_offer(context(69312)))
        self.assertEqual(binding(offer)[:4], ['eobj', 2011087, 8371033, 818])
        for q, instance in [(68498, 7074867), (68607, 7350631), (69991, 8961513), (70070, 9162891)]:
            result = self.checked(sites.make_report(context(q)))
            self.assertEqual((result['kind'], result['instance']), ('eobj', instance))

    def test_source_identity_unknown_operations_and_duplicate_scene(self):
        ctx = context()
        ctx['raw']['nativeId'] = 'different'
        self.closed(sites.make_offer(ctx), 'site-source-id')
        ctx = context()
        ctx['raw']['decode']['stats']['unknown_ops'] = 1
        for make in (sites.make_offer, sites.make_report):
            self.closed(make(ctx), 'site-unknown-ops')
        ctx = context()
        ctx['raw']['scenes'].append(ctx['raw']['scenes'][0])
        self.closed(sites.make_offer(ctx), 'site-script-scene')

    def test_instance_actor_and_coordinates_cannot_be_substituted(self):
        ctx = context()
        args = binding(self.checked(sites.make_offer(ctx)))
        for index, value, reason in [(0, 'eobj', 'site-instance'), (1, 1011236, 'site-instance'),
                                     (2, 5787491, 'site-instance'), (3, True, 'site-invalid'),
                                     (4, [0, 0, 0], 'site-position'), (4, [0, 0, float('nan')], 'site-position'),
                                     (5, [0, 0], 'site-scene-order'), (5, [True], 'site-scene-order')]:
            with self.subTest(index=index, value=value), self.assertRaisesRegex(ValueError, reason):
                modified = list(args)
                modified[index] = value
                sites.validate_site(ctx, *modified)

    def test_confirm_cancel_empty_return_are_not_interchangeable(self):
        ctx = context()
        instruction(ctx, 0, 'return')['args'] = [0]
        self.closed(sites.make_offer(ctx), 'site-offer-return')
        ctx = context()
        instruction(ctx, 1, 'return')['args'] = [1]
        self.closed(sites.make_offer(ctx), 'site-accept-return')

    def test_single_scene_requires_affirmative_branch(self):
        for q, fade in ((68064, False), (70905, True)):
            ctx = context(q)
            site = self.checked(sites.make_offer(ctx))
            self.assertEqual((site['scenes'], site['fade']), ([0], fade))
            instruction(ctx, 0, 'QuestAccepted')['condition'] = None
            self.closed(sites.make_offer(ctx), 'site-accept-condition')

    def test_trial_and_hw_clips_differ_despite_same_scene_numbers(self):
        for q, clip, instance in ((65963, 2, 3146810), (67117, 1, 5852953), (67197, 1, 5851082)):
            ctx = context(q)
            site = self.checked(sites.make_offer(ctx))
            self.assertEqual((site['scenes'], site['clips'], site['instance']), ([0, 1, 2], [clip], instance))
            instruction(ctx, clip, 'PlayCutScene')['cutsceneIds'] = [0]
            self.closed(sites.make_offer(ctx), 'site-clip-unbound')

    def test_wrong_dispatch_and_missing_nonlegacy_index(self):
        ctx = context()
        it = next(i for i in ctx['dispatch']['interactions'] if i['sequence'] == 0 and i['completesStep'])
        it['playPlan'].reverse()
        self.closed(sites.make_offer(ctx), 'site-offer-plan')
        ctx['dispatch'] = {}
        self.closed(sites.make_offer(ctx), 'site-offer-index')
        self.closed(sites.make_report(ctx), 'site-report-index')

    def test_layout_clip_requires_named_dispatch_evidence(self):
        ctx = context(68719)
        self.assertEqual(self.checked(sites.make_offer(ctx))['clips'], [1])
        for it in ctx['dispatch']['interactions']:
            for scene in it['scenes']:
                if scene['scene'] == 1:
                    scene['cutscenes'] = []
        self.closed(sites.make_offer(ctx), 'site-clip-unbound')

    def test_two_reviewed_post_accept_clips_are_required(self):
        for q in (67997, 70446):
            ctx = context(q)
            offer = self.checked(sites.make_offer(ctx))
            self.assertEqual((offer['scenes'], offer['clips']), ([0, 1, 2], [2]))
            instruction(ctx, 2, 'PlayCutScene')['cutsceneIds'] = [1]
            self.closed(sites.make_offer(ctx), 'site-accept-followup')

    def test_unknown_clip_options_raise_a_stable_error(self):
        ctx = context(69954)
        args = binding(self.checked(sites.make_offer(ctx)))
        args[-1] = [31]
        with self.assertRaisesRegex(ValueError, 'site-clip-options'):
            sites.validate_site(ctx, *args)

    def test_distinct_completion_trade_effect_and_unowned_clips_stay_closed(self):
        for why, quests in [('handover', (65962, 67144)),
                            ('effect', (69946, 69959, 70837)), ('action', (67189,)),
                            ('private-transition', (70446,)),
                            ('continuation', (68721,)), ('plan', (67177,))]:
            for q in quests:
                with self.subTest(q=q):
                    self.closed(sites.make_report(context(q)), 'site-report-' + why)
        self.closed(sites.make_report(context(67146)), 'site-ambiguous-receiver')

    def test_repeated_ambient_dialogue_proves_only_the_reviewed_report_tails(self):
        for q, actor, n in ((67886, 1017776, 16), (68685, 1025549, 19)):
            with self.subTest(q=q):
                ctx = context(q)
                report = self.checked(sites.make_report(ctx))
                self.assertEqual((report['actor'], report['scenes'], report['clips']),
                                 (actor, [n, n + 1], [n + 1]))
                instruction(ctx, n - 1, 'Talk')['textKey'] += '_OTHER'
                self.closed(sites.make_report(ctx), 'site-report-clip-owner')
                ctx = context(q)
                ctx['definition']['steps'][3]['interactions'][-1]['pinned'] = True
                self.closed(sites.make_report(ctx), 'site-report-clip-owner')
                ctx = context(q)
                ctx['dispatch']['interactions'][0]['playPlan'].append(dict(scene=n + 1))
                self.closed(sites.make_report(ctx), 'site-report-clip-owner')
                ctx = context(q)
                instruction(ctx, n + 1, 'PlayCutScene')['cutsceneIds'][0] += 1
                self.closed(sites.make_report(ctx), 'site-report-clip-owner')
                ctx = context(q)
                key = instruction(ctx, n + 1, 'PlayCutScene')['args'][0]['define']
                next(v for v in ctx['story']['questParams'] if v['instruction'] == key)['value'] += 1
                self.closed(sites.make_report(ctx), 'site-clip-unbound')
                ctx = context(q)
                instruction(ctx, n + 1, 'return')['args'] = [1, 0]
                self.closed(sites.make_report(ctx), 'site-report-continuation')

    def test_displaced_offer_and_unassigned_movie_need_separate_evidence(self):
        ctx = context(68685)
        offer = self.checked(sites.make_offer(ctx))
        self.assertEqual((offer['scenes'], offer['clips']), ([0, 1, 2], [2]))
        instruction(ctx, 3, 'Talk')['speaker'] = 'other'
        self.closed(sites.make_offer(ctx), 'site-accept-followup')
        ctx = context(68685)
        instruction(ctx, 2, 'Skip')['method'] = 'LoadMovePosition'
        self.closed(sites.make_offer(ctx), 'site-accept-followup')
        ctx = context(68685)
        instruction(ctx, 12, 'TurnTo')['actor'] = 'player'
        self.assertEqual(msq_steps.make_steps(ctx)[1]['op'], 'blocked')
        ctx = context(68685)
        instruction(ctx, 20, 'TurnTo')['actor'] = 'player'
        self.closed(sites.make_report(ctx), 'site-report-continuation')
        ctx = context(67886)
        ctx['definition']['steps'][3]['interactions'][-1]['alternativeHeadScene']['headScene'] = 14
        self.closed(sites.make_report(ctx), 'site-report-clip-owner')

    def test_reward_must_return_own_selection_and_complete_on_success(self):
        for method, key, value in [('QuestCompleted', 'condition', None), ('return', 'args', [1, 0])]:
            ctx = context()
            instruction(ctx, 25, method)[key] = value
            self.closed(sites.make_report(ctx), 'site-reward-return')

    def test_continuation_must_echo_original_selection_without_movement(self):
        ctx = context(67139)
        report = self.checked(sites.make_report(ctx))
        self.assertEqual((report['scenes'], report['clips']), ([12, 13], [13]))
        instruction(ctx, 13, 'return')['args'] = [1, 0]
        self.closed(sites.make_report(ctx), 'site-report-continuation')
        ctx = context(67139)
        instruction(ctx, 12, 'Wait')['method'] = 'LoadMovePosition'
        self.closed(sites.make_report(ctx), 'site-report-continuation')

    def test_split_report_after_positive_selection_and_all_cinematics(self):
        for q, receiver, n in ((65624, 1010063, 11), (67116, 1012313, 15), (67195, 1012423, 15)):
            ctx = context(q)
            report = self.checked(sites.make_report(ctx))
            self.assertEqual((report['actor'], report['scenes'], report['clips']),
                             (receiver, [n, n + 1], [n + 1]))
            instruction(ctx, n + 1, 'return')['args'] = []
            self.closed(sites.make_report(ctx), 'site-report-continuation')
            ctx = context(q)
            instruction(ctx, n + 1, 'QuestCompleted')['condition'] = 'ret#0'
            self.closed(sites.make_report(ctx), 'site-report-split')

    def test_split_requires_matching_dispatch_and_every_clip(self):
        ctx = context(65624)
        it = next(v for v in ctx['dispatch']['interactions'] if v['headScene'] == 11)
        it['playPlan'][1]['when']['value'] = 0
        self.closed(sites.make_report(ctx), 'site-report-split')
        ctx = context(67116)
        it = next(v for v in ctx['dispatch']['interactions'] if v['headScene'] == 15)
        it['scenes'][1]['handsOverItems'] = True
        self.closed(sites.make_report(ctx), 'site-report-split')
        ctx = context(67195)
        scene = next(s for s in ctx['raw']['scenes'] if s['scene'] == 16)
        scene['steps'].remove(instruction(ctx, 16, 'PlayCutScene'))
        self.closed(sites.make_report(ctx), 'site-report-split')

    def test_search_area_resolves_only_the_actual_quest_actor(self):
        ctx = context(67782)
        report = self.checked(sites.make_report(ctx))
        self.assertEqual(binding(report)[:4], ['npc', 1012380, 5853388, 418])
        self.assertEqual(report['scenes'], [6])
        self.assertNotEqual(report['position'], ctx['story']['target']['finalTodoLevels'][0]['position'])
        ctx['story']['target']['placementCandidates'] *= 2
        self.closed(sites.make_report(ctx), 'site-report-area')
        ctx = context(67782)
        todo = ctx['story']['objectives']['todos'][-1]
        todo['targets'][0]['id'] += 1
        self.closed(sites.make_report(ctx), 'site-report-area')
        ctx = context(67782)
        ctx['story']['target']['finalTodoLevels'][0]['radius'] = 1.0
        ctx['story']['objectives']['todos'][-1]['levelDetails'][0]['radius'] = 1.0
        self.closed(sites.make_report(ctx), 'site-report-area')

    def test_missing_finish_gate_cannot_be_replaced_by_a_reward_flag(self):
        for q in (65624, 67116, 67195, 67782, 68014, 69143, 69151, 69156, 69916, 69958, 69978, 70208):
            ctx = context(q)
            self.checked(sites.make_report(ctx))
            hook = ctx['raw']['hooks']['IsAcceptEvent']
            hook['steps'] = [s for s in hook['steps'] if 'SEQ_FINISH' not in s.get('condition', '')]
            self.closed(sites.make_report(ctx), 'site-report-condition')

    def test_reviewed_audio_camera_tails_cannot_move_the_player_or_force_a_choice(self):
        for q, first, second, method in ((65965, 13, 14, 'PlayCamera'), (68719, 12, 13, 'FootStep')):
            ctx = context(q)
            report = self.checked(sites.make_report(ctx))
            self.assertEqual((report['scenes'], report['clips'], report['fade']), ([first, second], [second], True))
            for bad in ('LoadMovePosition', 'Menu', 'NpcTrade'):
                instruction(ctx, second, method)['method'] = bad
                self.closed(sites.make_report(ctx), 'site-report-continuation')
                ctx = context(q)
        ctx = context(68719)
        param = next(t for t in ctx['story']['questParams'] if t['instruction'] == 'LOC_NCUT_03')
        param['value'] += 1
        self.closed(sites.make_report(ctx), 'site-clip-unbound')

    def test_trade_inventory_count_is_not_the_number_of_slots(self):
        # Check only decoded records. Never evaluate a game expression or
        # treat the final journal click as satisfying the exchange.
        expected = {
            65962: (19, 20, [(2001545, 1)]), 67130: (28, 29, [(2001574, 1)]),
            67141: (15, 16, [(2001578, 3)]), 67144: (7, 9, [(2001584, 2)]),
            67148: (6, 7, [(2001580, 3)]), 67156: (9, 10, [(2001581, 3)]),
            67158: (17, 18, [(2001583, 1)]), 67529: (6, 7, [(2001591, 1)]),
            67189: (11, 12, [(2001798, 1), (2001799, 1)]), 67196: (25, 26, [(2001575, 1)]),
        }
        for q, (trade, reward, required) in expected.items():
            ctx = context(q)
            self.assertEqual(sites.make_report(ctx)['op'], 'blocked')
            self.assertEqual(instruction(ctx, trade, 'NpcTrade')['args'][-1], len(required))
            self.assertEqual(instruction(ctx, reward, 'QuestReward')['actor'], 'quest')
            raw = ctx['raw']
            rows = raw['hooks']['getNpcTradeItemInfo']['steps']
            row, = [s for s in rows if 'SEQ_FINISH' in s.get('condition', '') and s['args']]
            receiver = row['condition'].split('p3 == ')[-1]
            self.assertEqual(raw['defines'][receiver]['value'], ctx['story']['target']['id'])
            pairs = re.findall(r'1=(ITEM\d+), 2=(\d+),', row['args'][0]['expr'])
            self.assertEqual([(raw['defines'][key]['value'], int(n)) for key, n in pairs], required)

    def test_unresolved_targets_choices_and_competing_scene_owners_stay_closed(self):
        for q in (67146, 67151, 67177, 67202, 67204, 67695, 68721, 68848, 69213, 69932, 69996):
            with self.subTest(q=q):
                self.assertEqual(sites.make_report(context(q))['op'], 'blocked')

    def test_reviewed_tails_require_every_local_clip_in_original_order(self):
        expected = {67155: [822], 67184: [871], 67185: [872, 873], 67772: [1145, 1146, 1147],
                    67776: [1152], 67779: [1173], 67879: [1257], 67881: [1258], 67883: [1261],
                    67886: [1268], 67892: [1305], 68505: [1626], 69601: [2489], 70441: [3316],
                    68044: [1440, 1441], 68679: [1807], 68685: [1820], 68715: [1879], 69912: [2614, 2615],
                    70424: [3297, 3298], 70431: [3305], 70471: [3358], 70480: [3374], 70483: [3381]}
        self.assertEqual(set(expected), set(sites._REVIEWED_TAILS))
        for q, clips in expected.items():
            with self.subTest(q=q):
                ctx = context(q)
                seq, actor, instance, territory, n, _ = sites._REVIEWED_TAILS[q]
                stage = sites.make_offer(ctx) if not seq else msq_steps.make_steps(ctx)[seq - 1]
                self.assertFalse(stage['block'])
                site, = stage['sites']
                self.assertEqual(binding(site)[:4], ['npc', actor, instance, territory])
                self.assertEqual(site['scenes'], [n - 1, n] if seq else [0, 1, 2])
                self.assertEqual(site['clips'], [n])
                self.assertEqual(sites.validate_site(ctx, *binding(site)), site)
                calls = sites._script(ctx)[n]
                self.assertEqual([v['cutsceneIds'][0] for v in calls if v['method'] == 'PlayCutScene'], clips)
                calls.remove(next(v for v in calls if v['method'] == 'PlayCutScene'))
                with self.assertRaisesRegex(ValueError, 'site-tail-clip'):
                    sites.validate_site(ctx, *binding(site))

    def test_issuer_and_shared_receiver_are_distinct_contacts(self):
        ctx = context(68044)
        ctx['story']['issuer']['placement']['levelId'] += 1
        self.closed(sites.make_offer(ctx), 'site-different-location')
        ctx = context(70480)
        ctx['raw']['hooks']['IsAcceptEvent']['steps'].append(
            dict(condition='p1:GetQuestSequence(p0:GetQuestId()) == SEQ_0', method='return', args=[False]))
        self.closed(sites.make_offer(ctx), 'site-tail-guard')
        ctx = context(70424)
        instruction(ctx, 2, 'PlayBGMWithVolume')['args'][0]['define'] = 'OTHER'
        self.closed(sites.make_offer(ctx), 'site-tail-script')
        for q in (68715, 70431):
            ctx = context(q)
            ctx['definition']['receiver']['levelRow'] += 1
            self.assertEqual(msq_steps.make_steps(ctx)[0]['op'], 'blocked')

    def test_unassigned_tail_never_consumes_an_alternative_hook_or_teleport(self):
        ctx = context(67184)
        ctx['definition']['sceneDispatch']['warpScenes'].append(2)
        self.closed(sites.make_offer(ctx), 'site-tail-owner')
        ctx = context(67185)
        ctx['story']['questParams'] = [v for v in ctx['story']['questParams'] if v['value'] != 873]
        self.closed(sites.make_offer(ctx), 'site-clip-unbound')
        ctx = context(67779)
        it = next(v for v in ctx['dispatch']['interactions'] if v['sequence'] == 255)
        it['scenes'].append(dict(scene=2))
        self.closed(sites.make_offer(ctx), 'site-tail-owner')
        ctx = context(67772)
        hook = ctx['raw']['hooks']['IsAcceptEvent']['steps']
        matched = next(v for v in hook if 'SEQ_0 and p3 == ACTOR0' in v.get('condition', '') and v['args'] == [True])
        matched['condition'] = 'other and ' + matched['condition']
        self.closed(sites.make_offer(ctx), 'site-tail-guard')

    def test_tail_must_return_empty_and_cannot_move_or_choose(self):
        for method in ('Menu', 'LoadMovePosition', 'QuestReward', 'NpcTrade', 'ContinueEventBGMUntilWarp'):
            ctx = context(67184)
            instruction(ctx, 2, 'PlayBGM')['method'] = method
            self.closed(sites.make_offer(ctx), 'site-tail-script')
        ctx = context(69601)
        instruction(ctx, 16, 'return')['args'] = [1]
        self.assertEqual(msq_steps.make_steps(ctx)[3]['op'], 'blocked')
        ctx = context(70441)
        instruction(ctx, 12, 'PlayCutScene')['condition'] = 'other'
        self.assertEqual(msq_steps.make_steps(ctx)[2]['op'], 'blocked')

    def test_same_actor_story_and_reward_are_distinct_interactions(self):
        ctx = context(68505)
        talk = msq_steps.make_steps(ctx)[2]
        report = sites.make_report(ctx)
        self.assertEqual((talk['op'], talk['seq'], talk['sites'][0]['scenes']), ('talk', 3, [5, 6]))
        self.assertEqual((report['op'], report['seq'], report['sites'][0]['scenes']), ('complete', 255, [7]))
        self.assertEqual(binding(talk['sites'][0])[:4], binding(report['sites'][0])[:4])
        ctx['definition']['receiver']['levelRow'] += 1
        self.assertEqual(msq_steps.make_steps(ctx)[2]['op'], 'blocked')

    def test_full_candidate_coverage_still_requires_closed_gaps(self):
        for q in (67184, 67185, 67779, 67886, 68505, 68685, 69601, 70441):
            with self.subTest(q=q):
                ctx = context(q)
                row = batch.compile_row(ctx, (sites, msq_steps, msq_rewards))
                self.assertFalse(any(stage['block'] for stage in row['steps']))
                self.assertEqual({n for st in row['steps'] for a in st['sites'] for n in a['clips']},
                                 batch.movie_scenes(ctx))
        for q, unresolved in ((67171, 3), (67172, 2), (67776, 26), (68501, 4), (68608, 9)):
            with self.subTest(q=q):
                ctx = context(q)
                row = batch.compile_row(ctx, (sites, msq_steps, msq_rewards))
                self.assertTrue(row['steps'][-1]['block'])
                self.assertIn(unresolved, batch.movie_scenes(ctx))
                self.assertNotIn(unresolved, {n for st in row['steps'] for a in st['sites'] for n in a['clips']})


if __name__ == '__main__':
    unittest.main()
