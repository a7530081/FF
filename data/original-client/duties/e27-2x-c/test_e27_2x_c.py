import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_e27_2x_c as c


class E27TwoXC(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx = c.Ctx()

    def test_clean(self):
        self.assertEqual(c.run(self.ctx), [])

    def test_negative_controls(self):
        ok, n = c.selftest(self.ctx)
        self.assertEqual(ok, n)

    def test_default_off(self):
        self.assertIs(c.load("register.json")["registered"], False)


if __name__ == "__main__":
    unittest.main()
