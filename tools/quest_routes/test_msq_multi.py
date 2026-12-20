"""Local TC evidence checks. No server or client is started."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from msq_batch import ROOT, compile_row, context, providers
from msq_multi import resolve


def source(qid, seq):
    ctx = context(ROOT, qid)
    steps = ctx["definition"]["steps"]
    i = next(i for i, s in enumerate(steps) if s["seq"] == seq)
    reason = "special-objective" if steps[i].get("areaRows") else "objective-quantity"
    return ctx, steps[i], steps[i + 1]["seq"], reason


class MultiEvidence(unittest.TestCase):
    def test_distinct_layouts_and_first_handlers(self):
        # The final three rows prove individual stages only. Other gaps stay closed.
        for qid, seq, zone, actors, instances, scenes in (
            (67143, 1, 397, [1011910,1013435,1013436], [5795837,5881595,5881596], [5,7,9]),
            (67174, 2, 418, [1013340,1013341,1013342], [5871986,5871987,5871988], [10,12,14]),
            (67883, 1, 146, [1006224,1006213,1006223], [4251957,4251879,4251956], [3,5,7]),
            (68173, 1, 635, list(range(1021168,1021173)), list(range(6840320,6840325)), [2,3,4,5,6]),
            (68499, 1, 621, [1024130,1024131,1024132], [7074899,7074900,7074901], [3,5,7]),
            (69304, 3, 813, [2010278,2010280,2010282], [8260365,8260366,8260367], [16,18,20]),
            (69978, 2, 956, [1037253,1037271,1037275], [9059379,9059380,9059381], [17,19,21]),
            (69990, 1, 960, [1038006,1038010,1038008], [8867086,8867090,8867088], [7,9,11]),
            (70212, 3, 957, [1037647,1037648], [8866626,8866627], [8,10]),
            (70426, 1, 1187, [1046937,1046938,1046939], [10279285,10279287,10279288], [6,8,10]),
        ):
            with self.subTest(quest=qid):
                ctx, step, following, reason = source(qid, seq)
                stage = resolve(ctx, step, following, reason)
                self.assertIsNotNone(stage)
                expected = "interact" if qid == 69304 else "talk"
                self.assertEqual((stage["seq"], stage["op"], stage["counter"], stage["block"]),
                                 (seq, expected, "UI8AL", ""))
                sites = stage["sites"]
                self.assertEqual([v["actor"] for v in sites], actors)
                self.assertEqual([v["instance"] for v in sites], instances)
                self.assertEqual([v["scenes"] for v in sites], [[n] for n in scenes])
                self.assertTrue(all(v["territory"] == zone and not v["clips"] and not v["fade"]
                                    and v["kind"] == ("npc" if expected == "talk" else "eobj") for v in sites))
                self.assertFalse(set(instances) & {v.get("levelRow") for v in step.get("areaRows", [])})

    def test_complete_routes_with_departures_or_joined_repeats(self):
        for qid, seq, zone, actors, instances, heads in (
            (69300, 2, 819, [1027224,1027248,1027226,1027232,1027322],
             [7789110,7789186,7788917,7788925,7828240], [13,15,17,19,21]),
            (70273, 3, 958, [1045489,1045490,1045491,1037774,1037766],
             [9843395,9843396,9910235,8866793,8866785], [15,16,17,18,20]),
        ):
            with self.subTest(quest=qid):
                ctx, step, following, reason = source(qid, seq)
                row = compile_row(ctx, providers())
                self.assertFalse(any(v["block"] for v in row["steps"]))
                stage = row["steps"][seq]
                self.assertEqual(stage, resolve(ctx, step, following, reason))
                self.assertEqual((stage["op"], stage["counter"]), ("talk", "UI8AL"))
                self.assertEqual([(v["actor"], v["instance"], v["territory"], v["scenes"]) for v in stage["sites"]],
                                 [(a, i, zone, [n]) for a, i, n in zip(actors, instances, heads)])

    def test_more_than_one_branch_or_a_missing_witness_stays_blocked(self):
        for qid, seq in ((69300, 2), (70273, 3)):
            args = source(qid, seq)
            ctx, step, _, _ = args
            raw = ctx["raw"]
            scenes = raw["scenes"]
            if qid == 69300:
                guard = next(v for v in scenes[21]["steps"] if v.get("condition"))
                before = next(v for v in ctx["definition"]["steps"][1]["interactions"] if v["headScene"] == 13)
                shake = next(v for v in scenes[17]["steps"] if v["method"] == "AutoShake")
                changes = [(before, "pinned", True), (step["interactions"][1], "pinned", False),
                           (guard, "condition", "p1:IsQuestCompleted(OTHER) == true"),
                           (raw["defines"]["QST_CHK_LUCKBZ001"], "value", 1), (shake, "actor", "player"),
                           (scenes[15], "steps", scenes[16]["steps"]), (scenes[30], "steps", scenes[31]["steps"])]
            else:
                walk = next(v for v in scenes[15]["steps"] if v["method"] == "WalkOut")
                changes = [(walk, "actor", "player"), (walk, "condition", "ret#0 == 1"),
                           (step["interactions"][0], "pinned", True),
                           (scenes[15], "steps", scenes[16]["steps"]), (scenes[17]["steps"][-3], "args", []),
                           (scenes[14], "steps", scenes[13]["steps"]), (scenes[21], "steps", scenes[19]["steps"])]
            changes.extend([(scenes[17]["steps"][-1], "args", [1]),
                            (raw["hooks"]["IsAcceptEvent"], "steps", []),
                            (raw["hooks"]["IsAnnounce"], "steps", [])])
            for obj, key, value in changes:
                with self.subTest(quest=qid, field=key), patch.dict(obj, {key: value}):
                    self.assertIsNone(resolve(*args))

    def test_other_single_gaps_remain_closed(self):
        for qid, seq in ((67770,1), (68843,1), (70067,2), (68087,4),
                         (65957,3), (67154,2), (67995,1), (68004,2), (68026,1), (68029,2),
                         (68038,1), (68074,2), (68079,1), (68559,1), (68821,2), (68851,1),
                         (69143,1), (69156,2), (69902,2), (69991,2)):
            with self.subTest(quest=qid):
                self.assertIsNone(resolve(*source(qid, seq)))

    def test_reject_swapped_pair_and_cross_actor_or_conditional_dialogue(self):
        for qid, seq, first in ((67174, 2, 10), (67883, 1, 3), (69978, 2, 17)):
            for bad in ("swapped", "wrong-actor", "later-speaker", "later-binding",
                        "repeat-text", "counter-branch", "menu"):
                with self.subTest(quest=qid, bad=bad):
                    ctx, step, following, reason = source(qid, seq)
                    h = {v["scene"]: v for v in ctx["raw"]["scenes"]}
                    actor = step["targetEnpc"][0]["enpcBaseId"]
                    witness = next(v for v in ctx["dispatch"]["interactions"]
                                   if v["sequence"] == following and v["actor"]["id"] == actor)
                    if bad in ("swapped", "wrong-actor"):
                        a, b = h[first], h[first + (1 if bad == "swapped" else 2)]
                        a["steps"], b["steps"] = b["steps"], a["steps"]
                    elif bad == "later-speaker":
                        witness["actor"]["id"] += 1
                    elif bad == "later-binding":
                        later = next(v for v in ctx["definition"]["steps"] if v["seq"] == following)
                        next(v for v in later["interactions"] if v["actorId"] == actor)["headScene"] += 1
                    elif bad == "repeat-text":
                        next(v for v in h[first+1]["steps"] if v["kind"] == "talk")["text"] = "different"
                    elif bad == "counter-branch":
                        h[first]["steps"][0]["condition"] = "1 <= p1:GetQuestUI8AL(p0:GetQuestId())"
                    elif bad == "menu":
                        h[first]["steps"][0]["kind"] = "menu"
                    self.assertIsNone(resolve(ctx, step, following, reason))

    def test_reject_incomplete_counter_target_or_site_evidence(self):
        for bad in ("quantity", "target", "counter", "hook", "accept", "announce", "area", "position",
                    "item", "battle", "trade", "listener", "trigger", "movement", "next", "source", "reason"):
            with self.subTest(bad=bad):
                ctx, step, following, reason = source(68173, 1)
                hooks = ctx["raw"]["hooks"]
                entry = next(v for v in ctx["dispatch"]["interactions"] if v["sequence"] == 1)
                if bad == "quantity":
                    step["todos"][0]["qty"] -= 1
                elif bad == "target":
                    step["targetEnpc"].append(step["targetEnpc"][0])
                elif bad == "counter":
                    step["counters"][0]["var"] = "UI8AH"
                elif bad == "hook":
                    hooks["GetTodoArgs"]["steps"][1]["args"][1] = 4
                elif bad in ("accept", "announce"):
                    hook = hooks["IsAcceptEvent" if bad == "accept" else "IsAnnounce"]["steps"][0]
                    hook["condition"] = hook["condition"].replace("UI8AL", "UI8AH")
                elif bad == "area":
                    step["areaRows"][0]["radius"] = 1
                elif bad == "position":
                    step["targetEnpc"][0]["levelRow"] += 1
                elif bad == "item":
                    ctx["dispatch"]["eventItemVars"].append({"sequence": 1})
                elif bad == "battle":
                    step["questBattleId"] = 1
                elif bad == "trade":
                    step["interactions"][0]["tradeItems"] = [1]
                elif bad == "listener":
                    entry["actor"]["condition"] = [1, 0]
                elif bad == "trigger":
                    entry["trigger"] = "interact-eobj"
                elif bad == "movement":
                    entry["needsFadeOrZoneMove"] = True
                elif bad == "next":
                    following = 2
                elif bad == "source":
                    ctx["story"]["id"] += 1
                elif bad == "reason":
                    reason = "deliver-item"
                self.assertIsNone(resolve(ctx, step, following, reason))

    def test_unpinned_objects_require_identical_messages_and_empty_gaps(self):
        for bad in ("gap", "message", "reply", "object"):
            with self.subTest(bad=bad):
                ctx, step, following, reason = source(69304, 3)
                h = {v["scene"]: v for v in ctx["raw"]["scenes"]}
                if bad == "gap":
                    h[17]["steps"] = h[16]["steps"]
                elif bad == "message":
                    h[18]["steps"][0]["text"] = "different"
                elif bad == "reply":
                    h[20]["steps"][-1]["args"] = [1]
                elif bad == "object":
                    step["targetEobj"][1]["eobjId"] = step["targetEobj"][0]["eobjId"]
                self.assertIsNone(resolve(ctx, step, following, reason))


if __name__ == "__main__":
    unittest.main()
