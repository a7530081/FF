"""Offline tests of the reviewed arrival routes without changing the production adapters."""
from copy import deepcopy
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_arrival_followups as follow
import msq_batch as batch
import msq_sites as sites
import msq_steps as steps


def sample(q):
    ctx = batch.context(batch.ROOT, q)
    ctx.pop("items")
    return ctx, [sites.make_offer(ctx), *steps.make_steps(ctx), sites.make_report(ctx)]


def projected(q):
    # Only the temporary adapter uses the proposed two entry points. Existing
    # make_steps must still produce its real unmodified blocked stages.
    start, middle, pay = batch.providers()
    proxy = SimpleNamespace(**vars(middle))
    proxy.recover_single = follow.bind
    proxy.msq_delivery = SimpleNamespace(resolve=follow.delivery)
    return batch.compile_row(batch.context(batch.ROOT, q), (start, proxy, pay))["steps"]


def repin(ctx):
    # A fresh source review alone cannot make a changed native contract valid.
    digest = follow.landing._digest([ctx[k] for k in ("raw", "story", "definition", "dispatch")])
    return patch.dict(follow._SOURCES, {ctx["id"]: digest})


class ArrivalFollowupTests(unittest.TestCase):
    def test_steward_prelude_and_both_native_movie_replies(self):
        ctx, original = sample(67877)
        before = deepcopy((ctx, original))
        out = follow.bind(ctx, original)
        self.assertEqual(before, (ctx, original))
        self.assertEqual([v["op"] for v in out], ["accept", "talk", "arrival", "complete"])
        self.assertEqual(out, projected(67877))
        self.assertEqual([v["sites"][0]["scenes"] for v in out], [[0, 1], [2, 3], [5], [6]])
        self.assertEqual([v["sites"][0]["clips"] for v in out], [[], [3], [5], []])
        self.assertEqual([(v["sites"][0]["actor"], v["sites"][0]["instance"], v["sites"][0]["territory"])
                          for v in out], [(1015596, 6212252, 419), (1017719, 6432902, 419),
                                         (5020000, 6433928, 433), (1017721, 6432926, 433)])
        self.assertTrue(all("move" not in v["sites"][0] for v in out))
        self.assertIs(follow.bind(ctx, out), out)

    def test_shelf_then_one_book_then_conditional_dialogue(self):
        ctx, original = sample(68838)
        before = deepcopy((ctx, original))
        out = follow.bind(ctx, original)
        self.assertEqual(before, (ctx, original))
        self.assertEqual([v["op"] for v in out], ["accept", "arrival", "talk", "interact", "deliver", "complete"])
        self.assertEqual(out, projected(68838))
        self.assertEqual([v["sites"][0]["scenes"] for v in out], [[0, 1], [2], [3], [9], [18, 19], [23]])
        self.assertEqual([v["sites"][0]["territory"] for v in out], [819, 844, 819, 819, 819, 819])
        self.assertEqual(out[1]["sites"][0]["clips"], [2])
        self.assertEqual(out[3], original[3])
        self.assertEqual(out[3]["sites"][0]["instance"], 7926353)
        self.assertEqual(out[4], follow.delivery(ctx, ctx["definition"]["steps"][4], 255))
        site, = out[4]["sites"]
        self.assertEqual((site["actor"], site["instance"], site["eventItem"], site["fade"], site["clips"]),
                         (1027226, 7788917, 2002530, True, []))
        self.assertTrue(all("move" not in v["sites"][0] for v in out))
        self.assertIsNone(follow.delivery(ctx, ctx["definition"]["steps"][4], 5))

    def test_missing_arrival_or_mismatched_neighbour_never_partially_binds(self):
        for q in (67877, 68838):
            with self.subTest(q=q):
                ctx, original = sample(q)
                with patch.object(follow.arrival, "resolve", return_value=None):
                    self.assertIs(follow.bind(ctx, original), original)
                self.assertEqual(sum(bool(v["block"]) for v in original), 2)
                original[-1]["sites"][0]["instance"] += 1
                self.assertIs(follow.bind(ctx, original), original)

    def test_reject_ambiguous_intro_film_or_territory(self):
        for n, i, key, value in ((2, 4, "speakerKey", "HOUSEFORTEMPSKNIGHT02242"),
                                (3, 3, "cutsceneIds", [1253]), (3, -1, "args", [True]),
                                (5, 2, "args", [{"define": "CUT_SCENE_N_03"}]), (5, -1, "args", [1])):
            with self.subTest(scene=n, op=i):
                ctx, original = sample(67877)
                ctx["raw"]["scenes"][n]["steps"][i][key] = value
                with repin(ctx):
                    self.assertIs(follow.bind(ctx, original), original)

    def test_reject_wrong_book_extra_count_cancel_or_unverified_tail(self):
        for n, i, key, value in ((9, 0, "text", ""), (11, 0, "text", "duplicate"),
                                (18, 9, "args", [follow.trade._MODE, None, None, 2]),
                                (18, 17, "condition", "ret#12 == 0"), (18, 18, "args", [{"result": 12}]),
                                (19, 0, "method", "LoadMovePosition"), (19, -1, "args", [1])):
            with self.subTest(scene=n, op=i):
                ctx, original = sample(68838)
                ctx["raw"]["scenes"][n]["steps"][i][key] = value
                with repin(ctx):
                    self.assertIsNone(follow.delivery(ctx, ctx["definition"]["steps"][4], 255))
                    self.assertIs(follow.bind(ctx, original), original)

    def test_unconditional_second_scene_and_wrong_item_are_refused(self):
        ctx, original = sample(68838)
        step = ctx["definition"]["steps"][4]
        entry = next(v for v in ctx["dispatch"]["interactions"] if v["headScene"] == 18)
        for v in (entry, step["interactions"][0]):
            v["playPlan"][1]["when"]["value"] = 0
        with repin(ctx):
            self.assertIsNone(follow.delivery(ctx, step, 255))
            self.assertIs(follow.bind(ctx, original), original)
        ctx, original = sample(68838)
        ctx["definition"]["steps"][3]["todos"][0]["textMacros"][1]["id"] += 1
        self.assertIs(follow.bind(ctx, original), original)
        with repin(ctx):
            self.assertIs(follow.bind(ctx, original), original)

    def test_medicine_use_is_not_talk_or_trade(self):
        ctx, original = sample(69211)
        self.assertEqual(ctx["definition"]["steps"][4]["todos"][0]["qty"], 3)
        self.assertIs(follow.bind(ctx, original), original)
        self.assertIsNone(follow.delivery(ctx, ctx["definition"]["steps"][4], 255))


if __name__ == "__main__":
    unittest.main()
