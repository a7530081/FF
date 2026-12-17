from fractions import Fraction
from pathlib import Path
import unittest
from unittest.mock import patch

import expansion_scenarios as model


class ExpansionScenarios(unittest.TestCase):
    def test_pairs(self):
        self.assertEqual([len(set(v)) for v in model.PAIRS.values()], [37, 23, 4, 6])
        self.assertEqual(model.ratio([(2, 1), (4, 3), (2, 1)]), Fraction(5, 8))
        self.assertEqual([x for x, _ in model.PAIRS[70] if model.hp_grid.percent(model.OLD[70], x) is None],
                         [250750])
        with self.assertRaises(ValueError):
            model.transfer(250750, 70, 22392)

    def test_scenarios_and_report(self):
        rows = list(model.scenarios())
        self.assertEqual([r[-1] for r in rows], [287410, 344992, 223280, 213857, 363557, 577414,
                                               527303, 384169, 850941, 1247230, 427134, 1853759])
        report = Path(__file__).with_name('expansion-scenarios.md').read_text(encoding='utf-8')
        for cfc, name, body, hp, a, b, mid in rows:
            self.assertIn(f'|{cfc}|{name}/{body}|{hp:,}|{a:,}|{b:,}|**{mid:,}**|', report)

    def test_titan_control_never_predicts(self):
        self.assertEqual(model.titan_control(), 349333)
        with patch.object(model, 'titan_control', side_effect=AssertionError):
            self.assertEqual(list(model.scenarios())[1], (60, 1801, 247, 386308, 329957, 360026, 344992))

    def test_no_normal_trial_or_alternate_body(self):
        for duty in [(50, 292, 50, 4, 209), (50, 292, 50, 8, 434)]:
            level, zone, sync, count, base = duty
            sample = dict(cfc=59, territoryType=zone, levelRequired=level, levelSync=sync, dutyClass='trial')
            with patch.object(model, 'identities', return_value=(sample, (count, 1), [(1185, base)])):
                with self.assertRaises(ValueError):
                    list(model.scenarios())


if __name__ == '__main__':
    unittest.main()
