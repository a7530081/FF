"""Tests for the E27 doh-FSH lane (python -I -B -X utf8 -m unittest test_check_doh_fsh from this folder; E27_ROOT = repo checkout, default 4 levels up)."""
import json, os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get('E27_ROOT', HERE.parents[3]))
sys.path.insert(0, str(HERE))
import check_doh_fsh as C  # noqa: E402
import fsh_data as F  # noqa: E402


def copy_here(dst):
    d = Path(dst) / 'e27'
    shutil.copytree(HERE, d, ignore=shutil.ignore_patterns('__pycache__'))
    return d


class T(unittest.TestCase):
    def test_register_agrees_with_data(self):
        errors, notes, servable = C.check(ROOT, use_sheets=False)
        self.assertEqual(errors, [])
        self.assertEqual(servable, [66670, 66643])

    @unittest.skipUnless(all(p.is_dir() for p in F.sheet_dirs()), "local tables or schema not found (set E27_EXD / E27_SCHEMA)")
    def test_sheets_and_codex_packs(self):
        errors, notes, _ = C.check(ROOT, use_sheets=True)
        self.assertEqual(errors, [])
        self.assertFalse([n for n in notes if 'SKIPPED' in n], notes)

    def test_every_traded_fish_is_not_crafted_or_gathered(self):
        data = C.jl(HERE / 'fsh-data.json')
        fish = {t['item'] for q in data['quests'].values() for t in q['trades']}
        self.assertEqual(len(fish), 11)
        for f in fish:
            s = data['itemSources'][str(f)]
            self.assertEqual((s['recipes'], s['gatheringItemRows']), ([], []))
            self.assertTrue(s['fishingSpotRows'] and s['fishParameterRows'])

    def test_stale_register_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = copy_here(tmp)
            r = C.jl(d / 'register.json')
            r['quests'][2]['blockers'] = [b for b in r['quests'][2]['blockers'] if b['kind'] != 'real-item-trade']
            (d / 'register.json').write_text(json.dumps(r, ensure_ascii=False), encoding='utf-8')
            errors, _, _ = C.check(ROOT, use_sheets=False, here=d)
            self.assertTrue([e for e in errors if 'blocker kinds differ' in e], errors)

    def test_blocked_quest_with_a_definition_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = copy_here(tmp)
            shutil.copy(d / '66643.json', d / '66644.json')
            errors, _, _ = C.check(ROOT, use_sheets=False, here=d)
            self.assertTrue([e for e in errors if '66644' in e and 'blocked but has a definition file' in e], errors)

    def test_unserved_capability_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = copy_here(tmp)
            f = d / '66643.json'
            j = C.jl(f)
            j['quest']['capabilities'] = ['eobj-interact']
            f.write_text(json.dumps(j, ensure_ascii=False), encoding='utf-8')
            errors, _, _ = C.check(ROOT, use_sheets=False, here=d)
            self.assertTrue([e for e in errors if 'not served' in e], errors)

    def test_definition_generator_selftest_on_65557(self):
        r = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(HERE / 'gen_definitions.py'), '--root', str(ROOT), '--selftest'], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_definition_generator_is_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(HERE / 'gen_definitions.py'), '--root', str(ROOT), '--out', tmp], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            for n in ('66670.json', '66643.json', 'scenes/66670.json', 'scenes/66643.json'):
                self.assertEqual((Path(tmp) / n).read_bytes().replace(b'\r\n', b'\n'), (HERE / n).read_bytes().replace(b'\r\n', b'\n'), n)   # git apply may write CRLF (core.autocrlf)


if __name__ == '__main__':
    unittest.main()
