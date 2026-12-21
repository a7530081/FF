"""Source-level tests for the counted conversations. No host or game process."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_quantity_proof as proof
import msq_sites as sites
import msq_steps as steps


def fixture(qid):
    ctx = batch.context(batch.ROOT, qid)
    return ctx, [sites.make_offer(ctx), *steps.make_steps(ctx), sites.make_report(ctx)]


class QuantityProof(unittest.TestCase):
    def test_source_to_final_catalog_preserves_player_rewards(self):
        for qid, counter, flags, scene_ids, movie_ids in (
            (68035, "UI8AL", [None] * 4, [20, 22, 24, 26], [11, 32]),
            (68059, "UI8AH", ["UI8BL", "UI8AL", "UI8BH"], [10, 12, 13], [6, 23]),
        ):
            with self.subTest(quest=qid):
                ctx, original = fixture(qid)
                snapshot = deepcopy((ctx, original))
                built = proof.bind(ctx, original)
                self.assertEqual((ctx, original), snapshot)
                self.assertEqual([stage["op"] for stage in built], ["accept", "talk", "talk", "complete"])
                self.assertEqual(built[2]["counter"], counter)
                self.assertEqual([s.get("flag") for s in built[2]["sites"]], flags)
                self.assertEqual([s["scenes"] for s in built[2]["sites"]], [[n] for n in scene_ids])
                self.assertEqual([n for v in built for t in v["sites"] for n in t["clips"]], movie_ids)
                self.assertEqual(built[-1]["sites"][0]["actor"], ctx["story"]["target"]["id"])
                adapters = batch.providers()
                binders = tuple(v for v in steps.REVIEWED_BINDERS if v is not proof.bind)
                with patch.object(steps, "REVIEWED_BINDERS", (*binders, proof.bind)):
                    entry = batch.compile_row(ctx, adapters)
                self.assertEqual(entry["steps"], built)
                self.assertEqual(entry["rewards"], adapters[2].make_rewards(ctx))
                self.assertFalse(batch.unbound_content(ctx, built))
                self.assertTrue(all("move" not in s for v in built for s in v["sites"]))

    def test_decline_unsupported_rows_wrong_profile_or_stale_count(self):
        ctx, original = fixture(68035)
        self.assertIsNone(proof.bind(dict(ctx, id=68059), original))
        self.assertIsNone(proof.bind(dict(ctx, lane="sb-1"), original))
        self.assertIsNone(proof.bind(dict(ctx, id=67150), original))
        original[2]["block"] = "special-objective"
        self.assertIsNone(proof.bind(ctx, original))
        ctx, original = fixture(68059)
        ctx["definition"]["steps"][2]["todos"][0]["qty"] = 2
        self.assertIsNone(proof.bind(ctx, original))

    def test_independent_guard_and_repeat_checks(self):
        ctx, original = fixture(68059)
        step = ctx["definition"]["steps"][2]
        before = deepcopy(step)
        group = proof._PROOFS[68059][-1]
        handlers = sites._script(ctx)
        hook = ctx["raw"]["hooks"]["IsAnnounce"]["steps"]
        condition = next(v for v in hook if "1 <= p1:GetQuestUI8BH" in v.get("condition", ""))
        condition["condition"] = condition["condition"].replace("UI8BH", "UI8AL")
        with self.assertRaises(ValueError):
            proof._contacts(ctx, step, group, handlers)
        self.assertEqual(step, before)
        self.assertIsNone(proof.bind(ctx, original))
        ctx, _ = fixture(68035)
        handlers = sites._script(ctx)
        handlers[33] = deepcopy(handlers[34])
        with self.assertRaises(ValueError):
            proof._contacts(ctx, ctx["definition"]["steps"][2], proof._PROOFS[68035][-1], handlers)

    def test_ambiguous_ownership_rejected_without_dismissing_a_real_interaction(self):
        for qid in (68035, 68059):
            ctx, _ = fixture(qid)
            step = ctx["definition"]["steps"][2]
            step["interactions"][-1]["pinned"] = True
            with self.assertRaises(ValueError):
                proof._report(ctx, step, sites._script(ctx))
            step["interactions"][-1]["pinned"] = False
            ctx["dispatch"]["e28"]["crossCheck"]["violations"].clear()
            with self.assertRaises(ValueError):
                proof._report(ctx, step, sites._script(ctx))

    def test_injured_targets_wait_and_return(self):
        ctx, original = fixture(70428)
        plan = proof.bind(ctx, original)
        self.assertEqual([s["op"] for s in plan], ["accept", "talk", "wait", "talk", "complete"])
        self.assertEqual(plan[1]["counter"], "UI8AL")
        self.assertEqual([v["scenes"] for v in plan[1]["sites"]], [[9], [11], [13]])
        site, = plan[2]["sites"]
        self.assertEqual((site["actor"], site["instance"], site["territory"], site["eventAction"], site["scenes"]),
                         (2013636, 10284581, 1187, 12, [24]))
        self.assertEqual(plan[3]["sites"][0]["clips"], [37])
        self.assertEqual(plan[4]["sites"][0]["scenes"], [43])
        self.assertFalse(any("move" in v for s in plan for v in s["sites"]))
        binders = tuple(v for v in steps.REVIEWED_BINDERS if v is not proof.bind)
        with patch.object(steps, "REVIEWED_BINDERS", (*binders, proof.bind)):
            self.assertEqual(batch.compile_row(ctx, batch.providers())["steps"], plan)
        ctx["raw"]["defines"]["EOBJECT0"]["value"] = 2013644
        self.assertIsNone(proof.bind(ctx, original))

    def test_wait_text_macro_is_not_a_placement(self):
        exd = batch.ROOT.parent / "素材提取/named_tables/exd"
        if not (exd / "EObjName.exh").is_file():
            self.skipTest("optional local TC sheets not present")
        sys.path.insert(0, str(batch.ROOT / "tools/job_audit"))
        try:
            from local_excel import read_sheet
        finally:
            sys.path.pop(0)
        ids = {2013636, 2013644}
        objects = read_sheet(exd, "EObj", row_ids=ids).rows
        names = read_sheet(exd, "EObjName", row_ids=ids).rows
        self.assertEqual({q: objects[q]["Column0"] for q in ids}, {2013636: 70428, 2013644: 70408})
        self.assertEqual(names[2013636]["Column0"], names[2013644]["Column0"])

    def test_changed_clip_or_ambient_evidence_refused(self):
        ctx, _ = fixture(68059)
        handlers = sites._script(ctx)
        handlers[21] = deepcopy(handlers[20])
        with self.assertRaises(ValueError):
            proof._report(ctx, ctx["definition"]["steps"][2], handlers)
        ctx, _ = fixture(68035)
        handlers = sites._script(ctx)
        next(v for v in handlers[32] if v["method"] == "PlayCutScene")["cutsceneIds"] = [1432]
        with self.assertRaises(ValueError):
            proof._report(ctx, ctx["definition"]["steps"][2], handlers)


if __name__ == "__main__":
    unittest.main()
