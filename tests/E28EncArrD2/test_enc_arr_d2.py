import os, subprocess, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
CHK = ROOT / 'tools/e28/check_enc_arr_d2.py'


def run(*args):
    return subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(CHK), *args], capture_output=True, text=True, encoding='utf8')


class EncArrD2(unittest.TestCase):
    def test_clean(self):
        r = run('--root', str(ROOT)); self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_negative_controls(self):
        r = run('--root', str(ROOT), '--selftest'); self.assertEqual(r.returncode, 0, r.stdout + r.stderr); self.assertNotIn('MISSED', r.stdout)


if __name__ == '__main__':
    unittest.main()
