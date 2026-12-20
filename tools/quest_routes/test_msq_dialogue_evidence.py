"""Isolated source checks for the reviewed split and recurring interactions."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_dialogue_evidence as evidence
import msq_steps


# Quest, sequence, original blocker, ordered handlers, final fade.
CASES = (
    (67167, 1, "scene-unbound", [3, 4], False),
    (67892, 1, "scene-gap", [3, 4], False),
    (68002, 2, "scene-unbound", [7, 8], True),
    (68039, 2, "scene-gap", [7, 8], False),
    (69297, 1, "scene-gap", [2, 3], False),
    (69594, 1, "scene-unbound", [3, 4], True),
    (70492, 2, "scene-gap", [11, 12], False),
)


def _resolve(ctx, seq, why):
    steps = ctx["definition"]["steps"]
    return evidence.resolve(ctx, steps[seq], steps[seq+1]["seq"], why)


def _handler(ctx, n):
    return next(h["steps"] for h in ctx["raw"]["scenes"] if h["scene"] == n)


class DialogueEvidence(unittest.TestCase):
    def test_complete_rows_keep_every_handler_and_clip(self):
        sites, _, rewards = batch.providers()
        for q, seq, why, order, fade in CASES:
            with self.subTest(quest=q):
                ctx = batch.context(batch.ROOT, q)
                before = batch.data_bytes([ctx[k] for k in ("definition", "dispatch", "story", "raw")])
                result = _resolve(ctx, seq, why)
                self.assertIsNotNone(result)
                self.assertEqual(result["op"], "talk")
                site, = result["sites"]
                self.assertEqual((site["scenes"], site["clips"], site["fade"]), (order, order[1:], fade))
                self.assertEqual(before, batch.data_bytes([ctx[k] for k in
                                 ("definition", "dispatch", "story", "raw")]))

                class Steps:
                    @staticmethod
                    def make_steps(data):
                        stages = msq_steps.make_steps(data)
                        if stages[seq-1]["block"]:
                            self.assertEqual(stages[seq-1]["block"], why)
                            stages[seq-1] = result
                        else:
                            self.assertEqual(stages[seq-1], result)
                        return stages

                row = batch.compile_row(ctx, (sites, Steps, rewards))
                self.assertFalse(any(s["block"] for s in row["steps"]))
                self.assertEqual(row["steps"][-1]["op"], "complete")
                self.assertEqual(batch.unbound_content(ctx, row["steps"]), "")

    def test_each_pair_rejects_mismatched_or_unsafe_evidence(self):
        for q, seq, why, order, _ in CASES:
            original = batch.context(batch.ROOT, q)
            for change in ("pin", "speaker", "clip", "reply", "condition", "warp", "extra",
                           "placement", "owner", "hook", "duplicate", "branch", "anchor"):
                with self.subTest(quest=q, change=change):
                    c = deepcopy({k: v for k, v in original.items() if k != "items"})
                    step = c["definition"]["steps"][seq]
                    source = next(v for v in step["interactions"] if v["completesStep"])
                    talk, film = (_handler(c, n) for n in order)
                    play = next(v for v in film if v["method"] == "PlayCutScene")
                    if change == "pin":
                        source["pinned"] = True
                    elif change == "speaker":
                        next(v for v in talk if v["kind"] == "talk")["speakerKey"] = "UNRELATED"
                    elif change == "clip":
                        play["cutsceneIds"][0] += 1
                    elif change == "reply":
                        talk[-1]["args"] = [1]
                    elif change == "condition":
                        play["condition"] = "ret#7"
                    elif change == "warp":
                        talk.insert(0, dict(kind="position", method="LoadMovePosition"))
                    elif change == "extra":
                        step["tradeItems"] = [1]
                    elif change == "placement":
                        step["targetEnpc"][0]["levelRow"] += 1
                    elif change == "owner":
                        other = c["dispatch"]["interactions"][0]
                        other["scenes"].append({"scene": next(n for n in order if n != source["headScene"])})
                    elif change == "hook":
                        c["raw"]["hooks"]["IsAcceptEvent"]["steps"] = []
                    elif change == "duplicate":
                        c["raw"]["scenes"].append({"scene": order[0], "steps": talk})
                    elif change == "branch":
                        talk.insert(0, dict(kind="yes_no", method="YesNo"))
                    else:
                        right = next(v for v in c["dispatch"]["interactions"]
                                     if v["headScene"] == order[1]+1)
                        right["actor"]["id"] += 1
                    self.assertIsNone(_resolve(c, seq, why))

    def test_empty_previous_ambient_and_recurring_speaker(self):
        ctx = batch.context(batch.ROOT, 69916)
        result = _resolve(ctx, 3, "scene-unbound")
        self.assertEqual(result["sites"][0]["scenes"], [12])
        self.assertEqual(result["sites"][0]["actor"], 1038776)
        self.assertEqual(result["sites"][0]["clips"], [])
        for change in ("empty", "role", "speaker", "owner", "hook", "condition", "pin", "action"):
            with self.subTest(change=change):
                c = deepcopy({k: v for k, v in ctx.items() if k != "items"})
                if change == "empty":
                    _handler(c, 11)[0]["args"] = [0]
                elif change == "role":
                    c["definition"]["steps"][2]["interactions"][-1]["completesStep"] = True
                elif change == "speaker":
                    next(v for v in _handler(c, 34) if v["kind"] == "talk")["speakerKey"] = "OTHER"
                elif change == "owner":
                    next(v for v in c["dispatch"]["interactions"] if v["headScene"] == 45)["actor"]["id"] += 1
                elif change == "hook":
                    c["raw"]["hooks"]["IsAcceptEvent"]["steps"] = []
                elif change == "condition":
                    _handler(c, 12)[0]["condition"] = "ret#1"
                elif change == "pin":
                    c["definition"]["steps"][3]["interactions"][0]["pinned"] = True
                else:
                    c["definition"]["steps"][3]["tradeItems"] = [1]
                self.assertIsNone(_resolve(c, 3, "scene-unbound"))

    def test_wrong_phase_and_unreviewed_cases_stay_closed(self):
        for q, seq, why in ((67155, 2, "scene-unbound"), (67197, 2, "scene-index"),
                            (67769, 1, "scene-gap"), (70781, 1, "scene-gap"),
                            (70906, 2, "scene-unbound"), (68039, 2, "scene-choice")):
            with self.subTest(quest=q):
                self.assertIsNone(_resolve(batch.context(batch.ROOT, q), seq, why))
        ctx = batch.context(batch.ROOT, 70492)
        self.assertIsNone(evidence.resolve(ctx, ctx["definition"]["steps"][2], 255, "scene-gap"))


if __name__ == "__main__":
    unittest.main()
