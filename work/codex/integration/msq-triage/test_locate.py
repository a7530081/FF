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

    def test_batch_does_not_accept_bad_ids(self):
        for ids in ([], [None], [66726], [0], [123456], [67142] * 724):
            with self.assertRaises(ValueError):
                m.precheck(ids)

    def test_batch_distinguishes_unavailable_sources_from_results(self):
        with patch.object(m, "baseline", side_effect=FileNotFoundError()):
            result = m.precheck([67142, 67142, 67775])
        self.assertEqual((result["requests"], result["unique"], result["hostsStarted"]), (3, 2, 0))
        self.assertEqual(result["groups"], {"source-only": 2})
        self.assertEqual(result["newlyVerified"], 0)
        self.assertEqual(result["blockers"], {})
        self.assertTrue(all(not row["receipt"] for row in result["rows"]))
        first, second = [r["sourceHints"]["battleLocations"][0] for r in result["rows"]]
        self.assertEqual((first["battle"], first["territory"], first["family"]), (108, 457, "resident"))
        self.assertEqual((second["battle"], second["territory"], second["family"]), (5001, 533, "instance"))
        ctx = m.adapter()[0].context(m.ROOT, 67775)
        self.assertFalse(m.hints(ctx, 1)["battleLocations"][0]["atStop"])

    def test_cache_is_keyed_by_both_file_and_digest(self):
        reader = m.lru_cache(None)(m.verified)
        original = b'{"schema":1}'
        with patch.object(m, "read", return_value=original) as read:
            for _ in range(2):
                self.assertEqual(reader("a", m.sha(original)), {"schema": 1})
            with self.assertRaisesRegex(ValueError, "digest"):
                reader("a", "0" * 64)
            reader("b", m.sha(original))
            self.assertEqual(read.call_count, 3)

    @unittest.skipUnless((m.ROOT / m.directory(m.DEFAULT) / "baseline.json").is_file(), "archived host evidence absent")
    def test_batch_reuses_receipts_without_replaying_roles(self):
        with patch.object(m, "projection", side_effect=AssertionError("unneeded trace")):
            summary = m.precheck([67142, 69174, 68009, 67530, 68023, 67142])
        self.assertEqual(summary["groups"], {"manifest-blocked": 3, "previously-paid": 1, "review-host": 1})
        self.assertGreater(summary["reused"], 0)
        self.assertEqual(summary["unique"], 5)
        self.assertFalse(summary["observedInClient"])
        self.assertEqual(summary["newlyVerified"], 0)
        self.assertEqual(summary["blockers"]["manifest/objective-unknown"], [68009])
        self.assertEqual(summary["rows"][1]["sourceHints"]["battleLocations"][0]["battle"], 192)
        item = summary["rows"][2]["sourceHints"].get("item")
        if item:
            self.assertEqual((item["handoffs"], len(item["unresolved"])), (5, 4))

    def test_supplemental_is_separate_and_validated(self):
        self.assertIsNone(m.supplemental(67142, m.DEFAULT))
        with patch.object(m, "verified", side_effect=FileNotFoundError()):
            self.assertEqual(m.supplemental(68020, m.DEFAULT), {"status": "unavailable"})
        with patch.object(m, "verified", side_effect=ValueError("receipt digest mismatch")):
            with self.assertRaisesRegex(ValueError, "digest"):
                m.supplemental(68020, m.DEFAULT)

    @unittest.skipUnless((m.ROOT / m.directory(m.DEFAULT) / "baseline.json").is_file(), "archived evidence absent")
    def test_dive_never_changes_default_outcome(self):
        report = m.precheck([68020, 68022, 68023, 69183, 69304, 69951])
        self.assertEqual(report["groups"], {"review-host": 6})
        self.assertEqual(report["newlyVerified"], 0)
        for row in report["rows"]:
            alt = row["supplemental"]
            if alt["status"] != "unavailable":
                self.assertEqual(alt["status"], "paid")
                self.assertEqual(alt["optIn"], "OF_DIVE")
                receipt = m.baseline(m.DEFAULT)
                self.assertEqual(alt["sameBuild"], receipt["release"] == alt["release"])
                meta = m.supplemental_index()[row["quest"]]
                batch = m.verified(m.directory(meta["run"]) / "water-batch.json", meta["sha256"])
                self.assertEqual(alt["sameCatalog"], receipt["catalogHash"] == batch["catalogHash"])
                self.assertIsNotNone(row["code"])

    def test_duty_receipt_never_promotes_synthetic_clears(self):
        ref = m.supplemental_index()[67780]
        try:
            data = m.verified(m.directory(ref["run"]) / "duty-steps.json", ref["sha256"])
        except FileNotFoundError:
            self.skipTest("archived duty receipt absent")
        result = m.precheck([x["id"] for x in data["rows"]])
        for row in result["rows"]:
            self.assertEqual(row["route"], "manifest-blocked")
            self.assertEqual(row["supplemental"]["status"], "synthetic-duty-paid")
        for edit in (dict(paid=False), dict(repeatRefused=False), dict(actualDutyClear=True), dict(report=5)):
            rows = [dict(r, review=dict(r["review"], **edit)) for r in data["rows"]]
            with self.assertRaisesRegex(ValueError, "invalid duty result"):
                m.supplemental(67780, m.DEFAULT, reader=lambda *_: dict(data, rows=rows))

    def test_batch_rejects_failed_rows_and_swapped_quests(self):
        ref = m.supplemental_index()[68022]
        path = m.directory(ref["run"]) / "water-batch.json"
        try:
            batch = m.verified(path, ref["sha256"])
        except FileNotFoundError:
            self.skipTest("archived water receipt absent")
        with self.assertRaisesRegex(ValueError, "invalid underwater batch"):
            m.supplemental(68022, m.DEFAULT, reader=lambda *_:
                           dict(batch, totals=dict(batch["totals"], open=1)))
        duplicate = [batch["rows"][0], *batch["rows"][:1], *batch["rows"][2:]]
        with self.assertRaisesRegex(ValueError, "invalid underwater batch"):
            m.supplemental(68022, m.DEFAULT, reader=lambda *_: dict(batch, rows=duplicate))
        altered = [dict(row, additional=[]) if row["id"] == 68022 else row for row in batch["rows"]]
        with self.assertRaisesRegex(ValueError, "wrong dive prerequisite"):
            m.supplemental(68022, m.DEFAULT, reader=lambda *_: dict(batch, rows=altered))

    def test_refuse_paths(self):
        for name in ("../state", "msq-host-../a", "msq-host-" + "a"*32 + "/file"):
            with self.assertRaises(ValueError):
                m.directory(name)

    def test_out_of_scope(self):
        for qid in (0, 66726, 1_000_000, None):
            with self.assertRaises(ValueError):
                m.locate(qid)

    def test_solo_result_cannot_claim_verified_combat(self):
        ref = m.supplemental_index()[67180]
        try:
            data = m.verified(m.directory(ref["run"]) / "chapter-solo.json", ref["sha256"])
        except FileNotFoundError:
            self.skipTest("archived solo receipt absent")
        for qid in (67180, 68085):
            result = m.supplemental(qid, m.DEFAULT)
            self.assertEqual(result["status"], "synthetic-solo-paid")
            self.assertFalse(result["verifiedCombat"])
            self.assertEqual(result["optIn"], "OF_CHAPTER_SOLO")
        for change in (dict(verifiedCombat=True), dict(results=data["results"][:1]), dict(synthetic=False)):
            with self.assertRaisesRegex(ValueError, "invalid chapter solo receipt"):
                m.supplemental(67180, m.DEFAULT, reader=lambda *_: dict(data, **change))

    def test_battle_entry_is_not_the_first_block_by_default(self):
        for q, expected in [(67180, ["before-battle", "battle-prompt"]),
                            (68085, ["battle-prompt", "post-battle-arrival"])]:
            hints = m.locate(q)["sourceHints"]
            self.assertEqual([s["role"] for s in hints["battleStages"]], expected)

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
