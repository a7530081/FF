from copy import deepcopy
import unittest

from check_estimates import PROFILE, MODEL, analyse, load, read, review


class GuardChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = read(PROFILE)
        cls.report = analyse(*load())

    def test_reviewed(self):
        self.assertEqual(review(self.profile, self.report), {1039: 16339})

    def test_model_and_identity_guards(self):
        for change in ({'territory': 1040}, {'level': 28}, {'name': 422}, {'base': 255},
                       {'instance': 3632938}, {'hp': 16339.0}, {'hp': 16338},
                       {'role': 'trial'}, {'model': 'field'}, {'source': 'dragons'}):
            data = deepcopy(self.profile)
            data['modelRows'][0].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                review(data, self.report)
        data = deepcopy(self.profile)
        data['modelRows'] *= 2
        with self.assertRaises(ValueError):
            review(data, self.report)
        data = deepcopy(self.profile)
        data['models'][MODEL]['trainingDuties'][-1] = 1043
        with self.assertRaises(ValueError):
            review(data, self.report)

    def test_evidence_drift(self):
        for key, value in (('role', 'normal'), ('players', 8), ('parties', 2), ('fit', 'linear')):
            data = deepcopy(self.profile)
            data['models'][MODEL][key] = value
            with self.subTest(field=key), self.assertRaises(ValueError):
                review(data, self.report)
        data = deepcopy(self.profile)
        data['models'][MODEL]['calibration'][1]['hp'] += 5
        with self.assertRaises(ValueError):
            review(data, self.report)
        for key, value in (('cfc', 6), ('sync', 29)):
            data = deepcopy(self.profile)
            data['modelRows'][0][key] = value
            with self.subTest(field=key), self.assertRaises(ValueError):
                review(data, self.report)

    def test_held_and_mutated_source(self):
        data = deepcopy(self.profile)
        data["modelRows"][0]["status"] = "approved"
        with self.assertRaises(ValueError):
            review(data, self.report)
        data = deepcopy(self.profile)
        next(r for r in data['rows'] if r['role']=='final')['hp'] += 1
        with self.assertRaises(ValueError):
            review(data, self.report)
        data = deepcopy(self.profile)
        data['sources']['dragons']['url'] = 'https://example.invalid/test'
        with self.assertRaises(ValueError):
            review(data, self.report)

    def test_bad_fold(self):
        for key, fail in (('macro_mape_pct', 20.01), ('interpolation_mape_pct', 25.01),
                          ('interpolation_duties', 1), ('worst_actor_ape_pct', 30.01)):
            report = deepcopy(self.report)
            report['sensitivity_1042']['final']['source_models']['level2'][key] = fail
            with self.subTest(metric=key), self.assertRaises(ValueError):
                review(self.profile, report)


if __name__ == '__main__':
    unittest.main()
