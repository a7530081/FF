"""Offline TC scene checks, including evidence changes that must close the route."""

from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
from msq_scene_contact import resolve


CASES = {
    67194: (1, 1012419, 5864038, 478, [4], [4], False),
    67197: (2, 1012380, 5853388, 418, [7], [], True),
    67693: (2, 1011935, 5810995, 398, [5], [], True),
    69597: (3, 1036351, 8659260, 402, [18, 19], [19], False),
}


def sample(q):
    ctx = batch.context(batch.ROOT, q)
    return ctx, ctx["definition"]["steps"][-2], "scene-unbound" if ctx["dispatch"] else "scene-index"


class SceneContact(unittest.TestCase):
    def test_solo_before_report(self):
        ctx, step, reason = sample(67693)
        stages = batch.compile_row(ctx, batch.providers())["steps"]
        self.assertEqual([s["op"] for s in stages], ["accept", "talk", "talk", "complete"])
        self.assertEqual([s["sites"][0]["scenes"] for s in stages], [[0, 1], [3], [5], [6]])
        self.assertEqual(stages[2], resolve(ctx, step, 255, reason))
        self.assertFalse(batch.unbound_content(ctx, stages))

    def test_solo_needs_both_appearances_and_a_unique_slot(self):
        ctx, step, reason = sample(67693)
        raw, definition, story = ctx["raw"], ctx["definition"], ctx["story"]
        groups, hooks, scenes = story["objectives"]["sequences"], raw["hooks"], raw["scenes"]
        binding, = step["interactions"]
        line = next(v for v in scenes[8]["steps"] if v["kind"] == "talk")
        local = next(v for v in scenes[5]["steps"] if v["kind"] == "talk" and v["actor"] != "target")
        joined = next(v for v in definition["steps"][1]["scenes"] if v["scene"] == 5)
        npc = next(v for v in story["scriptActors"] if v["id"] == 1011935)
        for obj, key, bad in (
            (binding, "candidateScenes", binding["candidateScenes"][:1]),
            (binding["candidateScenes"][0], "assignedHere", True),
            (step["targetEnpc"][0], "levelRow", 1), (step["todos"][0], "index", 0),
            (groups[2]["listeners"][0], "role", "present"),
            (groups[-1]["listeners"][-1], "id", 1015982),
            (hooks["IsAcceptEvent"]["steps"][-3], "args", [False]),
            (hooks["IsAnnounce"]["steps"][-3], "args", [True]),
            (hooks["IsTodoChecked"]["steps"][2], "args", [False]),
            (raw["defines"]["ACTOR4"], "value", 1015982),
            (npc, "placementCandidates", []), (joined, "confidence", "structure"),
            (raw["speakers"]["VIDOFNIR"], "candidates", ["維德弗尼爾"]),
            (scenes[7]["steps"][0], "condition", "ret#1"),
            (scenes[4], "steps", scenes[2]["steps"]), (scenes[8]["steps"][-1], "args", [1]),
            (line, "speakerKey", "LUCIA"), (local, "actor", "target"),
            (definition["sceneDispatch"], "warpScenes", [5]),
            (definition, "cutscenes", [1053]), (story["content"], "popRanges", [{"id": 1}]),
            (scenes[5]["steps"][0], "method", "LoadMovePosition"),
        ):
            with self.subTest(key=key, value=str(bad)[:40]), patch.dict(obj, {key: bad}):
                self.assertIsNone(resolve(ctx, step, 255, reason))

    def test_displaced_first_contact(self):
        ctx = batch.context(batch.ROOT, 69217)
        step = ctx["definition"]["steps"][1]
        reason = "scene-target-count"
        self.assertIsNone(resolve(ctx, step, 255, reason))
        self.assertIsNone(resolve(ctx, step, 2, "scene-unbound"))
        result = resolve(ctx, step, 2, reason)
        site, = result["sites"]
        self.assertEqual((site["actor"], site["instance"], site["territory"], site["scenes"],
                          site["clips"], site["fade"]), (1027549, 7796144, 820, [12, 13], [13], False))
        stages = batch.compile_row(ctx, batch.providers())["steps"]
        self.assertEqual(stages[1], result)
        self.assertEqual([s["op"] for s in stages], ["accept", "talk", "talk", "complete"])
        self.assertFalse(batch.unbound_content(ctx, stages))

    def test_displaced_evidence_must_agree(self):
        ctx = batch.context(batch.ROOT, 69217)
        raw, dispatch = ctx["raw"], ctx["dispatch"]
        offer, step = ctx["definition"]["steps"][:2]
        old = next(v for v in offer["interactions"] if v["headScene"] == 12)
        prior = next(v for v in offer["interactions"] if v["headScene"] == 4)
        movie = next(v for v in dispatch["interactions"] if v["headScene"] == 13)
        scenes = raw["scenes"]
        talk = next(v for v in scenes[12]["steps"] if v["kind"] == "talk")
        for obj, key, bad in (
            (old, "pinned", True), (old, "actorId", 1027549), (movie, "completesStep", True),
            (movie, "confidence", "join"), (step["interactions"][0], "pinned", False),
            (prior, "pinned", False), (movie["scenes"][0], "speakers", ["KAISHIRR"]),
            (dispatch, "noScene", []), (dispatch, "unusedScenes", []),
            (scenes[5], "steps", scenes[4]["steps"]), (scenes[17], "steps", scenes[8]["steps"]),
            (talk, "speaker", "?"), (talk, "speakerKey", "KAISHIRR"),
            (scenes[12]["steps"][-1], "args", [1]), (scenes[13]["steps"][1], "cutsceneIds", [1]),
            (scenes[25], "steps", scenes[13]["steps"]), (step["targetEnpc"][0], "levelRow", 1),
            (step["targetEnpc"][0], "enpcBaseId", 1), (step["counters"][0], "max", 1),
            (raw["hooks"]["IsAnnounce"], "steps", []), (raw["hooks"]["IsAcceptEvent"], "steps", []),
        ):
            with self.subTest(field=key, value=str(bad)[:32]), patch.dict(obj, {key: bad}):
                self.assertIsNone(resolve(ctx, step, 2, "scene-target-count"))

    def test_exact_handler_sequence(self):
        sites, steps, pay = batch.providers()
        for q, expected in CASES.items():
            with self.subTest(q=q):
                ctx, step, reason = sample(q)
                initial = repr((ctx["definition"], ctx["raw"], ctx["dispatch"]))
                result = resolve(ctx, step, 255, reason)
                self.assertEqual((result["op"], result["block"]), ("talk", ""))
                site, = result["sites"]
                self.assertEqual((result["seq"], site["actor"], site["instance"], site["territory"],
                                  site["scenes"], site["clips"], site["fade"]), expected)
                self.assertEqual(initial, repr((ctx["definition"], ctx["raw"], ctx["dispatch"])))
                stages = [sites.make_offer(ctx), *steps.make_steps(ctx), sites.make_report(ctx)]
                self.assertEqual([s["block"] for s in stages if s["block"]], [reason])
                stages[-2] = result
                self.assertFalse(batch.unbound_content(ctx, stages))
                self.assertFalse(pay.make_rewards(ctx)["block"])
                self.assertIsNone(resolve(ctx, step, 3, reason))
                self.assertIsNone(resolve(ctx, step, 255, "scene-choice"))

    def test_no_gate_or_branch_can_be_dropped(self):
        for q, expected in CASES.items():
            for change in ("IsAcceptEvent", "IsAnnounce", "amount", "qualification", "mixed", "instance",
                           "speaker", "reply", "condition", "branch"):
                with self.subTest(q=q, change=change):
                    ctx, step, reason = sample(q)
                    raw = ctx["raw"]
                    calls = raw["scenes"][expected[4][0]]["steps"]
                    if change.startswith("Is"):
                        raw["hooks"][change]["steps"] = []
                    elif change == "amount":
                        step["todos"][0]["qty"] += 1
                    elif change == "qualification":
                        raw["hooks"]["IsQualified"] = {"steps": [{"method": "return", "args": [False]}]}
                    elif change == "mixed":
                        step["eventItem"] = 1
                    elif change == "instance":
                        step["targetEnpc"][0]["levelRow"] += 1
                    elif change == "speaker":
                        scene = raw["scenes"][5 if q == 67194 else expected[4][0]]
                        next(v for v in scene["steps"] if v.get("actor") == "target"
                             and v["kind"] == "talk")["speaker"] = "?"
                    elif change == "reply":
                        calls[-1]["args"] = [1]
                    elif change == "condition":
                        calls[0]["condition"] = "p1:GetRace() == RACE_LALAFELL"
                    else:
                        calls.insert(-1, {"kind": "menu", "method": "AskList", "args": []})
                    self.assertIsNone(resolve(ctx, step, 255, reason))

    def test_movie_and_listener_conflicts(self):
        for q in (67194, 69597):
            ctx, step, reason = sample(q)
            ctx["raw"]["scenes"][CASES[q][5][0]]["steps"][1]["cutsceneIds"] = [1]
            self.assertIsNone(resolve(ctx, step, 255, reason))
        for change in ("ambient", "pinned", "counter", "missing", "anchor", "line"):
            with self.subTest(change=change):
                ctx, step, reason = sample(69597)
                d = ctx["dispatch"]
                if change == "ambient":
                    next(v for v in d["interactions"] if v["headScene"] == 18)["completesStep"] = True
                elif change == "pinned":
                    step["interactions"][0]["pinned"] = True
                elif change == "counter":
                    step["counters"][0]["max"] = 2
                elif change == "missing":
                    d["noScene"] = []
                elif change == "anchor":
                    next(v for v in d["interactions"] if v["headScene"] == 21)["confidence"] = "order-dp"
                else:
                    ctx["raw"]["scenes"][18]["steps"].pop(7)
                self.assertIsNone(resolve(ctx, step, 255, reason))


if __name__ == "__main__":
    unittest.main()
