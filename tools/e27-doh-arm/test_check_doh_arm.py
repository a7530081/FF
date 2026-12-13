import io
import json
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _arm_data as A  # noqa: E402
import check_doh_arm as C  # noqa: E402
from _sheets import ROOT  # noqa: E402

import os
DATA = Path(os.environ.get('E27_ARM_DATA') or ROOT / 'data/original-client/quests/e27-doh-ARM')


def run(data, *extra):
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = C.main(['--data', str(data), *extra])
    return rc, json.loads(buf.getvalue())


class T(unittest.TestCase):
    def test_clean(self):
        rc, out = run(DATA)
        self.assertEqual(rc, 0, out)
        self.assertEqual(out['registered'], [])

    def test_force_register_fails(self):
        with tempfile.TemporaryDirectory() as td:
            shutil.copytree(DATA, td, dirs_exist_ok=True)
            reg = A.jload(Path(td) / 'register.json')
            reg['register'].append(reg['closed'].pop(3))   # 65812
            (Path(td) / 'register.json').write_text(json.dumps(reg, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
            rc, out = run(td, '--no-rebuild')
            self.assertEqual(rc, 1)
            self.assertTrue(any('registered but unserved' in i for i in out['issues']))

    def test_name_tamper_fails(self):
        with tempfile.TemporaryDirectory() as td:
            shutil.copytree(DATA, td, dirs_exist_ok=True)
            f = Path(td) / '65812.json'
            d = A.jload(f)
            d['name'] = '錯誤名稱'
            f.write_text(json.dumps(d, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
            rc, out = run(td, '--no-rebuild')
            self.assertEqual(rc, 1)

    def test_hq_quests(self):
        items = A.jload(DATA / 'items.json')['quests']
        hq = sorted(int(q) for q, v in items.items() if any(e['hqRequired'] for e in v.values()))
        self.assertEqual(hq, [65815, 65816, 65817, 65818, 65819, 65820])
        self.assertEqual(items['65812']['RITEM0']['count'], 12)
        self.assertEqual(items['65811']['RITEM0']['count'], 3)

    def test_codex_no_value_mismatch(self):
        cc = A.jload(DATA / 'codex-compare.json')
        self.assertEqual(cc['valueMismatches'], [])
        self.assertEqual(cc['questRecipes']['notSimple'], [])

    def test_chain_complete(self):
        reg = A.jload(DATA / 'register.json')
        self.assertEqual([e['questId'] for e in reg['closed']], list(A.CHAIN) + list(A.EXTRA))


if __name__ == '__main__':
    unittest.main()
