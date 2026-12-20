"""Offline integrity and first-stop tests. No host or player state."""
import sys
from pathlib import Path
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import locate as m


class Locator(unittest.TestCase):
    def test_refuse_paths(self):
        for name in ("../state", "msq-host-../a", "msq-host-" + "a"*32 + "/file"):
            with self.assertRaises(ValueError):
                m.directory(name)

    def test_out_of_scope(self):
        for qid in (0, 66726, 1_000_000, None):
            with self.assertRaises(ValueError):
                m.locate(qid)

    def test_no_receipt_no_success(self):
        with patch.object(m, "baseline", side_effect=FileNotFoundError()):
            x = m.locate(67774, requested=4)
            self.assertEqual(x["status"], "catalog-only")
            self.assertIsNone(x["paid"])
            self.assertIsNone(x["accepted"])

    def test_stale(self):
        with patch.object(m, "baseline", return_value={"catalogHash": "stale"}):
            with self.assertRaisesRegex(ValueError, "stale"):
                m.locate(67774)

    @unittest.skipUnless((m.ROOT / m.directory(m.DEFAULT) / "baseline.json").is_file(), "archived host evidence absent")
    def test_receipts(self):
        trade = m.locate(67774, requested=255)
        self.assertEqual((trade["lastSuccess"]["seq"], trade["sequence"], trade["source"]), (3, 4, "manifest"))
        self.assertFalse(trade["requestedCompleted"])
        self.assertIsNone(trade["hostCode"])
        self.assertIn(2001945, trade["eventItems"])
        self.assertIn("msq_steps.py:", trade["refusalSite"])
        water = m.locate(68023)
        self.assertEqual((water["source"], water["sites"][0]["territory"]), ("placement", 613))
        self.assertIn("Session.cs:", water["refusalSite"])
        self.assertFalse(water["accepted"])
        self.assertTrue(m.locate(68069)["paid"])
        self.assertTrue(m.locate(67774, requested=3)["requestedCompleted"])
        self.assertFalse(trade["observedInClient"])


if __name__ == "__main__":
    unittest.main()
