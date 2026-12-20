"""Exercise only the two reviewed objectives and the other open action blockers."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
from msq_scene_actions import resolve

CASES = ((67117, 2, 3, "scene-movement", 13, 5853030), (69309, 1, 2, "scene-action", 3, 8473586))


def source(q):
    return {k: v for k, v in batch.context(batch.ROOT, q).items() if k != "items"}


class PresentationActions(unittest.TestCase):
    def test_existing_route_preserves_full_scene(self):
        for q, seq, nxt, why, number, instance in CASES:
            with self.subTest(quest=q):
                c = source(q)
                old = deepcopy(c)
                step = c["definition"]["steps"][seq]
                result = resolve(c, step, nxt, why)
                self.assertEqual(c, old)
                self.assertIsNotNone(result)
                site, = result["sites"]
                self.assertEqual((result["op"], site["scenes"], site["instance"], site["clips"], site["fade"]),
                                 ("talk", [number], instance, [], True))
                batch.validate_stage(step, result, Counter(h["scene"] for h in c["raw"]["scenes"]))
                filename = "3x.json" if q == 67117 else "5x.json"
                page = json.loads((batch.ROOT / batch.OUTPUT / filename).read_bytes())
                row, = (r for r in page["quests"] if r["id"] == q)
                stages = row["steps"]
                self.assertIn(stages[seq]["block"], (why, ""))
                stages[seq] = result
                self.assertFalse(any(s["block"] for s in stages))
                self.assertEqual(stages[-1]["op"], "complete")
                self.assertEqual(batch.unbound_content(c, stages), "")
                self.assertIsNone(resolve(c, step, 255, why))
                self.assertIsNone(resolve(c, step, nxt, "scene-choice"))

    def test_refuse_changed_action_or_binding(self):
        for q, seq, nxt, why, number, _ in CASES:
            original = source(q)
            for fault in ("target", "player", "reference", "condition", "reply", "pin", "delivery",
                          "warp", "hook", "move", "menu", "extra-call", "journal", "role"):
                with self.subTest(quest=q, fault=fault):
                    c = deepcopy(original)
                    s = c["definition"]["steps"][seq]
                    it = next(v for v in s["interactions"] if v["completesStep"])
                    calls, = (h["steps"] for h in c["raw"]["scenes"] if h["scene"] == number)
                    j = 38 if q == 67117 else 16
                    if fault == "target":
                        s["targetEnpc"][0]["enpcBaseId"] += 1
                    elif fault == "player":
                        calls[j]["actor"] = "player"
                    elif fault == "reference":
                        key = "LOC_POS_CAM0" if q == 67117 else "LOC_ACTOR_THANCRED"
                        c["raw"]["defines"][key]["value"] += 1
                    elif fault == "condition":
                        calls[j]["condition"] = "p1:IsQuestCompleted(QUEST_01)"
                    elif fault == "reply":
                        calls[-1]["args"] = [1]
                    elif fault == "pin":
                        it["pinned"] = False
                    elif fault == "delivery":
                        s["eventItem"] = 1
                    elif fault == "warp":
                        it["needsFadeOrZoneMove"] = True
                    elif fault == "hook":
                        c["raw"]["hooks"]["IsAcceptEvent"]["steps"] = []
                    elif fault == "move":
                        calls[j]["method"] = "Position"
                    elif fault == "menu":
                        calls.insert(-1, dict(kind="yes_no", method="YesNo", args=[]))
                    elif fault == "extra-call":
                        calls.insert(-1, dict(kind="position", method="Position", actor="player", args=[]))
                    elif fault == "journal":
                        s["todos"][0]["qty"] = 2
                    else:
                        calls[0 if q == 67117 else 11]["args"][0]["define"] = "OTHER"
                    self.assertIsNone(resolve(c, s, nxt, why))

    def test_distinct_blockers_are_not_presentation(self):
        for q, seq, why in ((65963, 1, "scene-choice"), (68717, 1, "scene-reply"),
                            (67895, 3, "scene-action"), (69600, 2, "scene-movement"),
                            (70454, 2, "scene-movement"), (70841, 2, "scene-action")):
            with self.subTest(quest=q):
                c = source(q)
                steps = c["definition"]["steps"]
                self.assertIsNone(resolve(c, steps[seq], steps[seq+1]["seq"], why))


if __name__ == "__main__":
    unittest.main()
