"""unittest for tools/e27_open_aetheryte (engineering only). Each negative case mutates a copy of the table and expects its own error.
Usage (repo root): python -I -B -X utf8 tools/e27_open_aetheryte/test_open_aetheryte.py   (env REPO_ROOT / FFXIV_TC_EXD as for the checker)
"""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_open_aetheryte as C   # noqa: E402


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='e27ae-'))
        self.t = self.tmp / 'attunement-table.json'
        shutil.copy(C.DEFAULT_TABLE, self.t)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def mutate(self, fn):
        with open(self.t, encoding='utf8') as f:
            o = json.load(f)
        fn(o)
        with open(self.t, 'w', encoding='utf8', newline='\n') as f:
            json.dump(o, f, ensure_ascii=False, indent=1)

    def assertFails(self, needle):
        errs, _ = C.check(self.t)
        self.assertTrue(any(needle in e for e in errs), 'expected %r in %r' % (needle, errs))


def row(o, aid):
    return next(r for r in o['rows'] if r['aetheryteId'] == aid)


class Positive(Base):
    def test_clean(self):
        errs, notes = C.check(self.t)
        self.assertEqual(errs, [])

    def test_counts(self):
        with open(self.t, encoding='utf8') as f:
            c = json.load(f)['counts']
        self.assertEqual(c, dict(rows=68, withPlacement=52, teleportListed=27, shards=41, gaps=23))

    def test_known_rows(self):
        with open(self.t, encoding='utf8') as f:
            o = json.load(f)
        r2 = row(o, 2)
        self.assertEqual((r2['name'], r2['territory'], r2['placement'][0]['handlerId']), ('格里達尼亞新街', 132, 0x50002))
        g = {x['aetheryteId']: x['missing'] for x in o['gaps']}
        self.assertEqual(g[16], ['placement'])          # 瞭望陣營地: arrival known, no placement
        self.assertEqual([g[k] for k in range(62, 69)], [['arrival']] * 7)
        self.assertEqual([k for k in g if set(g[k]) == {'arrival', 'placement'}], [55, 69, 89])
        self.assertEqual(sum('placement' in missing for missing in g.values()), 16)
        self.assertEqual(sum('arrival' in missing for missing in g.values()), 10)


class Negative(Base):
    def test_name_not_verbatim(self):
        if C.EXD is None or not C.EXD.is_dir():
            self.skipTest('no TC install')
        self.mutate(lambda o: row(o, 2).__setitem__('name', '格里達尼亞'))
        self.assertFails('not verbatim')

    def test_register_enabled(self):
        errors, _ = C.check(self.t, register={'enabled': True})
        self.assertIn('registration must remain disabled', errors)

    def test_stale(self):
        self.mutate(lambda o: row(o, 3).__setitem__('invisible', True))
        self.assertFails('table is stale')

    def test_handler_rule(self):
        self.mutate(lambda o: row(o, 2)['placement'][0].__setitem__('handlerId', 0x50003))
        self.assertFails('handler is not 0x50000 + id')

    def test_duplicate_id(self):
        self.mutate(lambda o: o['rows'].append(dict(row(o, 2))))
        self.assertFails('ids not unique')

    def test_gap_dropped(self):
        self.mutate(lambda o: o.__setitem__('gaps', o['gaps'][1:]))
        self.assertFails('gap list != rows')

    def test_gap_without_reason(self):
        self.mutate(lambda o: o['gaps'][0].__setitem__('missing', []))
        self.assertFails('gap row without a reason')

    def test_counts(self):
        self.mutate(lambda o: o['counts'].__setitem__('withPlacement', 46))
        self.assertFails('counts disagree')

    def test_teleport_kind(self):
        self.mutate(lambda o: next(r for r in o['rows'] if r['kind'] == 'aethernet-shard').__setitem__('teleportListed', True))
        self.assertFails('teleport-listed but kind')


class Inert(unittest.TestCase):
    def test_nothing_reads_the_folder(self):
        root = Path(C.b.ROOT)
        hits = []
        for sub in ('src', 'work/original-client-run'):
            for p in (root / sub).rglob('*'):
                if p.suffix in ('.cs', '.py') and p.is_file():
                    try:
                        s = p.read_text(encoding='utf8', errors='ignore')
                    except OSError:
                        continue
                    if 'e27-open-aetheryte' in s or 'e27_open_aetheryte' in s:
                        hits.append(str(p))
        self.assertEqual(hits, [])


if __name__ == '__main__':
    unittest.main()
