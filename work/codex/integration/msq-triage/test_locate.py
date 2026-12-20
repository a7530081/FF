"""Offline integrity and first-stop tests. No host or player state."""
import sys
from pathlib import Path
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import locate as m


class Locator(unittest.TestCase):
    def test_deep_chain_is_checked_at_each_link(self):
        import json
        names = ["msq-host-%032x" % n for n in range(47)]
        common = dict(profile="chapters-batch", stage="test", release="r", profileHash="p", modules=[], catalogHash="c")
        summary = dict(id=99, stop=255, accepted=True, paid=True, blocker=None)
        outcome = dict(summary, stoppedAt=255, fault=None)
        docs, files = {}, {}
        for n, name in enumerate(names):
            event = dict(common, changes=[dict(id=99, now=outcome)] if not n else [])
            if n:
                event.update(baseline=names[n-1], baselineHash=str(n-1), priorEvidenceHash=docs[names[n-1]]["evidenceHash"])
            files[name] = json.dumps(event).encode()
            docs[name] = dict(common, rows=[summary.copy()], evidenceHash=m.sha(files[name]))

        def get(name, expected):
            self.assertEqual(expected, str(names.index(name)))
            return docs[name]

        with patch.object(m, "baseline", side_effect=get), patch.object(m, "read", side_effect=lambda p: files[p.parent.name]):
            self.assertEqual(m.receipt(names[-1], 99, "46")[2], outcome)
            with self.assertRaisesRegex(ValueError, "chain"):
                m.receipt(names[-1], 99, "46", (names[7],))
            docs[names[9]]["rows"][0]["paid"] = False
            with self.assertRaisesRegex(ValueError, "unverified carried"):
                m.receipt(names[-1], 99, "46")
            docs[names[9]]["rows"][0]["paid"] = True
            files[names[9]] += b" "
            with self.assertRaisesRegex(ValueError, "digest"):
                m.receipt(names[-1], 99, "46")

    def test_refuse_paths(self):
        for name in ("../state", "msq-host-../a", "msq-host-" + "a"*32 + "/file"):
            with self.assertRaises(ValueError):
                m.directory(name)

    def test_out_of_scope(self):
        for qid in (0, 66726, 1_000_000, None):
            with self.assertRaises(ValueError):
                m.locate(qid)

    def test_priority_rejects_stale_catalog(self):
        with patch.object(m, "baseline", return_value={"catalogHash": "stale"}):
            with self.assertRaisesRegex(ValueError, "stale"):
                m.priorities(m.DEFAULT, 5)

    @unittest.skipUnless((m.ROOT / m.directory(m.DEFAULT) / "baseline.json").is_file(), "archived host evidence absent")
    def test_priority_uses_remaining_causes(self):
        ranks = m.priorities(m.DEFAULT, 100)
        self.assertEqual(sum(t["firstStops"] for t in ranks),
                         sum(not r["paid"] for r in m.baseline(m.DEFAULT)["rows"]))
        self.assertTrue(all(t["firstStops"] >= t["singleCause"] == len(t["ids"]) for t in ranks))
        self.assertEqual(ranks[0]["singleCause"], max(x["singleCause"] for x in ranks))
        paid = {r["id"] for r in m.baseline(m.DEFAULT)["rows"] if r["paid"]}
        self.assertFalse(paid & {q for t in ranks for q in t["ids"]})
        exact = {q for t in m.priorities(m.DEFAULT, 100, single_step=True) for q in t["ids"]}
        rows = {q:row for version in m.catalog()[1] for q,row in m.volume(version).items()}
        self.assertEqual(exact, {q for t in ranks for q in t["ids"]
                                 if sum(bool(s["block"]) for s in rows[q]["steps"]) == 1})
        self.assertFalse(paid & exact)
        for v in m.catalog()[1]:
            self.assertTrue(all(q in m.volume(v) for t in m.priorities(m.DEFAULT, 100, expansion=v)
                                for q in t["ids"]))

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
        letter = m.locate(67774, requested=255)
        self.assertTrue(letter["paid"] and letter["requestedCompleted"])
        self.assertEqual(letter["lastSuccess"]["seq"], 255)
        trade = m.locate(68825, requested=255)
        self.assertEqual((trade["lastSuccess"]["seq"], trade["sequence"], trade["source"]), (1, 2, "manifest"))
        self.assertFalse(trade["requestedCompleted"])
        self.assertIsNone(trade["hostCode"])
        self.assertEqual(trade["eventItems"], [2002576, 2002577])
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
