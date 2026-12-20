"""Offline source and rejection checks for the single native mural exercise."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_landing as land
import msq_local_minigame as game
import msq_sites as sites


def sample(q=68866):
    ctx = batch.context(batch.ROOT, q)
    ctx.pop("items")
    return ctx


def mural(ctx):
    return game.resolve(ctx, ctx["definition"]["steps"][4], 255, "scene-role")


class LocalMinigameTests(unittest.TestCase):
    def test_mural_requires_instruction_aiming_reply_then_movie(self):
        ctx = sample()
        before = deepcopy(ctx)
        result = mural(ctx)
        self.assertEqual(ctx, before)
        self.assertEqual(result, dict(seq=4, op="interact", block="", sites=[dict(
            kind="eobj", actor=2009877, instance=7927454, territory=817, position=[-820.627, 38.405, -359.466],
            scenes=[8, 9, 10], snipeScene=9, clips=[10], fade=False,
            move=dict(territory=817, pop=7990153, position=[-527.159, 2.566, -38.591], yaw=0.64736534))]))
        ops = sites._script(ctx)
        self.assertIn("瞄準牆上的畫", ops[8][0]["text"])
        self.assertEqual(ops[9][1]["method"], "Snipe")
        self.assertEqual(ops[9][2]["condition"], "not ret#1 == SNIPE_RESULT_SUCCESS")
        self.assertEqual(ops[9][2]["method"], "CancelEventScene")
        self.assertEqual(ops[9][-1]["args"], [])
        self.assertEqual(ops[10][1]["cutsceneIds"], [2006])
        self.assertFalse(batch.unbound_content(ctx, [result]))

    def test_wrong_request_or_detached_step_cannot_open(self):
        ctx = sample()
        step = ctx["definition"]["steps"][4]
        for candidate, following, reason in (
                (deepcopy(step), 255, "scene-role"), (step, 5, "scene-role"),
                (step, 255.0, "scene-role"), (step, 255, "scene-gap"),
                (ctx["definition"]["steps"][3], 255, "scene-role")):
            with self.subTest(following=following, reason=reason):
                self.assertIsNone(game.resolve(ctx, candidate, following, reason))
        self.assertIsNone(game.resolve({}, {}, 255, "scene-role"))

    def test_success_contract_rejects_partial_or_inverted_control_flow(self):
        # Exercise the structural check itself, independently of the source digest.
        original = sites._script(sample())
        self.assertEqual(game._snipe(original), 9)
        for change in ("absent", "second", "different_result", "conditional_start", "no_cancel",
                       "inverted_cancel", "wrong_result", "wrong_skip", "flag", "early_return"):
            with self.subTest(change=change):
                calls = deepcopy(original)
                scene = calls[9]
                if change == "absent":
                    scene.pop(1)
                elif change == "second":
                    calls[8].append(deepcopy(scene[1]))
                elif change == "different_result":
                    scene[1]["id"] = 3
                elif change == "conditional_start":
                    scene[1]["condition"] = "ret#0"
                elif change == "no_cancel":
                    scene.pop(2)
                elif change == "inverted_cancel":
                    scene[2]["condition"] = "ret#1 == SNIPE_RESULT_SUCCESS"
                elif change == "wrong_result":
                    scene[2]["condition"] = "not ret#0 == SNIPE_RESULT_SUCCESS"
                elif change == "wrong_skip":
                    scene[3]["condition"] = scene[2]["condition"]
                elif change == "flag":
                    scene[4]["args"] = [1]
                else:
                    scene.insert(2, deepcopy(scene[-1]))
                with self.assertRaises(ValueError):
                    game._snipe(calls)

    def test_changed_evidence_and_wrong_landings_stay_closed(self):
        source = sample()
        for change in ("dialogue", "listener", "actor", "film", "dispatch", "return", "cancel", "id", "pin"):
            with self.subTest(change=change):
                ctx = deepcopy(source)
                if change == "dialogue":
                    ctx["story"]["text"]["system"][0]["text"] = ""
                elif change == "listener":
                    ctx["story"]["objectives"]["sequences"][-2]["listeners"][0]["role"] = "present"
                elif change == "actor":
                    ctx["definition"]["steps"][4]["targetEobj"][0]["eobjId"] += 1
                elif change == "film":
                    ctx["raw"]["scenes"][10]["steps"][1]["cutsceneIds"] = [99]
                elif change == "dispatch":
                    ctx["dispatch"]["unusedScenes"].pop()
                elif change == "return":
                    ctx["raw"]["scenes"][9]["steps"][-1]["args"] = [1]
                elif change == "cancel":
                    ctx["raw"]["scenes"][9]["steps"].pop(2)
                elif change == "id":
                    ctx["raw"]["defines"]["SNP0"]["value"] = 39
                else:
                    ctx["definition"]["zone"]["popRanges"][0]["levelRow"] += 1
                self.assertIsNone(mural(ctx))
        records = land.review_pops(source)
        point = records[7990153]
        point["pin"] = (*point["pin"][:-1], 0.0)
        with patch.object(land, "review_pops", return_value=records):
            self.assertIsNone(mural(source))
        with patch.object(sites, "make_report", return_value=batch.blocked(255, "site-report-plan")):
            self.assertIsNone(mural(source))

    def test_multiple_snipes_are_not_a_single_success(self):
        ctx = sample(69216)
        calls = sites._script(ctx)
        self.assertEqual([(n, op["args"][0]["define"]) for n, ops in calls.items() for op in ops
                          if op["method"] == "Snipe"], [(11, "SNP0"), (13, "SNP1")])
        with self.assertRaises(ValueError):
            game._snipe(calls)
        self.assertIsNone(game.resolve(ctx, ctx["definition"]["steps"][2], 3, "scene-role"))

    def test_ambiguous_following_actor_and_unverified_coin_remain_blocked(self):
        ctx = sample(68821)
        step = ctx["definition"]["steps"][2]
        self.assertEqual(step["areaRows"][0]["levelType"], 51)
        self.assertEqual(ctx["definition"]["steps"][3]["targetEnpc"][0]["enpcBaseId"], 1029818)
        self.assertEqual([v["speakerKey"] for v in sites._script(ctx)[7] if v["method"] == "Talk"], ["MOSHAMOA"])
        self.assertIsNone(game.resolve(ctx, step, 3, "special-objective"))

        ctx = sample(68828)
        self.assertEqual(ctx["raw"]["defines"]["ITEM0"]["value"], 2002543)
        self.assertEqual([(v["sequence"], v["items"][0]["var"]) for v in ctx["dispatch"]["eventItemVars"]],
                         [(1, "UI8BH"), (2, "UI8BH"), (255, "UI8BH")])
        self.assertEqual(ctx["definition"]["items"]["tradeScenes"], [])
        self.assertIsNone(game.resolve(ctx, ctx["definition"]["steps"][2], 255, "scene-gap"))


if __name__ == "__main__":
    unittest.main()
