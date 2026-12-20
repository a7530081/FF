"""Regression tests for the local numeric journal/scene projection, without a host."""
from collections import Counter
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_sites as sites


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
        self.assertEqual(plans, {(0, 0): 1, (0, 1): 2, (0, 2): 698, (0, 3): 23,
                                 (255, 0): 119, (255, 1): 585, (255, 2): 20})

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
        for why, quests in [('split', (65624, 67116, 67195)), ('handover', (65962, 67144)),
                            ('effect', (69946, 69959, 70837)), ('action', (67189,)),
                            ('clip-owner', (68685,)), ('private-transition', (70446,)),
                            ('continuation', (68719,)), ('plan', (67177,))]:
            for q in quests:
                with self.subTest(q=q):
                    self.closed(sites.make_report(context(q)), 'site-report-' + why)
        self.closed(sites.make_report(context(67782)), 'site-ambiguous-receiver')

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


if __name__ == '__main__':
    unittest.main()
