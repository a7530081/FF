"""Offline tests for arr_post.py (lane c5-arr-post). Plain unittest.

Env: E27AP_REPO_ROOT (default: repo root above this file), E27AP_DEFS (default: <repo>/data/original-client/quests/e27-arr-post),
E27AP_LANES (folder where the msq2x-21-23 / msq2x-24-25 / msq2x-255 patches were applied; lane tests skip without it),
E27AP_MERGED=1 after the integrator merged the lanes.
"""
import copy
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arr_post as A  # noqa: E402

REPO = Path(os.environ.get('E27AP_REPO_ROOT') or HERE.parents[3])
DEFS = Path(os.environ.get('E27AP_DEFS') or REPO / A.DEFS_REL)
LANES = os.environ.get('E27AP_LANES') or None
MERGED = os.environ.get('E27AP_MERGED') == '1'

_FRESH = {}


def fresh(lanes):
    if lanes not in _FRESH:
        _FRESH[lanes] = A.build(REPO, lanes)
    return _FRESH[lanes]


class Base(unittest.TestCase):
    def mutate(self, fn, reg_fn=None):
        d = Path(tempfile.mkdtemp())
        try:
            st = A.jload(DEFS / 'stations.json')
            rg = A.jload(DEFS / 'register.json')
            fn(st)
            if reg_fn:
                reg_fn(rg)
            (d / 'stations.json').write_text(json.dumps(st, ensure_ascii=False), encoding='utf-8')
            (d / 'register.json').write_text(json.dumps(rg, ensure_ascii=False), encoding='utf-8')
            return A.check(REPO, d, LANES, MERGED)
        finally:
            shutil.rmtree(d)

    def row(self, st, qid):
        return next(r for r in st['stations'] if r['questId'] == qid)

    def assertErr(self, errs, text):
        self.assertTrue(any(text in e for e in errs), '%r not in %r' % (text, errs))


class Positive(Base):
    def test_clean(self):
        self.assertEqual(A.check(REPO, DEFS, LANES, MERGED), [])

    def test_order_equals_codex_scope(self):
        scope = A.jload(REPO / 'work/codex/arr-post/scope.json')['quests']
        st = A.jload(DEFS / 'stations.json')['stations']
        self.assertEqual([r['id'] for r in scope], [r['questId'] for r in st])

    def test_names_match_codex(self):
        scope = {r['id']: r['name'] for r in A.jload(REPO / 'work/codex/arr-post/scope.json')['quests']}
        for r in A.jload(DEFS / 'stations.json')['stations']:
            self.assertEqual(scope[r['questId']], r['name'])

    def test_branch_and_merge(self):
        st = {r['questId']: r for r in A.jload(DEFS / 'stations.json')['stations']}
        self.assertEqual(st[65956]['next'], [65957, 65959])
        self.assertEqual(st[65961]['previous'], [65958, 65960])
        self.assertEqual(st[65961]['previousJoin'], 'all')
        self.assertEqual(st[65964]['next'], [67116])
        self.assertEqual(st[66711]['previous'], [70058])

    @unittest.skipIf(MERGED, 'HEAD counts only')
    def test_counts(self):
        c = A.jload(DEFS / 'stations.json')['counts']
        self.assertEqual(c, {'installed': 37, 'registered': 4, 'open': 39})

    @unittest.skipUnless(LANES, 'needs E27AP_LANES')
    def test_single_conflict_is_65963(self):
        rows = fresh(LANES)
        conflicts = [r['questId'] for r in rows if any(v != r['laneStatus'] for v in r['otherLanes'].values())]
        # before the merge step 65963 is the single conflict; after msq2x-24-25 drops it from open[] (merge step) there is none
        self.assertIn(conflicts, ([65963], []))


class Negative(Base):
    def test_name(self):
        self.assertErr(self.mutate(lambda s: self.row(s, 65963).update(name='漫長的慶功')), 'quest 65963 name')

    def test_previous(self):
        self.assertErr(self.mutate(lambda s: self.row(s, 65961).update(previous=[65958])), 'quest 65961 previous')

    def test_join(self):
        self.assertErr(self.mutate(lambda s: self.row(s, 65961).update(previousJoin='any')), 'quest 65961 previousJoin')

    def test_tree_order(self):
        self.assertErr(self.mutate(lambda s: self.row(s, 66711).update(scenarioTree={'order': 9999, 'label': 'T_VER210_01_01'})),
                       'quest 66711 scenarioTree')

    def test_owner(self):
        self.assertErr(self.mutate(lambda s: self.row(s, 65963).update(owner='msq2x-24-25')), 'quest 65963 owner')

    def test_missing_row(self):
        self.assertErr(self.mutate(lambda s: s['stations'].pop()), 'missing')

    @unittest.skipIf(MERGED, 'HEAD only')
    def test_in_playable(self):
        self.assertErr(self.mutate(lambda s: self.row(s, 65963).update(inPlayable=True)), 'quest 65963 inPlayable')

    def test_register_quests_must_be_empty(self):
        self.assertErr(self.mutate(lambda s: None, lambda r: r.update(quests=[{'questId': 1}])), 'quests[] must stay empty')

    def test_switches(self):
        self.assertErr(self.mutate(lambda s: None, lambda r: r.update(switches=['X=1'])), 'switches must be empty')

    def test_counts_mismatch(self):
        self.assertErr(self.mutate(lambda s: None, lambda r: r.update(counts={'installed': 0})), 'register counts')

    def test_decision_text(self):
        self.assertErr(self.mutate(lambda s: self.row(s, 66996).update(decisionVsCodex='接')), 'decisionVsCodex')

    def test_superseded_listing_may_disappear_but_others_may_not(self):
        if not LANES:
            self.skipTest('needs E27AP_LANES')
        self.assertEqual(self.mutate(lambda s: self.row(s, 65963).update(otherLanes={})), [])
        self.assertErr(self.mutate(lambda s: self.row(s, 65963).update(otherLanes={'msq2x-21-23': 'open'})), 'quest 65963 otherLanes')

    def test_two_versions(self):
        self.assertErr(self.mutate(lambda s: self.row(s, 65963).update(otherLanes={'msq2x-24-25': 'registered'})), 'two versions')

    def test_open_without_blocker(self):
        def f(s):
            self.row(s, 65589).update(laneDetail='')
        errs = self.mutate(f)
        self.assertErr(errs, 'OPEN without an exact blocker')

    @unittest.skipUnless(LANES, 'needs E27AP_LANES')
    def test_lane_status(self):
        self.assertErr(self.mutate(lambda s: self.row(s, 66979).update(laneStatus='registered')), 'quest 66979 laneStatus')


class Schema(unittest.TestCase):
    def test_tracked_copy_used_without_state_and_hash_pinned(self):
        d = Path(tempfile.mkdtemp())
        try:
            src = A.quest_schema(REPO)
            tracked = d / A.QUEST_SCHEMA_TRACKED
            tracked.parent.mkdir(parents=True)
            shutil.copyfile(src, tracked)
            self.assertEqual(A.quest_schema(d), tracked, 'clean clone (no state/) falls back to the tracked identical copy')
            tracked.write_bytes(tracked.read_bytes().replace(b'\r\n', b'\n').replace(b'\n', b'\r\n'))
            self.assertEqual(A.quest_schema(d), tracked, 'a CRLF checkout (core.autocrlf=true) has the same normalised hash')
            tracked.write_bytes(tracked.read_bytes() + b'#')
            with self.assertRaises(ValueError):
                A.quest_schema(d)
            tracked.unlink()
            with self.assertRaises(FileNotFoundError):
                A.quest_schema(d)
        finally:
            shutil.rmtree(d)


class Inert(unittest.TestCase):
    def test_nothing_reads_the_folder(self):
        hits = [p for p in list((REPO / 'src').rglob('*.cs')) + list((REPO / 'work/original-client-run').glob('*.py'))
                if 'e27-arr-post' in p.read_text(encoding='utf-8', errors='ignore')]
        self.assertEqual(hits, [])


if __name__ == '__main__':
    unittest.main()
