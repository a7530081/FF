"""Prove all three uncovered handlers, including the dialogue before QuestReward."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_dialogue_evidence as evidence
import msq_steps


_CASES = {
    68606: [([2, 3, 4], [3], True), ([10, 11], [], True)],
    69209: [([2, 3], [], True), ([5, 6], [6], False), ([8, 9], [9], False)],
}


def _stages(ctx):
    sites, steps, _ = batch.providers()
    initial = [sites.make_offer(ctx), *steps.make_steps(ctx), sites.make_report(ctx)]
    return steps.recover_single(ctx, initial)


class DoubleMovie(unittest.TestCase):
    def test_two_films_require_one_scene_ack_and_both_named_neighbors(self):
        c = batch.context(batch.ROOT, 68062)
        stages = _stages(c)
        original = deepcopy(stages)
        self.assertEqual(batch.unbound_content(c, stages), "unbound-clip")
        result = evidence.bind_movie_tail(c, stages)
        self.assertEqual(stages, original)
        self.assertEqual(result[:2] + result[3:], original[:2] + original[3:])
        self.assertEqual(result[2]["sites"], [dict(stages[2]["sites"][0], scenes=[9, 10], clips=[10])])
        self.assertEqual(batch.unbound_content(c, result), "")
        self.assertIsNone(evidence.bind_movie_tail(c, result))
        self.assertEqual(batch.compile_row(c, batch.providers())["steps"], result)
        for change in ("actor", "speaker", "owner", "first", "second", "order", "missing", "extra",
                       "after", "choice", "reply", "sheet", "files"):
            with self.subTest(change=change):
                copy = deepcopy({k: v for k, v in c.items() if k != "items"})
                film = copy["raw"]["scenes"][10]["steps"]
                if change == "actor":
                    copy["definition"]["steps"][2]["targetEnpc"][0]["levelRow"] += 1
                elif change == "speaker":
                    next(v for v in copy["raw"]["scenes"][11]["steps"] if v["kind"] == "talk")["speaker"] = "OTHER"
                elif change == "owner":
                    copy["dispatch"]["interactions"][0]["playPlan"].append({"scene": 10})
                elif change in ("first", "second"):
                    film[5 if change == "first" else 7]["cutsceneIds"][0] += 1
                elif change == "order":
                    film[5], film[7] = film[7], film[5]
                elif change == "missing":
                    film.pop(7)
                elif change == "extra":
                    film.insert(8, film[5])
                elif change == "after":
                    film[7], film[9] = film[9], film[7]
                elif change == "choice":
                    film[7]["condition"] = "ret#5"
                elif change == "reply":
                    film[-1]["args"] = [1]
                elif change == "sheet":
                    copy["definition"]["cutscenes"].reverse()
                else:
                    film[7]["cutsceneFiles"] = film[5]["cutsceneFiles"]
                self.assertIsNone(evidence.bind_movie_tail(copy, stages))


class ReportIntro(unittest.TestCase):
    def test_every_contact_including_intro_before_reward(self):
        for q, expected in _CASES.items():
            with self.subTest(quest=q):
                c = batch.context(batch.ROOT, q)
                before = batch.data_bytes([c[k] for k in ("raw", "definition", "dispatch", "story")])
                self.assertEqual(msq_steps.make_steps(c)[0]["block"], "scene-gap")
                candidate = _stages(c)
                original = deepcopy(candidate)
                stages = evidence.bind_report_intro(c, candidate)
                self.assertEqual(candidate, original)
                self.assertIsNotNone(stages)
                self.assertEqual([s["op"] for s in stages], ["accept"] + ["talk"]*(len(expected)-1) + ["complete"])
                sites = [stage["sites"][0] for stage in stages[1:]]
                self.assertEqual([(s["scenes"], s["clips"], s["fade"]) for s in sites], expected)
                self.assertEqual([s.get("rewardScene") for s in sites], [None]*(len(sites)-1)+[sites[-1]["scenes"][1]])
                self.assertIsNone(evidence.bind_report_intro(c, stages))
                self.assertEqual(batch.unbound_content(c, stages), "")
                self.assertEqual(batch.compile_row(c, batch.providers())["steps"], stages)
                self.assertEqual(before, batch.data_bytes([c[k] for k in ("raw", "definition", "dispatch", "story")]))

    def test_reject_changed_or_incomplete_candidates(self):
        for q in _CASES:
            c = batch.context(batch.ROOT, q)
            candidates = _stages(c)
            for i, stage in enumerate(candidates):
                with self.subTest(quest=q, stage=i):
                    rows = deepcopy(candidates)
                    rows[i]["sites"][0]["scenes"].append(99)
                    self.assertIsNone(evidence.bind_report_intro(c, rows))
                    rows[i] = dict(stage, block="other-gap")
                    self.assertIsNone(evidence.bind_report_intro(c, rows))

    def test_reject_overlaps_and_evidence_drift(self):
        for q in _CASES:
            original = batch.context(batch.ROOT, q)
            candidates = _stages(original)
            for change in ("hook", "finish", "role", "anchor", "owner", "played", "place", "unpin", "movie",
                           "text", "dialogue", "reply", "condition", "warp", "dup", "layout", "speaker", "trade",
                           "report", "optional"):
                with self.subTest(quest=q, change=change):
                    c = deepcopy({k: v for k, v in original.items() if k != "items"})
                    d, raw, steps = c["dispatch"], c["raw"], c["definition"]["steps"]
                    gaps = d["unusedScenes"]
                    movie, intro = (raw["scenes"][v["scene"]]["steps"] for v in gaps[1:])
                    if change == "hook":
                        raw["hooks"]["IsAcceptEvent"]["steps"].pop(0)
                    elif change == "finish":
                        next(x for x in raw["hooks"]["IsAcceptEvent"]["steps"]
                             if "SEQ_FINISH" in x.get("condition", ""))["args"] = [False]
                    elif change == "role":
                        gaps[-1]["role"] = "cutscene"
                    elif change == "anchor":
                        d["interactions"][2]["confidence"] = "order-dp"
                    elif change == "owner":
                        d["interactions"][0]["scenes"].append({"scene": 2})
                    elif change == "played":
                        steps[0]["interactions"][0]["playPlan"].append({"scene": gaps[-1]["scene"]})
                    elif change == "place":
                        steps[-1]["targetEnpc"][0]["levelRow"] += 1
                    elif change == "unpin":
                        steps[1]["interactions"][0]["pinned"] = True
                    elif change == "movie":
                        next(v for v in movie if v["method"] == "PlayCutScene")["cutsceneIds"][0] += 1
                    elif change == "text":
                        next(v for v in raw["scenes"][2]["steps"] if v["method"] == "Talk")["speakerKey"] = "OTHER"
                    elif change == "dialogue":
                        next(v for v in intro if v["kind"] == "talk")["speaker"] = "OTHER"
                    elif change == "reply":
                        intro[-1]["args"] = [True]
                    elif change == "condition":
                        movie[0]["condition"] = "ret#3"
                    elif change == "warp":
                        intro.insert(0, dict(kind="position", method="LoadMovePosition"))
                    elif change == "dup":
                        raw["scenes"].append(raw["scenes"][2])
                    elif change == "layout":
                        raw["defines"]["BIND_ACTOR_06" if q == 68606 else "LOC_MAKER_001"]["value"] += 1
                    elif change == "speaker":
                        raw["speakers"]["ALPHINAUD" if q == 68606 else "MYSTERYVOICE"]["name"] = "OTHER"
                    elif change == "trade":
                        steps[1]["tradeItems"] = [1]
                    elif change == "report":
                        next(v for v in raw["scenes"][gaps[-1]["scene"]+1]["steps"]
                             if v["method"] == "QuestReward")["condition"] = "ret#2"
                    else:
                        steps[1]["interactions"][-1]["completesStep"] = True
                    self.assertIsNone(evidence.resolve(c, steps[1], steps[2]["seq"], "scene-gap"))
                    self.assertIsNone(evidence.bind_report_intro(c, candidates))

    def test_plain_dialogue_cannot_bypass_prompt_or_snipe(self):
        for q in (67769, 68826, 68828, 70214):
            with self.subTest(quest=q):
                c = batch.context(batch.ROOT, q)
                i = 2 if q == 68828 else 1
                steps = c["definition"]["steps"]
                self.assertIsNone(evidence.resolve(c, steps[i], steps[i+1]["seq"], "scene-gap"))
                self.assertIsNone(evidence.bind_report_intro(c, []))
                step = batch.compile_row(c, batch.providers())["steps"][i]
                if q == 68828:
                    self.assertEqual(step["block"], "scene-gap")
                else:
                    self.assertEqual(step["sites"][0]["prompt"], "flag" if q == 68826 else "normal")


if __name__ == "__main__":
    unittest.main()
