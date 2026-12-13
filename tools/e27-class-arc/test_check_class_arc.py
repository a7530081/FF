"""Tests for the e27 class-ARC lane. Run: python -I -B -X utf8 -m unittest (from tools/e27-class-arc) or this file directly.
Engineering checks of local data only; nothing was run in a client."""
import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C
import build_register as B
import check_class_arc as K

ROOT = C.ROOT
REG = Path(__file__).resolve().parents[2] / C.QUESTS / 'e27-class-ARC'


class ClassArc(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reg = json.loads((REG / 'register.json').read_text(encoding='utf-8'))

    def test_register_clean(self):
        issues, _ = K.check(ROOT, self.reg, True, REG)
        self.assertEqual(issues, [])

    def test_every_chain_quest_blocked_with_a_reason(self):
        self.assertEqual(self.reg['quests'], [])
        self.assertEqual([e['questId'] for e in self.reg['blocked']], list(C.CHAIN))
        for e in self.reg['blocked']:
            self.assertTrue(e['needs'] and e['blockers'], e['questId'])

    def test_served_lists_agree(self):
        front, rules = C.served_capabilities(ROOT)
        self.assertEqual(front, rules)
        self.assertEqual(sorted(front), self.reg['servedCapabilities'])

    def test_kill_names_and_spawns(self):
        kills = [k for e in self.reg['blocked'] for k in e['kills']]
        self.assertEqual({k['name'] for k in kills}, {'奧猴', '小食腐獸', '樹生蛞蝓', '兀鷲'})
        for k in kills:
            self.assertTrue(any(s['territory'] in k['areaTerritories'] and s['groups'] for s in k['spawn']), k)

    def test_registering_a_blocked_quest_fails(self):
        r = copy.deepcopy(self.reg)
        e = r['blocked'].pop(0)
        r['quests'].append(dict(questId=e['questId'], file='%d.json' % e['questId']))
        issues, _ = K.check(ROOT, r, True, REG)
        self.assertTrue(any('registered but needs' in i for i in issues))
        self.assertTrue(any('definition file' in i for i in issues))

    def test_dropped_or_stale_entry_fails(self):
        r = copy.deepcopy(self.reg)
        r['blocked'].pop()
        self.assertTrue(K.check(ROOT, r, True, REG)[0])
        r = copy.deepcopy(self.reg)
        r['blocked'][0]['needs'] = []
        self.assertTrue(any('stale' in i or 'needs' in i for i in K.check(ROOT, r, True, REG)[0]))

    def test_wrong_served_list_fails(self):
        r = copy.deepcopy(self.reg)
        r['servedCapabilities'] = r['servedCapabilities'] + ['eobj-interact']
        self.assertTrue(any('servedCapabilities' in i for i in K.check(ROOT, r, True, REG)[0]))

    def test_codex_rows_match_local_data(self):
        diffs = K.codex_diffs(ROOT)
        if diffs is None:
            self.skipTest('work/codex advance/verified.json not present')
        self.assertEqual(diffs, [])

    def test_rebuild_is_deterministic(self):
        self.assertEqual(B.build(ROOT, True)['blocked'], self.reg['blocked'])


if __name__ == '__main__':
    unittest.main()
