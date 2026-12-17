"""Run with python -B test_bound_hp.py. All observations are synthetic."""
import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout

from bound_hp import MODES, Sample, estimate, main


def bounds(*pairs, mode="unknown"):
    return estimate([Sample(1, 2, d, p) for d, p in pairs], clean=True, rounding=mode)


def contains(result, hp):
    return any(r["min"] <= hp and (r["max"] is None or hp <= r["max"])
               for r in result["hp_ranges"])


class TestHpBounds(unittest.TestCase):
    def test_all_integer_endpoints(self):
        # Independent oracle: calculate the displayed percentage from HP directly.
        for mode in (*MODES, "unknown"):
            for damage in (1, 2, 6, 25, 49, 99):
                expected = {p: set() for p in range(101)}
                for hp in range(damage + 1, 205):
                    q, r = divmod(100 * (hp - damage), hp)
                    displays = {"floor": {q}, "ceil": {q + int(r > 0)},
                                "nearest": {q + int(2*r >= hp), q + int(2*r > hp)}}
                    options = set.union(*displays.values()) if mode == "unknown" else displays[mode]
                    for percent in options:
                        expected[percent].add(hp)
                for p, want in expected.items():
                    try:
                        result = bounds((damage, p), mode=mode)
                    except ValueError:
                        got = set()
                    else:
                        got = {hp for hp in range(1, 205) if contains(result, hp)}
                    self.assertEqual(got, want, (mode, damage, p))

    def test_full_to_midpoint(self):
        result = bounds((0, 100), (25000, 50), (40000, 20))
        self.assertTrue(contains(result, 50000))
        self.assertFalse(contains(result, 2010))
        self.assertFalse(contains(result, 60000))
        self.assertEqual(result["hp_ranges"], [{"min": 49383, "max": 50632}])

    def test_unbounded_and_pre_death_zero(self):
        self.assertEqual(bounds((1, 100))["hp_ranges"], [{"min": 101, "max": None}])
        self.assertEqual(bounds((1, 99), mode="floor")["hp_ranges"], [{"min": 100, "max": None}])
        self.assertEqual(bounds((100, 0), mode="floor")["hp_ranges"], [{"min": 101, "max": 101}])
        for sample, mode in [((1, 100), "floor"), ((100, 0), "ceil")]:
            with self.assertRaises(ValueError):
                bounds(sample, mode=mode)

    def test_exact_precision(self):
        hp = 10**24
        self.assertEqual(bounds((hp // 2, 50), mode="floor")["hp_ranges"][0]["min"], hp)
        self.assertEqual(bounds((hp // 2, 50), mode="ceil")["hp_ranges"][0]["max"], hp)

    def test_same_mode_across_observations(self):
        for pairs in [[(25, 50), (30, 30)], [(1, 100), (2, 0)]]:
            with self.assertRaisesRegex(ValueError, "No integer"):
                bounds(*pairs)

    def test_unknown_does_not_mix_rounding_rules_or_bridge_gaps(self):
        # For HP=6, the first percentage requires ceil and the second floor.
        self.assertTrue(contains(bounds((1, 84)), 6))
        self.assertTrue(contains(bounds((4, 33)), 6))
        with self.assertRaises(ValueError):
            bounds((1, 84), (4, 33))
        result = bounds((34, 78), (107, 30))
        self.assertEqual(result["hp_ranges"], [{"min": 151, "max": 153}, {"min": 155, "max": 155}])
        self.assertFalse(contains(result, 154))

    def test_require_one_clean_series(self):
        a = Sample(1, 2, 10, 90)
        for bad in [[], [a, Sample(2, 2, 20, 80)], [a, Sample(1, 3, 20, 80)],
                    [Sample(0, 2, 10, 90)], [Sample(1, -1, 10, 90)],
                    [Sample(1, 2, 2.0, 90)], [Sample(True, 2, 10, 90)], [(1, 2, 10, 90)]]:
            with self.assertRaises(ValueError):
                estimate(bad, clean=True)
        with self.assertRaises(ValueError):
            estimate([a], clean=False)
        with self.assertRaises(ValueError):
            estimate([a], clean=True, rounding="other")
        for bad in [[(0, 100)], [(0, 99)], [(-1, 99)], [(1, 101)], [(1, -1)],
                    [(10, 90), (9, 89)], [(10, 90), (11, 91)], [(10, 90), (10, 89)]]:
            with self.assertRaises(ValueError):
                bounds(*bad)

    def test_cli(self):
        args = "--sample 1 2 25000 50 --sample 1 2 40000 20".split()
        buf = io.StringIO()
        with redirect_stdout(buf):
            main(["--clean", *args])
        self.assertEqual(json.loads(buf.getvalue()), bounds((25000, 50), (40000, 20)))
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as err:
            main(args)
        self.assertEqual(err.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
