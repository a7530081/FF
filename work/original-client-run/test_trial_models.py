"""Isolated trial appearance indices, no live session or I/O outside local data."""
import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from duty_test_kit import bf


class TrialModels(unittest.TestCase):
    def setUp(self):
        self.base = {int(k): v for k, v in bf.load_json('bnpc-models.json')['bases'].items()}
        self.config = {'OF_QUEST_TRIAL': '70057,69421', 'OF_DUTY_THUNDER_TRIAL': '1', 'OF_QB5060': '1'}

    def test_default_does_not_read(self):
        for env in ({}, {'OF_QUEST_TRIAL': '70057,69421'}, dict(self.config, OF_QUEST_TRIAL='170057,694210')):
            self.assertIs(bf.trial_bnpc_models(self.base, env, self.fail), self.base)

    def test_profile_isolation(self):
        for q, expected in [('70057', {1439: 546, 1872: 0}), ('69421', {2987: 345}),
                            ('70057, 69421', {1439: 546, 1872: 0, 2987: 345})]:
            out = bf.trial_bnpc_models(self.base, dict(self.config, OF_QUEST_TRIAL=q), bf.load_json)
            self.assertEqual(set(out) - set(self.base), set(expected))
            self.assertEqual({k: out[k]['modelChara'] for k in expected}, expected)
            if 1872 in out:
                self.assertEqual(len(out[1872]['customize26']), 26)
                self.assertTrue(any(out[1872]['gear']))
            self.assertTrue(all(v is out[k] for k, v in self.base.items()))

    def test_estimated_guardians_are_opt_in(self):
        env = dict(self.config, OF_THUNDER_PHASES='1', OF_QUEST_TRIAL='69421')
        out = bf.trial_bnpc_models(self.base, env, bf.load_json)
        self.assertEqual(set(out) - set(self.base), {2987, 2989})
        self.assertEqual(out[2989], {'modelChara': 418, 'modelType': 3, 'scale': 1.0})
        for field, value in [('scale', True), ('npcEquip', 0), ('modelType', 1), ('modelChara', 345)]:
            invalid = bf.load_json('bnpc-models-trials.json')
            invalid['bases']['2989'][field] = value
            with self.assertRaises(ValueError):
                bf.trial_bnpc_models(self.base, env, lambda _: invalid)
        prior = bf.load_json('bnpc-models-trials.json')
        del prior['bases']['2989']
        with self.assertRaises(ValueError):
            bf.trial_bnpc_models(self.base, env, lambda _: prior)
        control = bf.trial_bnpc_models(self.base, self.config, lambda _: prior)
        self.assertEqual(set(control)-set(self.base), {1439, 1872, 2987})
        env.pop('OF_DUTY_THUNDER_TRIAL')
        self.assertIs(bf.trial_bnpc_models(self.base, env, self.fail), self.base)

    def test_conflict_and_invalid_actor(self):
        with self.assertRaises(ValueError):
            bf.trial_bnpc_models({1439: {}}, self.config, bf.load_json)
        original = bf.load_json('bnpc-models-trials.json')
        for item, value in [('modelChara', False), ('main', -1), ('gear', [0] * 9),
                            ('customize26', [256] * 26), ('npcEquip', 0)]:
            raw = copy.deepcopy(original)
            raw['bases']['1872'][item] = value
            with self.assertRaises(ValueError):
                bf.trial_bnpc_models(self.base, self.config, lambda _: raw)
        self.assertFalse({1439,1872,2987} & set(self.base))


if __name__ == '__main__':
    unittest.main()
