"""Focused offline checks for reviewed TC sequence corrections."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
from msq_sequence_film import bind_remaining, bind_sequence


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


class SequenceContacts(unittest.TestCase):
    routes = {
        68050: (1, [[0, 1], [4], [10], [16]], [(1, 6997740)]),
        68720: (1, [[0, 1], [2, 3], [8]], [(1, 7733734)]),
        69180: (1, [[0, 1], [2], [3], [5], [8, 9]], []),
        69951: (2, [[0, 1], [5], [8], [10], [12, 13], [18]], [(1, 8952282), (4, 8952295)]),
    }

    def test_complete_sequence(self):
        for q, (index, order, moves) in self.routes.items():
            with self.subTest(quest=q):
                ctx, stages = sample(q)
                before = deepcopy((ctx, stages))
                out = bind_sequence(ctx, stages, index)
                self.assertEqual((ctx, stages), before)
                self.assertIsNotNone(out)
                self.assertFalse(batch.unbound_content(ctx, out))
                compiled = batch.compile_row(batch.context(batch.ROOT, q), batch.providers())
                self.assertEqual(compiled["steps"], out)
                self.assertFalse(compiled["rewards"]["block"])
                sites = [stage["sites"][0] for stage in out]
                self.assertEqual([site["scenes"] for site in sites], order)
                self.assertEqual([(j, site["move"]["pop"]) for j, site in enumerate(sites) if "move" in site], moves)
                self.assertEqual(sites[-1].get("rewardScene"), 9 if q == 69180 else None)
                if q == 69951:
                    self.assertEqual([sites[j]["instance"] for j in (1, 2, 3)], [8952277, 8952283, 8952284])
                    self.assertEqual([n for site in sites for n in site["clips"]], [5, 13])
                self.assertIsNone(bind_sequence(ctx, out, index))
                self.assertIsNone(bind_sequence(ctx, stages, index + 1))

    def test_disputed_sources_are_rejected(self):
        for q, (i, order, moves) in self.routes.items():
            base = sample(q)
            for case in ("target", "reply", "plan", "hooks", "report", "listener", "pinned", "transition"):
                with self.subTest(quest=q, issue=case):
                    ctx, stages = deepcopy(base)
                    step = ctx["definition"]["steps"][i]
                    if case == "target":
                        step["targetEnpc"][0]["levelRow"] += 1
                    elif case == "reply":
                        ctx["raw"]["scenes"][order[i][-1]]["steps"][-1]["args"] = [True]
                    elif case == "plan":
                        step["interactions"][0]["playPlan"].clear()
                    elif case == "hooks":
                        ctx["raw"]["hooks"]["IsAnnounce"]["steps"].clear()
                    elif case == "report":
                        stages[-1]["sites"][0]["scenes"].clear()
                    elif case == "listener":
                        next(v for v in ctx["story"]["objectives"]["sequences"] if v["seq"] == i)["listeners"].clear()
                    elif case == "pinned":
                        n = {68050: 4, 68720: 3, 69180: 2, 69951: 13}[q]
                        next(v for s in ctx["definition"]["steps"] for v in s["interactions"]
                             if v["headScene"] == n)["pinned"] = True
                    elif moves:
                        ctx["definition"]["zone"]["popRanges"][-1]["levelRow"] += 1
                    else:
                        ctx["raw"]["scenes"][8]["steps"].clear()
                    self.assertIsNone(bind_sequence(ctx, stages, i))

    def test_unresolved_acceptance_transport_and_snipe(self):
        for q, index in ((70285, 2), (69936, 5), (68828, 2)):
            with self.subTest(quest=q):
                ctx, stages = sample(q)
                self.assertIsNone(bind_sequence(ctx, stages, index))


class RemainingFilms(unittest.TestCase):
    routes = {
        67171: ([[0, 1], [2, 3, 4]], [3], []),
        68501: ([[0, 1], [3, 4], [6], [12, 13]], [4, 13], [(1, 7074648), (255, 7074650)]),
        68608: ([[0, 1], [8, 9, 10], [19, 20], [24]], [9, 20], [(1, 7244810)]),
        70453: ([[0, 1], [3], [7, 8], [13]], [8], [(2, 10439793)]),
    }

    def test_compiled_routes_and_receipts(self):
        providers = batch.providers()
        for q, (order, clips, moves) in self.routes.items():
            with self.subTest(quest=q):
                c, stages = sample(q)
                before = deepcopy((c, stages))
                self.assertEqual(batch.unbound_content(c, stages), "unbound-clip")
                result = bind_remaining(c, stages)
                self.assertEqual(before, (c, stages))
                compiled = batch.compile_row(batch.context(batch.ROOT, q), providers)
                self.assertFalse(compiled["rewards"]["block"])
                self.assertEqual(compiled["steps"], result)
                self.assertFalse(batch.unbound_content(c, result))
                self.assertIsNone(bind_remaining(c, result))
                sites = [step["sites"][0] for step in result]
                self.assertEqual([v["scenes"] for v in sites], order)
                self.assertEqual([n for v in sites for n in v["clips"]], clips)
                self.assertEqual([(v["seq"], v["sites"][0]["move"]["pop"]) for v in result
                                  if "move" in v["sites"][0]], moves)
                self.assertEqual(sites[-1].get("rewardScene"), {67171: 4, 68501: 13}.get(q))
                self.assertEqual(sites[-1].get("prompt"), "normal" if q == 68501 else None)

    def test_changed_evidence_fails_closed(self):
        for q in self.routes:
            base = sample(q)
            for change in ("blocked", "site", "hook", "report", "clip", "reply", "role"):
                with self.subTest(quest=q, change=change):
                    c, stages = deepcopy(base)
                    raw = c["raw"]
                    n, = batch.movie_scenes(c) - {n for st in stages for n in st["sites"][0]["clips"]}
                    if change == "blocked":
                        stages[-1]["block"] = "item"
                    elif change == "site":
                        stages[1]["sites"][0]["actor"] += 1
                    elif change == "hook":
                        raw["hooks"]["IsAcceptEvent"]["steps"].clear()
                    elif change == "report":
                        c["definition"]["steps"][-1]["interactions"][0]["completesStep"] = False
                    elif change == "clip":
                        c["story"]["cutscenes"][0]["cutsceneId"] += 1
                    elif change == "reply":
                        raw["scenes"][n]["steps"][-1]["args"] = [1]
                    elif q == 67171:
                        c["dispatch"]["unusedScenes"].remove(n)
                    else:
                        next(v for st in c["definition"]["steps"] for v in st["interactions"]
                             if v["headScene"] == n)["pinned"] = True
                    self.assertIsNone(bind_remaining(c, stages))

    def test_no_gate_or_transition_can_be_dropped(self):
        for q, n, method in ((67171, 2, "Talk"), (68501, 12, "CancelEventScene"),
                             (68608, 19, "Talk"), (68608, 23, "YesNo"), (70453, 8, "ContinueEventBGMUntilWarp")):
            with self.subTest(quest=q, scene=n):
                c, stages = sample(q)
                ops = c["raw"]["scenes"][n]["steps"]
                ops.remove(next(v for v in ops if v["method"] == method))
                self.assertIsNone(bind_remaining(c, stages))

    def test_unverified_transitions_and_other_handlers_stay_open(self):
        for q in (67172, 68020, 69302, 70064):
            with self.subTest(quest=q):
                c, stages = sample(q)
                self.assertIsNone(bind_remaining(c, stages))


if __name__ == "__main__":
    unittest.main()
