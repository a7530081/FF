"""Read only the TC rows touched by the interview resolver. No host or client."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from msq_batch import ROOT, compile_row, context, providers
from msq_target_flags import resolve


CASES = {
    67770: (1, "objective-quantity", 397, "UI8AH", [
        (1011231, 5787359, 10, "UI8BL"), (1011236, 5787491, 12, "UI8AL"),
        (1016568, 6184577, 14, "UI8BH")]),
    70067: (2, "objective-quantity", 957, "UI8AL", [
        (1037631, 8865405, 4, None), (1039606, 9160582, 6, None)]),
    68087: (4, "objective-count", 621, "", [
        (1021701, 6870603, 27, "UI8BL"), (1021702, 6870604, 37, "UI8AL"),
        (1021703, 6870610, 39, "UI8BH")]),
    68029: (2, "special-objective", 614, "UI8AH", [
        (1020015, 6782231, 6, "UI8CH"), (1019263, 6829276, 8, "UI8AL"),
        (1022719, 7021035, 10, "UI8BH"), (1019259, 6829259, 12, "UI8BL")]),
}


def source(q):
    ctx = context(ROOT, q)
    step, later = ctx["definition"]["steps"][-2:]
    return ctx, step, later["seq"], CASES[q][1]


class InterviewEvidence(unittest.TestCase):
    def test_complete_compiled_routes_preserve_the_verified_stage(self):
        adapters = providers()
        for q in CASES:
            with self.subTest(q=q):
                args = source(q)
                row = compile_row(args[0], adapters)
                self.assertEqual(row["steps"][-2], resolve(*args))
                self.assertFalse(any(v["block"] for v in row["steps"]))
                self.assertFalse(row["rewards"]["block"])
                self.assertEqual((row["steps"][0]["op"], row["steps"][-1]["op"]), ("accept", "complete"))

    def test_only_first_speech_at_each_exact_instance(self):
        for q, (seq, _, zone, counter, expected) in CASES.items():
            with self.subTest(q=q):
                args = source(q)
                result = resolve(*args)
                self.assertIsNotNone(result)
                self.assertEqual((result["seq"], result["op"], result["block"], result["counter"]),
                                 (seq, "talk", "", counter))
                sites = result["sites"]
                self.assertEqual([(s["actor"], s["instance"], s["scenes"], s.get("flag")) for s in sites],
                                 [(a, i, [n], f) for a, i, n, f in expected])
                self.assertTrue(all(s["territory"] == zone and s["kind"] == "npc" and
                                    not s["clips"] and not s["fade"] for s in sites))
                self.assertTrue(all(("flag" in s) == (q != 70067) for s in sites))
                self.assertFalse(set(s["instance"] for s in sites) &
                                 {a["levelRow"] for a in args[1]["areaRows"]})

    def test_actor_specific_checks_cannot_be_swapped_or_ignored(self):
        for q in CASES:
            for bad in ("announce", "accept", "todo", "actor", "layout", "listener", "trigger",
                        "scene", "repeat", "reply", "reason", "next", "item", "battle", "event"):
                with self.subTest(q=q, bad=bad):
                    ctx, step, following, reason = source(q)
                    raw = ctx["raw"]
                    first = CASES[q][-1][0][2]
                    actor = CASES[q][-1][0][0]
                    binding = next(x for x in step["interactions"] if x["actorId"] == actor)
                    if bad in ("announce", "accept"):
                        hook = "IsAnnounce" if bad == "announce" else "IsAcceptEvent"
                        test = f"== SEQ_{step['seq']} and p3 == {binding['actorDefine']}"
                        call = next(v for v in raw["hooks"][hook]["steps"] if test in v.get("condition", ""))
                        if bad == "announce":
                            call["condition"] = call["condition"].replace("UI8", "UI8F")
                        else:
                            call["args"] = [False]
                    elif bad == "todo":
                        test = f"p2 == {step['todos'][0]['index']}"
                        call = next(v for v in raw["hooks"]["GetTodoArgs"]["steps"]
                                    if v.get("condition", "").endswith(test))
                        call["args"][1] += 1
                    elif bad == "actor":
                        step["targetEnpc"][0]["enpcBaseId"] += 1
                    elif bad == "layout":
                        step["targetEnpc"][0]["npcTable"]["instanceId"] += 1
                    elif bad == "listener":
                        raw["defines"][binding["actorDefine"]]["value"] += 1
                    elif bad == "trigger":
                        binding["trigger"] = "interact-eobj"
                    elif bad == "scene":
                        a, b = raw["scenes"][first:first+2]
                        a["steps"], b["steps"] = b["steps"], a["steps"]
                    elif bad == "repeat":
                        next(a for a in raw["scenes"][first+1]["steps"] if a["kind"] == "talk")["text"] = "?"
                    elif bad == "reply":
                        raw["scenes"][first]["steps"][-1]["args"] = [1]
                    elif bad == "reason":
                        reason = "scene-choice"
                    elif bad == "next":
                        following = step["seq"]+1
                    elif bad == "item":
                        binding["tradeItems"] = [1]
                    elif bad == "battle":
                        step["questBattleId"] = 1
                    elif bad == "event":
                        step["eventActionId"] = 35
                    self.assertIsNone(resolve(ctx, step, following, reason))

    def test_chigusa_wrong_and_other_answers_must_cancel_locally(self):
        for index, field, value in ((6, "id", 7), (12, "condition", "ret#6 == 1"),
                                    (32, "method", "Wait"), (33, "condition", "ret#6 == 2"),
                                    (33, "method", "return"), (34, "args", [2])):
            with self.subTest(index=index, field=field):
                args = source(68029)
                args[0]["raw"]["scenes"][10]["steps"][index][field] = value
                self.assertIsNone(resolve(*args))

    def test_independent_todos_area_bounds_and_later_witnesses(self):
        args = source(68087)
        args[1]["counters"][2]["var"] = "UI8BL"
        self.assertIsNone(resolve(*args))
        args = source(68029)
        args[1]["areaRows"][2]["radius"] = 1
        self.assertIsNone(resolve(*args))
        args = source(67770)
        args[0]["definition"]["steps"][-1]["interactions"][1]["headScene"] += 1
        self.assertIsNone(resolve(*args))
        args = source(70067)
        args[0]["raw"]["scenes"][6]["steps"][-2]["condition"] = "true"
        self.assertIsNone(resolve(*args))

    def test_keep_conflicting_scenes_and_other_action_types_closed(self):
        args = source(67770)
        prior = args[0]["definition"]["steps"][0]
        next(v for v in prior["interactions"] if v["headScene"] == 12)["pinned"] = True
        self.assertIsNone(resolve(*args))
        args = source(68029)
        args[0]["story"]["questParams"].append(dict(instruction="EVENTACTION0", value=35))
        self.assertIsNone(resolve(*args))
        args = source(70067)
        args[0]["raw"]["scenes"][4]["steps"][13]["condition"] = "ret#7 == 3"
        self.assertIsNone(resolve(*args))
        args = source(68087)
        args[0]["raw"]["scenes"][39]["steps"][-1]["args"] = [1]
        self.assertIsNone(resolve(*args))


if __name__ == "__main__":
    unittest.main()
