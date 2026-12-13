import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/duty_audit"))
import check_e27_3_duties as c  # noqa: E402


class E27Duty3(unittest.TestCase):
    def test_all_five_clean(self):
        self.assertEqual(c.run(), [])

    def test_negative_controls(self):
        self.assertEqual(c.selftest(), 7)

    def test_open_set(self):
        for n in (59, 60, 61):
            d = c.read(c.DUTIES / f"e27-3/cfc-{n}.json")
            self.assertEqual(d["clear"]["sequence"], [])
            self.assertEqual(d["boss"]["nameVerdict"], "candidate")


if __name__ == "__main__":
    unittest.main()
