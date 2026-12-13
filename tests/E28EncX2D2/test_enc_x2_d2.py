import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHECK = ROOT / "tools/e28/enc_x2_d2/check_enc_x2_d2.py"
REPO = os.environ.get("E28_REPO") or str(ROOT)


def run(*args):
    return subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(CHECK), "--repo", REPO, *args], capture_output=True, text=True, encoding="utf8")


class EncX2D2(unittest.TestCase):
    def test_structure_clean(self):
        r = run("--no-sheets")
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_sheets_clean_and_selftest(self):
        if not Path(REPO, "tools/job_audit/local_excel.py").exists():
            self.skipTest("repo with sheets reader not available")
        r = run("--selftest")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertNotIn("MISSED", r.stdout)


if __name__ == "__main__":
    unittest.main()
