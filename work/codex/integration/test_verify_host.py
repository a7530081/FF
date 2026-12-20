"""Simulate scheduling without launching the offline host or writing a report."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_host as host


FIRST = ("chapters-batch", "chapters-jobs", "chapters-scenes")


class FakePool:
    """Record submitted groups separately from completed checks."""
    def __init__(self):
        self.groups = []
        self.completed = {}

    def map(self, check, names):
        names = tuple(names)
        self.groups.append((names, tuple(self.completed)))
        return map(check, names)

    def check(self, name):
        if name in self.completed:
            raise AssertionError(f"Repeated scenario: {name}")
        row = {"name": name, "errors": [], "report": object()}
        self.completed[name] = row
        return row


class HostScheduling(unittest.TestCase):
    def test_full_run_and_custom_order_reuse_all_original_reports(self):
        self.assertEqual(len(host.NAMES), 117)
        custom = [host.NAMES[-1], *reversed(host.NAMES), FIRST[0]]
        for only in (None, custom):
            with self.subTest(default=only is None):
                pool = FakePool()
                rows = host.run_scenarios(pool, pool.check, only)
                order = tuple(dict.fromkeys(only or host.NAMES))
                remaining = tuple(n for n in order if n not in FIRST)
                self.assertEqual(pool.groups, [(FIRST, ()), (remaining, FIRST)])
                self.assertEqual(len(pool.completed), 117)
                self.assertEqual([r["name"] for r in rows], list(order))
                for row in rows:
                    self.assertIs(row, pool.completed[row["name"]])

    def test_any_error_in_first_group_prevents_other_submissions(self):
        for bad in FIRST:
            with self.subTest(failing=bad):
                pool = FakePool()

                def check(name):
                    row = pool.check(name)
                    if name == bad:
                        row["errors"].append("failed")
                    return row

                rows = host.run_scenarios(pool, check, list(reversed(host.NAMES)))
                self.assertEqual(pool.groups, [(FIRST, ())])
                self.assertEqual(tuple(pool.completed), FIRST)
                self.assertEqual([r["name"] for r in rows], [n for n in reversed(host.NAMES) if n in FIRST])
                self.assertEqual([r["name"] for r in rows if r["errors"]], [bad])

    def test_late_error_keeps_full_matrix(self):
        pool = FakePool()

        def check(name):
            row = pool.check(name)
            if name == "disabled":
                row["errors"].append("failed")
            return row

        rows = host.run_scenarios(pool, check, None)
        self.assertEqual(tuple(r["name"] for r in rows), host.NAMES)
        self.assertEqual([r["name"] for r in rows if r["errors"]], ["disabled"])

    def test_subset_keeps_requested_order_and_deduplicates(self):
        pool = FakePool()
        only = ["systems", "chapters-scenes", "systems", "chapters-jobs", "chapters-batch", "disabled"]
        rows = host.run_scenarios(pool, pool.check, only)
        expected = ("systems", "chapters-scenes", "chapters-jobs", "chapters-batch", "disabled")
        self.assertEqual(pool.groups, [(expected, ())])
        self.assertEqual(tuple(r["name"] for r in rows), expected)

    def test_subset_does_not_add_missing_profiles(self):
        pool = FakePool()
        rows = host.run_scenarios(pool, pool.check, ["chapters-jobs"])
        self.assertEqual(pool.groups, [(("chapters-jobs",), ())])
        self.assertEqual(rows, [pool.completed["chapters-jobs"]])

    def test_first_group_exception_propagates_without_later_submissions(self):
        pool = FakePool()

        def failed(name):
            raise TimeoutError(name)

        with self.assertRaises(TimeoutError):
            host.run_scenarios(pool, failed, None)
        self.assertEqual(pool.groups, [(FIRST, ())])


if __name__ == "__main__":
    unittest.main()
