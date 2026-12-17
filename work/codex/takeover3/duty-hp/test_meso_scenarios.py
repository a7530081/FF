import unittest

import meso_scenarios as ms


class MesoScenarios(unittest.TestCase):
    def test_separate_opponents(self):
        out = ms.report()
        self.assertEqual((out["cfc"], out["encounter"], out["base"]), (1028, 2, 188300))
        self.assertFalse(out["includes_hellmaker"])
        self.assertEqual(out["total"], 11070000)
        self.assertEqual(out["roles"]["damage"]["opponents"], ("Ravenous", "Pestilent"))
        for role, expected in (("healer", (1970000, 1969618)), ("tank", (2500000, 2500624)),
                               ("damage", (3300000, 3300899))):
            row = out["roles"][role]
            self.assertEqual((row["center"], row["nearest"]), expected)
            self.assertEqual(len(row["samples"]), 3)
            for hp in row["samples"]:
                self.assertIsNone(ms.grid.percent(out["base"], hp))

    def test_rounding_boundaries(self):
        self.assertEqual(ms.band(188300, 1970000, 10000), ((1965000, 1974999), (1044, 1048)))
        self.assertEqual(ms.band(188300, 3200000, 100000), ((3150000, 3249999), (1673, 1725)))
        for row in ms.report()["roles"].values():
            for (lo, hi), (first, last) in row["bounds"]:
                self.assertTrue(1883 * (first - 1) < lo <= 1883 * first <= 1883 * last <= hi < 1883 * (last + 1))
        self.assertIsNone(ms.band(188300, 1000, 2)[1])
        for args in [(True, 100, 10), (188300, 11, 2), (188300, 9, 3), (188300, 100, 0)]:
            with self.assertRaises(ValueError):
                ms.band(*args)


if __name__ == "__main__":
    unittest.main()
