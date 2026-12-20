"""Verify the prompt's actual listener, both returns, and the landing evidence."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_prompt as prompt


class PromptTests(unittest.TestCase):
    def test_two_forms_of_response(self):
        for (q, seq), spec in prompt._PAIRS.items():
            with self.subTest(q=q):
                ctx = batch.context(batch.ROOT, q)
                row = batch.compile_row(ctx, batch.providers())
                self.assertFalse(any(s["block"] for s in row["steps"]))
                site, = row["steps"][seq]["sites"]
                head = spec[2]
                self.assertEqual((site["scenes"], site["clips"]), ([head, head+1], [head+1]))
                self.assertEqual(site["prompt"], "flag" if q in (68717, 68826) else "normal")
                self.assertEqual(site.get("move", {}).get("territory"), spec[6])

    def test_changes_to_either_side_of_the_pair(self):
        sites, middle, _ = batch.providers()
        for (q, seq), spec in prompt._PAIRS.items():
            ctx = batch.context(batch.ROOT, q)
            stages = [sites.make_offer(ctx), *middle.make_steps(ctx), sites.make_report(ctx)]
            self.assertTrue(stages[seq]["block"])
            self.assertIsNotNone(prompt.resolve(ctx, stages, seq))
            head = spec[2]
            for label in ("actor", "placement", "counter", "quest", "cancel", "choice", "movie",
                          "speaker", "film response", "trade", "extra action", "occupied film"):
                with self.subTest(q=q, change=label):
                    c = {**ctx, **{k: deepcopy(ctx[k]) for k in ("raw", "definition", "dispatch")}}
                    step = c["definition"]["steps"][seq]
                    hook = c["raw"]["hooks"]["IsAcceptEvent"]
                    scripts = {s["scene"]: s["steps"] for s in c["raw"]["scenes"]}
                    question, film = scripts[head], scripts[head+1]
                    if label == "actor":
                        step["interactions"][0]["actorId"] += 1
                    elif label == "placement":
                        step["targetEnpc"][0]["levelRow"] += 1
                    elif label == "counter":
                        hook["steps"] = [r for r in hook["steps"] if "GetQuestUI8AL" not in (r.get("condition") or "")]
                    elif label == "quest":
                        step["questBattleId"] = 1
                    elif label == "cancel":
                        next(a for a in question if a["method"] == "CancelEventScene")["condition"] = "true"
                    elif label == "choice":
                        next(a for a in question if a["method"] == "YesNo")["id"] += 1
                    elif label == "movie":
                        next(a for a in film if a["method"] == "PlayCutScene")["cutsceneIds"] = [99]
                    elif label == "speaker":
                        next(a for a in question if a["method"] == "Talk")["speakerKey"] = "other"
                    elif label == "film response":
                        film[-1]["args"] = [True]
                    elif label == "trade":
                        step["interactions"][0]["handsOverItems"] = True
                    elif label == "extra action":
                        film.insert(-1, dict(method="QuestCompleted"))
                    else:
                        c["dispatch"]["interactions"][-1]["scenes"].append(dict(scene=head+1))
                    self.assertIsNone(prompt.resolve(c, stages, seq))


if __name__ == "__main__":
    unittest.main()
