"""Negative tests for tools/e27_open_chocobo/check.py (engineering only). Each case copies tools + data into a temporary tree, mutates one
value and expects check.py to report the named check as FAIL. The byte regeneration step is skipped in the mutated runs (FFXIV_TC_EXD points
to a missing folder); the clean run keeps it when the TC install exists.
Usage (repo root): python -I -B -X utf8 tools/e27_open_chocobo/test_check.py   (env E27_REPO = repo whose shared data is read)
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REPO = Path(os.environ.get('E27_REPO') or ROOT)
DATA = ROOT / 'data' / 'original-client' / 'e27-open-chocobo'


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='e27choco-'))
        shutil.copytree(HERE, self.tmp / 'tools' / 'e27_open_chocobo', ignore=shutil.ignore_patterns('__pycache__'))
        shutil.copytree(DATA, self.tmp / 'data' / 'original-client' / 'e27-open-chocobo')
        self.d = self.tmp / 'data' / 'original-client' / 'e27-open-chocobo'

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_check(self, regen=False):
        env = {**os.environ, 'E27_REPO': str(REPO)}
        if not regen:
            env['E27_TC_EXD'] = env['FFXIV_TC_EXD'] = str(self.tmp / 'no-install')
        r = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(self.tmp / 'tools' / 'e27_open_chocobo' / 'check.py')],
                           env=env, capture_output=True, text=True, encoding='utf-8')
        return r.returncode, r.stdout

    def mutate(self, name, fn):
        p = self.d / name
        with open(p, encoding='utf-8') as f:
            o = json.load(f)
        fn(o)
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(o, f, ensure_ascii=False, indent=1)

    def assertFails(self, check_name):
        code, out = self.run_check()
        self.assertEqual(code, 1, out)
        self.assertIn('FAIL ' + check_name, out)


def quest(o, qid):
    return next(q for q in o['quests'] if q['questId'] == qid)


class Clean(Base):
    def test_all_pass(self):
        code, out = self.run_check(regen=True)
        self.assertEqual(code, 0, out)
        self.assertIn('ALL PASS', out)


class Negative(Base):
    def test_enabled(self):
        self.mutate('porters.json', lambda o: o.__setitem__('enabled', True))
        self.assertFails('all files default-off')

    def test_no_active(self):
        self.mutate('unlock-quests.json', lambda o: quest(o, 66698)['inRepo'].__setitem__('playable.json', True))
        self.assertFails('no unlock quest registered')

    def test_path(self):
        self.mutate('porters.json', lambda o: o['standsWithNpc'][0].__setitem__('source', '../invalid.json'))
        self.assertFails('porter source filename')

    def test_porter_price(self):
        self.mutate('porters.json', lambda o: next(s for s in o['standsWithNpc'] if s['targets'])['targets'][0].update(fare=9999))
        self.assertFails('porter targets match transports')

    def test_quest_name(self):
        self.mutate('unlock-quests.json', lambda o: quest(o, 66236).__setitem__('name', '我的專屬陸行鳥'))
        self.assertFails('66236 name/level/issuer/target')

    def test_reward_item(self):
        self.mutate('unlock-quests.json', lambda o: quest(o, 66237)['rewardItems'][0].__setitem__('name', '陸行鳥哨'))
        self.assertFails('66237 reward items')

    def test_gc_lock(self):
        self.mutate('unlock-quests.json', lambda o: quest(o, 66238).__setitem__('grandCompany', 1))
        self.assertFails('GC ids 2/1/3 and exclusive locks')

    def test_voucher(self):
        self.mutate('unlock-quests.json', lambda o: quest(o, 66236)['handOverItem'].__setitem__('itemId', 6017))
        self.assertFails('hand-over vouchers 6018/6017/6019')

    def test_enemy_binding(self):
        self.mutate('unlock-quests.json', lambda o: quest(o, 66698)['enemy0'].__setitem__('bnpcName', '席茲'))
        self.assertFails('護巢席茲 kill bound to BNpcName 221')

    def test_porter_stand(self):
        self.mutate('porters.json', lambda o: o['standsWithNpc'][0].__setitem__('enpcBase', 1))
        self.assertFails('9 porter stands match transports files')

    def test_placement_audit(self):
        self.mutate('porters.json', lambda o: o['placementAudit'].__setitem__('transportInstances', 9))
        self.assertFails('porter placement audit')

    def test_buddy_rows(self):
        self.mutate('buddy-sheets.json', lambda o: o['sheets']['BuddyRank'].__setitem__('rows', 20))
        self.assertFails('buddy sheet row counts')

    def test_buddy_action_name(self):
        self.mutate('buddy-sheets.json', lambda o: o['sheets']['BuddyAction']['data']['2'].__setitem__('Column0', '解散'))
        self.assertFails('buddy action names verbatim')


if __name__ == '__main__':
    unittest.main()
