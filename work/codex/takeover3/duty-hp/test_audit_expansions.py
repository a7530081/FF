"""Offline tests for expansion identity and evidence boundaries."""
import unittest
from pathlib import Path
from unittest.mock import patch

import audit_expansions as audit


class ExpansionAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = audit.audit()
        folder = audit.ROOT / 'work/codex/dt-base'
        cls.sample = next(d for _, d in audit.proposals('dt', folder) if d['duty']['cfc'] == 1008)
        cls.ref = audit.read(audit.DATA / 'duties/e27-dt/cfc-1008.json')

    def test_scope(self):
        rows = self.report['rows']
        self.assertEqual([self.report['summary'][t]['duties'] for t in audit.TAGS], [14, 13, 15, 18, 14])
        self.assertEqual(len(rows), 74)
        self.assertEqual(len({r['cfc'] for r in rows}), 74)
        self.assertEqual(self.report['total']['partySizes'], {4: 48, 8: 26})
        self.assertEqual(self.report['total']['types'], {'dungeon': 48, 'trial': 26})

    def test_baseline(self):
        counts = self.report['total']
        self.assertEqual(counts['observedFinalPairs'], 55)
        self.assertEqual(counts['observationRows'], 2095)
        self.assertEqual(counts['missingSpawns'], 74)
        for key in ('layoutHpFiles', 'skillNames', 'nonAutoPairs', 'indexed', 'groups', 'mechanics'):
            self.assertEqual(counts[key], 0, key)

    def test_same_name_wrong_base(self):
        row = next(r for r in self.report['rows'] if r['cfc'] == 1008)
        self.assertEqual(row['territory'], 1242)
        boss = row['finalCandidate']
        self.assertEqual((boss['nameId'], boss['baseId']), (13610, 17996))
        self.assertIn(9020, boss['alternateBases'])
        self.assertTrue(boss['pairObserved'])

    def test_skill_filter(self):
        skills = {'13610': {'actions': [{'isAuto': True}, {'isAuto': False, 'bases': [17996]}]}}
        row = audit.describe(self.sample, None, skills, {1008}, audit.DATA)
        self.assertEqual(row['skillNameIds'], [13610])
        self.assertEqual(row['nonAutoPairs'], [[13610, 17996]])
        self.assertTrue(row['inDefaultIndex'])
        self.assertIsNone(row['finalCandidate'])

    def test_conflicting_zone_or_party(self):
        for override in ({'territoryType': 1}, {'party': {'total': 8}}, {'cfc': 1}):
            with self.assertRaisesRegex(ValueError, 'conflicting'):
                audit.describe(self.sample, {**self.ref, **override}, {}, set(), audit.DATA)

    def test_untrusted_patch(self):
        with patch.object(Path, 'read_text', return_value='[other](../other.patch)'):
            with self.assertRaisesRegex(ValueError, 'outside plan'):
                list(audit.proposals('dt', audit.DATA))


if __name__ == '__main__':
    unittest.main()
