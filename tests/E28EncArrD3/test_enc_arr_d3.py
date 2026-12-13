import sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/e28/enc_arr_d3"))
import check_enc_arr_d3 as C  # noqa: E402  (ROOT defaults to the repo root two levels above tools/e28/..)


class EncArrD3(unittest.TestCase):
    def test_current_data_passes(self):
        files, issues = C.run()
        self.assertEqual(len(files), 5)
        self.assertEqual(issues, [])

    def test_negative_controls(self):
        self.assertTrue(C.selftest())


if __name__ == "__main__":
    unittest.main()
