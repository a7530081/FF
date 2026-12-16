"""E27 msq-b tests (engineering checks only; nothing here is client behaviour).

Run: python -I -B -X utf8 tools/quest_e27b/test_e27b.py
Env (optional): E27B_REPO_ROOT (default: two levels above this file), E27B_DEFS (default: <repo>/data/original-client/quests/e27-b),
E27B_MERGED=1 after the merge into playable.json (checks the registered row and shared scenes instead).
Reads the TC sheets read-only through tools/story/_msq_schema.py; writes only to a temporary directory.
"""
import copy
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get('E27B_REPO_ROOT') or HERE.parents[1])
DEFS = Path(os.environ.get('E27B_DEFS') or REPO / 'data' / 'original-client' / 'quests' / 'e27-b')
MERGED = os.environ.get('E27B_MERGED') == '1'   # set after the integrator merged e27-b into playable.json
sys.path.insert(0, str(HERE))
import check_e27b as C   # noqa: E402
import build_e27b as B   # noqa: E402

QID = 66284
# Original order-dp input from 35ea0b67^, blob 3e082b1a. The live table now contains the output.
SOURCE_SCENE = HERE / 'fixtures/66284-before.json' if MERGED else REPO / 'data/original-client/quests/scenes/66284.json'
LANE = re.compile(r'(?<![\w.-])e27-b(?![\w.-])', re.I)
SHEETS = C.Sheets(REPO)


def jload(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def jsave(p, o):
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
        f.write('\n')


class Tmp(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='e27b-'))
        self.defs = self.tmp / 'e27-b'
        shutil.copytree(DEFS, self.defs)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def errors(self):
        return C.check(self.defs, REPO, SHEETS, merged=MERGED)[0]


class CheckerTests(Tmp):
    def test_delivered_definitions_pass(self):
        errors, notes = C.check(DEFS, REPO, SHEETS, merged=MERGED)
        self.assertEqual(errors, [])
        self.assertEqual(len(notes), 1)

    @unittest.skipUnless(MERGED, 'checks the integrated catalogue')
    def test_merged_checker_detects_missing_duplicate_and_stale_outputs(self):
        base = REPO / 'data/original-client/quests'
        catalog = base / 'playable.json'
        shared = base / 'scenes/66284.json'
        index = base / 'scenes/index.json'
        blocked = base / 'playable-blocked-e25d.json'
        original = C.jload

        def check_override(path, change, expected):
            doc = original(path)
            change(doc)
            with patch.object(C, 'jload', side_effect=lambda p: doc if Path(p) == path else original(p)):
                errors = self.errors()
            self.assertTrue(any(expected in e for e in errors), (expected, errors))

        def row(doc):
            return next(q for q in doc['quests'] if q['questId'] == QID)

        check_override(catalog, lambda d: d['quests'].remove(row(d)), 'registered 0 times')
        check_override(catalog, lambda d: d['quests'].append(row(d)), 'registered 2 times')
        check_override(catalog, lambda d: row(d).update(capabilities=[]), 'merged definition')
        check_override(shared, lambda d: d.update(interactions=[]), 'shared scene')
        check_override(index, lambda d: row(d).update(weakSteps=[]), 'scene index')
        check_override(blocked, lambda d: d['blocked'].append({'questId': QID}), 'still blocked')

    def test_generated_order_dp_mapping_is_rejected(self):
        # the generator's own seq-1 mapping (5/6/7) must fail the speaker rule: this is why the quest was not installed
        gen = {q['questId']: q for q in jload(REPO / 'data/original-client/quests/definitions-e25d.json')['quests']}[QID]
        jsave(self.defs / ('%d.json' % QID), dict(gen, gates=[], needsTestGrant=[], prerequisitesInList=True))
        shutil.copy(SOURCE_SCENE, self.defs / 'scenes' / ('%d.json' % QID))
        e = self.errors()
        self.assertTrue(any('speaker key' in x or 'several keys' in x for x in e), e)
        self.assertTrue(any('order-dp' in x for x in e), e)

    def test_wrong_npc_name_is_rejected(self):
        q = jload(self.defs / '66284.json')
        q['steps'][1]['targetEnpc'][0]['name'] = '商人'
        jsave(self.defs / '66284.json', q)
        self.assertTrue(any('name' in x and 'ENpcResident' in x for x in self.errors()))

    def test_wrong_level_row_is_rejected(self):
        q = jload(self.defs / '66284.json')
        q['steps'][1]['targetEnpc'][0]['levelRow'] = 4250573
        jsave(self.defs / '66284.json', q)
        self.assertTrue(any('Level 4250573' in x for x in self.errors()))

    def test_unknown_scene_is_rejected(self):
        q = jload(self.defs / '66284.json')
        q['steps'][1]['interactions'][0]['headScene'] = 99
        jsave(self.defs / '66284.json', q)
        e = self.errors()
        self.assertTrue(any('scene 99' in x for x in e), e)
        self.assertTrue(any('disagree' in x for x in e), e)

    def test_broken_chain_is_rejected(self):
        q = jload(self.defs / '66284.json')
        q['requirements']['previous'] = [66282]
        jsave(self.defs / '66284.json', q)
        e = self.errors()
        self.assertTrue(any('previous' in x for x in e), e)

    def test_open_quest_with_definition_is_rejected(self):
        jsave(self.defs / '66282.json', {'questId': 66282})
        self.assertTrue(any('OPEN quest 66282 has a definition' in x for x in self.errors()))

    def test_unserved_capability_is_rejected(self):
        q = jload(self.defs / '66284.json')
        q['capabilities'] = ['emote']
        jsave(self.defs / '66284.json', q)
        self.assertTrue(any('not served' in x for x in self.errors()))

    def test_wrong_reward_is_rejected(self):
        q = jload(self.defs / '66284.json')
        q['rewards']['items'][0]['count'] = 1
        q['rewards']['gil'] = 100
        jsave(self.defs / '66284.json', q)
        e = self.errors()
        self.assertTrue(any('reward items' in x for x in e), e)
        self.assertTrue(any('gil/expFactor' in x for x in e), e)

    def test_wrong_item_name_is_rejected(self):
        q = jload(self.defs / '66284.json')
        q['rewards']['items'][0]['name'] = '染劑'
        jsave(self.defs / '66284.json', q)
        self.assertTrue(any('Item sheet' in x for x in self.errors()))

    def test_missing_loadcore_key_is_rejected(self):
        q = jload(self.defs / '66284.json')
        del q['rewards']['optionalItems']
        jsave(self.defs / '66284.json', q)
        self.assertTrue(any('rewards.optionalItems' in x for x in self.errors()))

    def test_exd_override_is_used(self):
        # REVIEW fix 1: the EXD folder is overridable; a folder without the sheets must fail, not silently use the install path
        missing = self.tmp / 'no-exd'
        os.makedirs(missing)
        s = C.Sheets(REPO, exd=missing)
        self.assertEqual(s.exd, missing)
        with self.assertRaises(Exception):
            C.check(self.defs, REPO, sheets=s)
        self.assertEqual(C.Sheets(REPO).exd, C.INSTALL_EXD)

    def test_builder_reproduces_the_delivered_files(self):
        out = self.tmp / 'rebuilt'
        os.makedirs(out / 'scenes')
        q, smap = B.build(str(REPO), QID)
        jsave(out / '66284.json', q)
        jsave(out / 'scenes' / '66284.json', smap)
        for rel in ('66284.json', 'scenes/66284.json'):
            # git apply may check the files out with CRLF (core.autocrlf): compare with line ends normalised
            norm = lambda b: b.replace(b'\r\n', b'\n')   # noqa: E731
            self.assertEqual(norm((out / rel).read_bytes()), norm((DEFS / rel).read_bytes()), rel)


class FrontConsumerTests(unittest.TestCase):
    """The merged quest as the front would load it (QuestPlans with OF_SCENES_NEW semantics, SceneDocs on the e27-b scene map)."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(REPO / 'work' / 'original-client-run'))
        import event_flow as ef   # noqa: E402
        import scene_flow as sf   # noqa: E402
        cls.ef, cls.sf = ef, sf
        doc = copy.deepcopy(jload(REPO / 'data/original-client/quests/playable.json'))
        if not MERGED:
            doc['quests'] = [q for q in doc['quests'] if q['questId'] != QID] + [jload(DEFS / '66284.json')]
        cls.plans = ef.QuestPlans(doc, scenes_new=True, legacy=None)
        cls.docs = sf.SceneDocs(str(REPO / 'data/original-client/quests/scenes' if MERGED else DEFS / 'scenes'))
        cls.plans.scene_docs = cls.docs

    def head(self, seq, base):
        st = self.plans.step(QID, seq)
        it = self.ef.scene_interaction(self.docs, QID, st, base)
        return it and it['headScene']

    def test_scene_per_actor(self):
        self.assertEqual(self.head(0, 1006196), 0)
        self.assertEqual({b: self.head(1, b) for b in (1006204, 1006205, 1006206)}, {1006204: 2, 1006205: 4, 1006206: 6})
        self.assertEqual(self.head(255, 1006196), 8)

    def test_no_step_blocked(self):
        self.assertFalse(any(st.get('scenesBlocked') for st in self.plans.get(QID)['steps']))

    def test_offered_only_after_66283_at_level_24(self):
        m = self.ef.QuestMirror()
        m.level = 24
        with patch.dict(os.environ, OF_QUEST_VARS='1'):
            self.assertFalse(self.ef._available(self.plans, m, QID))
            m.completed = {66283}
            self.assertTrue(self.ef._available(self.plans, m, QID))
            m.level = 23
            self.assertFalse(self.ef._available(self.plans, m, QID))
        m.level = 24
        with patch.dict(os.environ, OF_QUEST_VARS='0'):
            self.assertEqual(self.ef._available(self.plans, m, QID), not MERGED)


class InertTests(unittest.TestCase):
    def test_nothing_reads_the_folder(self):
        hits = []
        skip = {'game', 'bin', 'obj', '__pycache__', 'logs', 'state'}   # never walk the game junction or build output
        for root in (REPO / 'src', REPO / 'work' / 'original-client-run'):
            for d, dirs, files in os.walk(root):
                dirs[:] = [x for x in dirs if x not in skip and not os.path.islink(os.path.join(d, x))]
                for f in files:
                    p = Path(d) / f
                    if p.suffix in ('.py', '.cs') and LANE.search(p.read_text(encoding='utf-8', errors='replace')):
                        hits.append(str(p))
        self.assertEqual(hits, [])

    def test_lane_name_boundary(self):
        self.assertFalse(LANE.search('e27-blk-npcs-hw/395.json'))
        for path in ('"e27-b"', 'quests/e27-b/66284.json', r'quests\E27-B\scenes'):
            self.assertTrue(LANE.search(path))

    def test_registration(self):
        qs = jload(REPO / 'data/original-client/quests/playable.json')['quests']
        matches = [i for i, row in enumerate(qs) if row['questId'] == QID]
        if not MERGED:
            self.assertEqual(matches, [])
            return
        self.assertEqual(len(matches), 1)
        expected = jload(DEFS / '66284.json')
        self.assertEqual(expected.pop('gates'), [])
        self.assertEqual(expected.pop('e27b')['lane'], 'msq-b')
        self.assertEqual(expected['capabilities'], [])
        expected.update(order=matches[0], capabilities=['quest-var-sync'])
        self.assertEqual(qs[matches[0]], expected)
        self.assertEqual(jload(REPO / 'data/original-client/quests/scenes/66284.json'),
                         jload(DEFS / 'scenes/66284.json'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
