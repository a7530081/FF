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
    (68071, 1, "scene-gap", [10, 11], True),
    (69297, 1, "scene-gap", [2, 3], False),
    (69594, 1, "scene-unbound", [3, 4], True),
    (70492, 2, "scene-gap", [11, 12], False),
    (70781, 1, "scene-gap", [7, 8], True),
)


def _resolve(ctx, seq, why):
    steps = ctx["definition"]["steps"]
    return evidence.resolve(ctx, steps[seq], steps[seq+1]["seq"], why)


def _handler(ctx, n):
    return next(h["steps"] for h in ctx["raw"]["scenes"] if h["scene"] == n)


def _stages(ctx):
    sites, middle, _ = batch.providers()
    stages = [sites.make_offer(ctx), *middle.make_steps(ctx), sites.make_report(ctx)]
    return middle.recover_single(ctx, stages) or stages


class MovieTail(unittest.TestCase):
    def test_one_missing_movie_between_two_named_listeners(self):
        for q, seq, head, kept in ((69915, 4, 9, 23), (69599, 2, 15, 25)):
            with self.subTest(quest=q):
                ctx = batch.context(batch.ROOT, q)
                stages = _stages(ctx)
                original = deepcopy(stages)
                self.assertEqual(batch.unbound_content(ctx, stages), "unbound-clip")
                self.assertTrue(any(kept in site["clips"] for s in stages for site in s["sites"]))
                result = evidence.bind_movie_tail(ctx, stages)
                self.assertIsNotNone(result)
                self.assertEqual(stages, original)
                self.assertEqual(result[:seq]+result[seq+1:], original[:seq]+original[seq+1:])
                site, = result[seq]["sites"]
                self.assertEqual(site, dict(original[seq]["sites"][0],
                                            scenes=[head, head+1], clips=[head+1]))
                self.assertEqual(batch.unbound_content(ctx, result), "")
                self.assertIsNone(evidence.bind_movie_tail(ctx, result))
                self.assertEqual(batch.compile_row(ctx, batch.providers())["steps"], result)

    def test_missing_movie_is_not_a_license_to_skip_actions_or_reuse_scenes(self):
        ctx = batch.context(batch.ROOT, 68020)
        self.assertTrue(any(v["method"] == "HowTo" for v in _handler(ctx, 5)))
        self.assertIsNone(evidence.bind_movie_tail(ctx, _stages(ctx)))
        for q, seq, head in ((69915, 4, 9), (69599, 2, 15)):
            original = batch.context(batch.ROOT, q)
            stages = _stages(original)
            for change in ("left", "right", "unpin", "owner", "clip", "choice", "warp", "reply",
                           "motion", "plan",
                           "condition", "optional", "hook", "role", "text", "blocked", "multiple"):
                with self.subTest(quest=q, change=change):
                    c = deepcopy({k: v for k, v in original.items() if k != "items"})
                    rows = deepcopy(stages)
                    film = _handler(c, head+1)
                    group = [v for v in c["dispatch"]["interactions"] if v["sequence"] == seq]
                    if change in ("left", "right", "text"):
                        talk = _handler(c, head+2 if change == "right" else head)
                        line = next(v for v in talk if v["kind"] == "talk")
                        line["textKey" if change == "text" else "speaker"] = "OTHER"
                    elif change == "unpin":
                        group[0]["confidence"] = "order-dp"
                    elif change == "owner":
                        c["dispatch"]["interactions"][0]["scenes"].append({"scene": head+1})
                    elif change == "clip":
                        next(v for v in film if v["method"] == "PlayCutScene")["cutsceneIds"][0] += 1
                    elif change == "choice":
                        _handler(c, head).insert(0, dict(kind="yes_no", method="YesNo"))
                    elif change == "warp":
                        film.insert(0, dict(kind="bgm", method="ContinueEventBGMUntilWarp"))
                    elif change == "motion":
                        _handler(c, head+2).insert(0, dict(kind="position", method="Position",
                                                          args=[0, 1, 2]))
                    elif change == "plan":
                        c["dispatch"]["interactions"][0]["playPlan"].append({"scene": head+1})
                    elif change == "reply":
                        film[-1]["args"] = [1]
                    elif change == "condition":
                        film[0]["condition"] = "ret#1"
                    elif change == "optional":
                        group[1]["completesStep"] = True
                    elif change == "hook":
                        c["raw"]["hooks"]["IsAcceptEvent"]["steps"] = []
                    elif change == "role":
                        next(v for v in c["dispatch"]["unusedScenes"]
                             if v["scene"] == head+1)["role"] = "talk"
                    elif change == "blocked":
                        rows[-1]["block"] = "reward-unlocks"
                    else:
                        next(site for s in rows for site in s["sites"] if site["clips"])["clips"] = []
                    before = deepcopy(rows)
                    self.assertIsNone(evidence.bind_movie_tail(c, rows))
                    self.assertEqual(before, rows)


class DialogueEvidence(unittest.TestCase):
    def test_complete_rows_keep_every_handler_and_clip(self):
        providers = batch.providers()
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

                original = msq_steps.make_steps(ctx)[seq-1]
                if original["block"]:
                    self.assertEqual(original["block"], why)
                else:
                    self.assertEqual(original, result)
                row = batch.compile_row(ctx, providers)
                self.assertEqual(row["steps"][seq], result)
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

    def test_indexed_pair_requires_contiguous_independent_bounds(self):
        for q, n in ((68071, 10), (70781, 7)):
            original = batch.context(batch.ROOT, q)
            for change in ("left", "left-id", "offer-hook", "right", "unused", "hole",
                           "extra-clip", "cancel", "wrong-phase"):
                with self.subTest(quest=q, change=change):
                    c = deepcopy({k: v for k, v in original.items() if k != "items"})
                    d = c["dispatch"]
                    if change == "left":
                        next(v for v in _handler(c, n-1) if v["kind"] == "talk")["speaker"] = None
                    elif change == "left-id":
                        next(v for v in d["interactions"] if v["headScene"] == n-1)["actor"]["id"] += 1
                    elif change == "offer-hook":
                        c["raw"]["hooks"]["IsAcceptEvent"]["steps"].pop(0)
                    elif change == "right":
                        last = max(v["headScene"] for v in d["interactions"] if v["sequence"] == 1)
                        next(v for v in _handler(c, last) if v["kind"] == "talk")["speaker"] = None
                    elif change == "unused":
                        d["unusedScenes"][0]["role"] = "other"
                    elif change == "hole":
                        d["interactions"][-1]["scenes"][0]["scene"] += 1
                    elif change == "extra-clip":
                        c["story"]["cutscenes"].append(dict(c["story"]["cutscenes"][0]))
                    elif change == "cancel":
                        _handler(c, n).insert(1, dict(kind="scene_end", method="CancelEventScene",
                                                     condition="ret#1 == false"))
                    else:
                        self.assertIsNone(_resolve(c, 1, "scene-unbound"))
                        continue
                    self.assertIsNone(_resolve(c, 1, "scene-gap"))

    def test_only_local_menu_and_post_fade_cleanup_are_eligible(self):
        for q, changes in ((68071, ("prior-key", "prior-owner", "menu-result", "choice", "camera")),
                           (70781, ("move", "early", "cleanup", "path", "mute", "condition"))):
            original = batch.context(batch.ROOT, q)
            for change in changes:
                with self.subTest(quest=q, change=change):
                    c = deepcopy({k: v for k, v in original.items() if k != "items"})
                    if q == 68071:
                        talk = _handler(c, 10)
                        menu = next(v for v in talk if v["kind"] == "menu")
                        if change == "prior-key":
                            next(v for v in _handler(c, 7) if v["kind"] == "talk")["speakerKey"] = "OTHER"
                        elif change == "prior-owner":
                            next(v for v in c["dispatch"]["interactions"]
                                 if v["headScene"] == 7)["actor"]["id"] += 1
                        elif change == "menu-result":
                            talk[-2]["args"] = [{"result": menu["id"]}]
                        elif change == "choice":
                            menu["kind"], menu["method"] = "yes_no", "YesNo"
                        else:
                            next(v for v in talk if v.get("condition"))["condition"] = "unknown"
                    else:
                        talk = _handler(c, 7)
                        if change == "move":
                            talk[-4]["args"] = [1]
                        elif change == "early":
                            talk[-4], talk[-5] = talk[-5], talk[-4]
                        elif change == "cleanup":
                            talk[-2]["args"].pop()
                        elif change == "path":
                            next(v for v in talk if v["method"] == "PathWalkOut")["actor"] = "quest"
                        elif change == "mute":
                            next(v for v in _handler(c, 8) if v["method"] == "PlayBGMWithVolume")["args"] = []
                        else:
                            talk[-4]["condition"] = "ret#1"
                    self.assertIsNone(_resolve(c, 1, "scene-gap"))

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
                            (67769, 1, "scene-gap"), (68826, 1, "scene-gap"), (70214, 1, "scene-gap"),
                            (70906, 2, "scene-unbound"), (68039, 2, "scene-choice")):
            with self.subTest(quest=q):
                self.assertIsNone(_resolve(batch.context(batch.ROOT, q), seq, why))
        ctx = batch.context(batch.ROOT, 70492)
        self.assertIsNone(evidence.resolve(ctx, ctx["definition"]["steps"][2], 255, "scene-gap"))


if __name__ == "__main__":
    unittest.main()
