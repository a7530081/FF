"""Offline inventory checks, no file writes. Run with python -B."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import catalog


class TestCatalog(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = catalog.catalog()
        cls.arr = {r['cfc']: r for r in cls.data['arr']['rows']}
        cls.proposals = cls.data['proposals']['rows']

    def test_overlap_not_an_extra_duty(self):
        self.assertEqual((len(self.arr), len(self.proposals)), (23, 74))
        self.assertEqual(self.data['sharedCfc'], [59, 60])
        self.assertEqual(self.data['distinctCfc'], 95)
        self.assertEqual({r['cfc'] for r in self.proposals if r['alsoInArr']}, {59, 60})

    def test_no_promoted_observations(self):
        for row in self.proposals:
            self.assertIsNone(row['ambientPoints'])
            self.assertIsNone(row['hpSources'])
            self.assertIsNone(row['configuredIds'])
            self.assertIn('actionCoverage', row['gaps'])
            self.assertEqual(bool(row['finals']), bool(row['finalCandidate']))

    def test_per_point_sources_reconcile(self):
        total = self.data['arr']['hp']
        for kind in catalog.strength.KINDS:
            self.assertEqual(sum((r['hpSources'] or {}).get(kind, 0) for r in self.arr.values()),
                             total['sources'][kind])
        for r in self.arr.values():
            if r['ambientPoints']:
                self.assertEqual(sum(r['hpSources'].values()), r['ambientPoints'])
                self.assertEqual(r['configuredIds'], sorted(set(r['configuredIds'])))
            else:
                self.assertIsNone(r['configuredIds'])

    def test_ambiguous_and_grouped_boss(self):
        self.assertEqual(self.arr[57]['finals'][0]['bases'], [246, 434])
        self.assertIn('uniqueFinalBase', self.arr[57]['gaps'])
        self.assertIn('singleFinalIdentity', self.arr[66]['gaps'])

    def test_reject_mismatched_placement(self):
        with self.assertRaisesRegex(ValueError, 'mismatched ARR inputs'):
            catalog.arr_row(dict(cfc=4, territory=1036, hasPlacement=True), None, set())

    def test_output_formats(self):
        rows = list(catalog.markdown(json.loads(json.dumps(self.data))))
        self.assertEqual(sum(s.startswith(('|arr|', '|hw|', '|sb|', '|shb|', '|ew|', '|dt|'))
                             for s in rows), 97)
        self.assertTrue(any('Shared with ARR [59, 60]' in s for s in rows))


if __name__ == '__main__':
    unittest.main()
