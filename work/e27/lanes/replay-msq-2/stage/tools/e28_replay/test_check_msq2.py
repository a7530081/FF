import json, os, shutil, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get('E28_DATA_ROOT') or os.path.abspath(os.path.join(HERE, '..', '..'))  # repo root (data/)
FXROOT = os.environ.get('E28_FX_ROOT') or os.path.abspath(os.path.join(HERE, '..', '..'))  # holds tests/fixtures
sys.path.insert(0, HERE)
import check_msq2 as C

FX = os.path.join(FXROOT, 'tests', 'fixtures', 'e28-replay', 'msq-2')


class T(unittest.TestCase):
    def test_pass(self):
        errs, _ = C.check(ROOT, FX)
        self.assertEqual(errs, [])

    def _mutated(self, qid, fn):
        tmp = tempfile.mkdtemp(prefix='e28t-')
        self.addCleanup(shutil.rmtree, tmp, True)
        d = os.path.join(tmp, 'fx')
        shutil.copytree(FX, d)
        p = os.path.join(d, '%d.json' % qid)
        f = json.load(open(p, encoding='utf8'))
        fn(f)
        json.dump(f, open(p, 'w', encoding='utf8'), ensure_ascii=False)
        return C.check(ROOT, d)[0]

    def test_wrong_name_fails(self):
        self.assertTrue(self._mutated(66082, lambda f: f.update(name='x')))

    def test_broken_chain_fails(self):
        self.assertTrue(self._mutated(66082, lambda f: f['steps'][0].update(seqAfter=99)))

    def test_bad_path_fails(self):
        self.assertTrue(self._mutated(66082, lambda f: f['path'].append({'seq': 7, 'n': 0, 'op': 'talk'})))

    def test_kill_without_name_fails(self):
        def m(f):
            for s in f['steps']:
                for a in s['actions']:
                    if a['op'] == 'kill':
                        a['name'] = None
                        return
        self.assertTrue(self._mutated(66154, m))

    def test_missing_fixture_fails(self):
        tmp = tempfile.mkdtemp(prefix='e28t-')
        self.addCleanup(shutil.rmtree, tmp, True)
        d = os.path.join(tmp, 'fx')
        shutil.copytree(FX, d)
        os.remove(os.path.join(d, '66082.json'))
        self.assertTrue(C.check(ROOT, d)[0])

    def test_inert(self):
        for base in ('src', os.path.join('work', 'original-client-run')):
            b = os.path.join(ROOT, base)
            if not os.path.isdir(b):
                continue
            for dp, _, fns in os.walk(b):
                for fn in fns:
                    if fn.endswith(('.cs', '.py')):
                        with open(os.path.join(dp, fn), encoding='utf8', errors='replace') as x:
                            self.assertNotIn('e28-replay/msq-2', x.read().replace('\\', '/'), fn)


if __name__ == '__main__':
    unittest.main()
