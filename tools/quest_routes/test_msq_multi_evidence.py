"""Offline checks for multiple search contacts and a conditional report transfer."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_multi_evidence as evidence
import msq_sites as sites
import msq_steps as steps


def sample(q):
    ctx = batch.context(batch.ROOT, q)
    ctx.pop("items")
    return ctx, [sites.make_offer(ctx), *steps.make_steps(ctx), sites.make_report(ctx)]


def repin(ctx):
    # Exercise the structural proofs even with a freshly reviewed source digest.
    q = ctx["id"]
    digest = evidence.landing._digest([ctx[k] for k in ("raw", "story", "definition", "dispatch")])
    return patch.dict(evidence._ROUTES, {q: (digest, *evidence._ROUTES[q][1:])})


class MultiEvidenceTests(unittest.TestCase):
    def test_full_projection_and_unchanged_neighbours(self):
        plans = {
            69922: ([[0, 1], [3], [5], [9], [15], [24], [35], [47]], [35]),
            69953: ([[0, 1, 2], [7], [13], [17], [19], [21], [28]], [21]),
            69215: ([[0, 1], [3], [6], [9], [10], [14], [16]], [14]),
            69935: ([[0, 1], [2], [7], [13], [19], [25], [30, 31]], [31]),
        }
        for q, (scenes, clips) in plans.items():
            with self.subTest(q=q):
                ctx, stages = sample(q)
                before = deepcopy((ctx, stages))
                out = evidence.bind(ctx, stages)
                self.assertEqual((ctx, stages), before)
                self.assertEqual([s["seq"] for s in out], [*range(len(scenes) - 1), 255])
                self.assertTrue(all(not s["block"] and len(s["sites"]) == 1 for s in out))
                self.assertEqual([s["sites"][0]["scenes"] for s in out], scenes)
                self.assertEqual([n for s in out for n in s["sites"][0]["clips"]], clips)
                for old, new in zip(stages, out, strict=True):
                    if not old["block"] and (q, old["seq"]) != (69935, 255):
                        self.assertEqual(old, new)
                self.assertIs(evidence.bind(ctx, out), out)
                actual = batch.compile_row(batch.context(batch.ROOT, q), batch.providers())
                self.assertEqual(actual["steps"], out)

    def test_real_search_instances_and_wait(self):
        for q, rows in (
            (69922, [(2, "talk", 1038858, 8950153, 958), (5, "interact", 2012083, 8950247, 958),
                     (6, "talk", 1038865, 8950257, 958)]),
            (69953, [(3, "talk", 1040358, 8953421, 963), (4, "talk", 1040359, 8953427, 963)]),
            (69215, [(1, "talk", 1027306, 7790767, 814), (3, "talk", 1031753, 8132746, 814)]),
            (69935, [(1, "talk", 1038872, 8949226, 959), (5, "interact", 2012176, 8949779, 959)]),
        ):
            ctx, stages = sample(q)
            out = evidence.bind(ctx, stages)
            for seq, op, actor, instance, zone in rows:
                site, = out[seq]["sites"]
                self.assertEqual((out[seq]["op"], site["actor"], site["instance"], site["territory"]),
                                 (op, actor, instance, zone))
                self.assertNotEqual(ctx["definition"]["steps"][seq]["areaRows"][0]["levelRow"], instance)
                self.assertNotIn("move", site)
            if q == 69953:
                self.assertEqual((out[5]["op"], out[5]["sites"][0]["eventAction"]), ("wait", 12))
            if q == 69215:
                self.assertTrue(out[3]["sites"][0]["fade"])
                self.assertNotIn("prompt", out[3]["sites"][0])

    def test_same_map_search_requires_report_without_automatic_transfer(self):
        ctx, stages = sample(69922)
        with patch.object(evidence.landing, "review_pops", side_effect=AssertionError("unexpected transfer")):
            out = evidence.bind(ctx, stages)
        self.assertEqual([s["op"] for s in out], ["accept", "talk", "talk", "talk", "talk",
                                                "interact", "talk", "complete"])
        self.assertEqual(out[6]["sites"][0]["clips"], [35])
        self.assertEqual(out[-1], stages[-1])
        self.assertEqual(out[-1]["sites"][0]["instance"], 8950275)
        self.assertTrue(all(s["sites"][0]["territory"] == 958 and "move" not in s["sites"][0] for s in out))
        for seq in (2, 5, 6):
            with self.subTest(seq=seq):
                changed = deepcopy(ctx)
                silent = changed["dispatch"]["noScene"]
                silent.remove(next(row for row in silent if row["sequence"] == seq))
                with repin(changed):
                    self.assertIs(evidence.bind(changed, stages), stages)
        with patch.object(evidence.area, "resolve", return_value=None):
            self.assertIs(evidence.bind(ctx, stages), stages)

    def test_report_movie_reward_and_return(self):
        ctx, stages = sample(69935)
        out = evidence.bind(ctx, stages)
        site, = out[-1]["sites"]
        self.assertEqual((site["actor"], site["instance"], site["rewardScene"], site["fade"]),
                         (1038876, 8949236, 31, False))
        self.assertEqual(site["move"], dict(territory=959, pop=8949267,
                         position=[-386.31, 169.004, 547.539], yaw=1.05750465))
        self.assertTrue(all("move" not in s["sites"][0] for s in out[:-1]))

    def test_wrong_contact_or_partial_result_never_accepted(self):
        ctx, stages = sample(69953)
        valid = evidence.bind(ctx, stages)
        wrong = deepcopy(valid[3])
        wrong["sites"][0]["instance"] = 8953427
        for result in (None, wrong):
            with patch.object(evidence.area, "resolve", return_value=result):
                self.assertIs(evidence.bind(ctx, stages), stages)
        with patch.object(evidence, "_unconditional", side_effect=ValueError):
            self.assertIs(evidence.bind(ctx, stages), stages)
        self.assertEqual([v["seq"] for v in stages if v["block"]], [3, 4])

    def test_scene_changes_rejected_even_after_source_review(self):
        changes = (
            (69922, 5, 0, "method", "LoadMovePosition"),
            (69922, 24, 0, "text", ""),
            (69922, 35, 4, "method", "ContinueEventBGMUntilWarp"),
            (69922, 35, 6, "args", [1]),
            (69953, 19, -1, "args", [True]),
            (69215, 9, 133, "condition", "ret#132 == 2"),
            (69215, 9, 136, "method", "CancelEventScene"),
            (69935, 2, 0, "raw", {"target": 80, "dir": "forward"}),
            (69935, 30, 4, "actor", "player"),
            (69935, 31, 10, "condition", "not ret#8"),
        )
        for q, n, i, key, value in changes:
            with self.subTest(q=q, scene=n, call=i):
                ctx, stages = sample(q)
                ctx["raw"]["scenes"][n]["steps"][i][key] = value
                with repin(ctx):
                    self.assertIs(evidence.bind(ctx, stages), stages)

    def test_missing_marker_or_wrong_successor_preserves_both_gaps(self):
        ctx, stages = sample(69935)
        with patch.object(evidence.landing, "review_pops", return_value={}):
            self.assertIs(evidence.bind(ctx, stages), stages)
        read = batch.read

        def wrong_issuer(root, relative, *args, **kwargs):
            data = read(root, relative, *args, **kwargs)
            if Path(relative).name == "69936.json":
                data = deepcopy(data)
                data["issuer"]["placement"]["territoryId"] = 960
            return data

        with patch.object(batch, "read", side_effect=wrong_issuer):
            self.assertIs(evidence.bind(ctx, stages), stages)

    def test_changed_evidence_or_intervening_step_is_not_rewritten(self):
        ctx, stages = sample(69215)
        stale = deepcopy(stages)
        stale[2]["sites"][0]["scenes"] = [8]
        self.assertIs(evidence.bind(ctx, stale), stale)
        ctx["story"]["objectives"]["todos"][2]["qty"] = 2
        self.assertIs(evidence.bind(ctx, stages), stages)
        with repin(ctx):
            self.assertIs(evidence.bind(ctx, stages), stages)
        for q in (68561, 68607, 69216, 69971):
            self.assertIs(evidence.bind({"id": q}, stages), stages)


if __name__ == "__main__":
    unittest.main()
