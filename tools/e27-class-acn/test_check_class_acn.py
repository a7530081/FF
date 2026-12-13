"""Tests for the e27 class-ACN lane. Run: python -I -B -X utf8 test_check_class_acn.py (or -m unittest from tools/e27-class-acn).
Engineering checks of local data only; nothing was run in a client or server."""
import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C
import build_register as B
import check_class_acn as K

ROOT = C.ROOT
REG = Path(__file__).resolve().parents[2] / C.QUESTS / 'e27-class-ACN'


class ClassAcn(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reg = json.loads((REG / 'register.json').read_text(encoding='utf-8'))

    def test_register_clean(self):
        issues, _ = K.check(ROOT, self.reg, True, REG)
        self.assertEqual(issues, [])

    def test_no_new_definition_and_every_quest_accounted(self):
        self.assertEqual(self.reg['quests'], [])
        self.assertEqual([e['questId'] for e in self.reg['alreadyPlayable']], [66639])
        self.assertEqual([e['questId'] for e in self.reg['blocked']], [65991, 65992, 65993, 65994, 65995, 65996, 65997])
        for e in self.reg['blocked']:
            self.assertTrue(e['needs'] and e['blockers'], e['questId'])
        self.assertFalse(self.reg['alreadyPlayable'][0]['reachableFromServedOnly'])

    def test_needs(self):
        needs = {e['questId']: e['needs'] for e in self.reg['blocked']}
        self.assertEqual(needs[65992], ['quest-battle'])
        self.assertEqual(needs[65997], ['quest-battle'])
        self.assertIn('emote', needs[65996])
        self.assertIn('event-enemies', needs[65994])

    def test_served_lists_agree(self):
        front, rules = C.served_capabilities(ROOT)
        self.assertEqual(front, rules)
        self.assertEqual(sorted(front), self.reg['servedCapabilities'])

    def test_kill_names_and_spawns(self):
        kills = [k for e in self.reg['blocked'] for k in e['kills']]
        self.assertEqual({k['name'] for k in kills}, {'渡渡鳥', '小曼德拉草', '妖紅花', '狂野黑豺'})
        for k in kills:
            self.assertTrue(any(s['territory'] in k['areaTerritories'] and s['groups'] for s in k['spawn']), k)

    def test_event_enemies(self):
        ev = {(e['questId'], b['seq']): b for e in self.reg['blocked'] for b in e['blockers'] if 'eventEnemies' in b}
        self.assertEqual(sorted(ev), [(65991, 3), (65994, 2), (65996, 6)])
        self.assertEqual(ev[(65991, 3)]['listenerRowsMissingFromDefinitions'], [4260927])
        self.assertEqual(ev[(65996, 6)]['listenerRowsMissingFromDefinitions'], [4264456, 4264457])
        self.assertEqual([x['bnpcNameId'] for x in ev[(65994, 2)]['eventEnemies']], [None, None])   # BNpcBase 317/318: no BNpcName, stays OPEN

    def test_emote_blockers(self):
        em = [b for e in self.reg['blocked'] for b in e['blockers'] if b['blocker'] == 'emote']
        self.assertEqual([(b['seq'], b['emoteName'], b['emoteIds']) for b in em], [(5, '跳舞', [11]), (8, '跳舞', [11]), (9, '跳舞', [11])])

    def test_registering_a_blocked_quest_fails(self):
        r = copy.deepcopy(self.reg)
        e = r['blocked'].pop(0)
        r['quests'].append(dict(questId=e['questId'], file='%d.json' % e['questId']))
        issues, _ = K.check(ROOT, r, True, REG)
        self.assertTrue(any('registered but needs' in i for i in issues))
        self.assertTrue(any('definition file' in i for i in issues))

    def test_registering_a_playable_quest_fails(self):
        r = copy.deepcopy(self.reg)
        e = r['alreadyPlayable'].pop()
        r['quests'].append(dict(questId=e['questId'], file='%d.json' % e['questId']))
        self.assertTrue(any('duplicate definition' in i for i in K.check(ROOT, r, True, REG)[0]))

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

    def test_codex_rows_vs_local_data(self):
        diffs = K.codex_diffs(ROOT)
        if diffs is None:
            self.skipTest('work/codex jobs verified.json not present')
        # the one correction found: 65991 seq 3 has two event-enemy listener Level rows, Codex has one
        self.assertEqual(diffs, [(65991, 'event-death seq 3', ([4260926], 1), ([4260926, 4260927], 2))])

    def test_rebuild_is_deterministic(self):
        self.assertEqual(B.build(ROOT, True)['blocked'], self.reg['blocked'])


if __name__ == '__main__':
    unittest.main()
