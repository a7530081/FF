"""Focused offline checks for the three reviewed TC sequence corrections."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
from msq_sequence_film import bind_sequence


CASES = {
    70901: (4, [[0, 1], [7], [14], [24], [34, 35], [44]], [35], (1186, 11859478)),
    70906: (2, [[0, 1, 2], [8], [15, 16], [22]], [8, 16], (1186, 12084590)),
    70786: (1, [[0, 1], [3, 4], [11], [19], [25, 26], [32, 33]], [4, 26, 33], (1207, 11041791)),
}


def sample(q):
    sites, steps, _ = batch.providers()
    ctx = batch.context(batch.ROOT, q)
    ctx.pop("items")
    return ctx, [sites.make_offer(ctx), *steps.make_steps(ctx), sites.make_report(ctx)]


class SequenceFilm(unittest.TestCase):
    def test_whole_route_without_mutation(self):
        for q, (index, order, clips, landing) in CASES.items():
            with self.subTest(quest=q):
                ctx, stages = sample(q)
                initial = deepcopy((ctx, stages))
                result = bind_sequence(ctx, stages, index)
                self.assertEqual(batch.providers()[1].recover_single(ctx, stages), result)
                self.assertEqual(initial, (ctx, stages))
                self.assertEqual([v["sites"][0]["scenes"] for v in result], order)
                self.assertEqual([n for v in result for n in v["sites"][0]["clips"]], clips)
                self.assertFalse(batch.unbound_content(ctx, result))
                self.assertEqual([v["seq"] for v in result if "move" in v["sites"][0]], [len(order)-2])
                move = result[-2]["sites"][0]["move"]
                self.assertEqual((move["territory"], move["pop"]), landing)
                self.assertEqual(move["position"], ctx["definition"]["zone"]["popRanges"][0]["position"])
                script = Counter(h["scene"] for h in ctx["raw"]["scenes"])
                for step, stage in zip(ctx["definition"]["steps"], result, strict=True):
                    batch.validate_stage(step, stage, script)
                if q == 70906:
                    self.assertEqual(result[-1]["sites"][0]["territory"], 1192)
                self.assertIsNone(bind_sequence(ctx, stages, index+1))
                self.assertIsNone(bind_sequence(ctx, result, index))

    def test_evidence_changes_close_the_route(self):
        for q, (index, order, _, _) in CASES.items():
            base = sample(q)
            for change in ("hook", "actor", "prior", "counter", "mixed", "reply", "film", "target", "landing"):
                with self.subTest(quest=q, change=change):
                    ctx, stages = deepcopy(base)
                    raw = ctx["raw"]
                    step = ctx["definition"]["steps"][index]
                    first, last = order[index]
                    if change == "hook":
                        raw["hooks"]["IsAnnounce"]["steps"].clear()
                    elif change == "actor":
                        step["interactions"][0]["actorId"] += 1
                    elif change == "prior":
                        stages[index-1]["sites"][0]["scenes"].pop()
                    elif change == "counter":
                        step["counters"][0]["max"] += 1
                    elif change == "mixed":
                        step["tradeItems"] = [1]
                    elif change == "reply":
                        raw["scenes"][first]["steps"][-1]["args"] = [1]
                    elif change == "film":
                        next(v for v in raw["scenes"][last]["steps"] if v["kind"] == "cutscene")["cutsceneIds"] = [0]
                    elif change == "target":
                        ctx["story"]["objectives"]["todos"][index-1]["levelDetails"][0]["levelId"] += 1
                    else:
                        ctx["definition"]["zone"]["popRanges"][0]["levelRow"] += 1
                    self.assertIsNone(bind_sequence(ctx, stages, index))

    def test_special_cases_are_not_bypassed(self):
        for q, change in ((70901, "pinned"), (70901, "credit"), (70901, "notice"), (70901, "hint"),
                          (70901, "clip-row"), (70906, "move"), (70906, "reused"),
                          (70906, "choice"), (70906, "binding"), (70786, "second"), (70786, "reward")):
            with self.subTest(quest=q, change=change):
                ctx, stages = sample(q)
                handlers = ctx["raw"]["scenes"]
                if change == "pinned":
                    ctx["definition"]["steps"][3]["interactions"][-1]["pinned"] = True
                elif change == "credit":
                    next(v for v in ctx["dispatch"]["interactions"] if v["headScene"] == 34)["completesStep"] = True
                elif change == "notice":
                    handlers[34]["steps"].pop(1)
                elif change == "hint":
                    ctx["definition"]["steps"][3]["unpinnedAmbient"][-1]["candidateScenes"] = []
                elif change == "clip-row":
                    owner = next(v for v in ctx["dispatch"]["interactions"] if v["headScene"] == 35)
                    owner["scenes"][0]["cutscenes"][0]["id"] += 1
                elif change == "reused":
                    ctx["definition"]["steps"][2]["interactions"][1]["scenes"].append(16)
                elif change == "move":
                    handlers[15]["steps"][85]["args"] = [{"param": 1}]
                elif change == "choice":
                    next(v for v in handlers[2]["steps"] if v["method"] == "Menu")["args"].pop()
                elif change == "binding":
                    ctx["raw"]["defines"]["BIND_ACTOR_08"]["value"] += 1
                elif change == "second":
                    ctx["definition"]["steps"][4]["interactions"][0]["pinned"] = False
                else:
                    stages[-1]["sites"][0]["scenes"].pop()
                self.assertIsNone(bind_sequence(ctx, stages, CASES[q][0]))

    def test_no_recovery_for_unverified_accept_move_or_missing_hook(self):
        for q, index in ((70285, 2), (69180, 1)):
            with self.subTest(quest=q):
                ctx, stages = sample(q)
                self.assertIsNone(bind_sequence(ctx, stages, index))


if __name__ == "__main__":
    unittest.main()
