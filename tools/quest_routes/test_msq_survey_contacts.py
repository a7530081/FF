"""Bounded TC survey cases. No host or game process is used."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_sites as sites
import msq_survey_contacts as survey
from msq_steps import make_steps


def source(qid):
    ctx = batch.context(batch.ROOT, qid)
    return ctx, [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)]


class SurveyContacts(unittest.TestCase):
    def test_original_and_reviewed_routes(self):
        for qid, changed in ((70458, [1, 2, 3]), (70463, [3, 4, 7]), (69899, [1, 3, 4, 5])):
            with self.subTest(qid=qid):
                ctx, base = source(qid)
                before = deepcopy(base)
                route = survey.bind(ctx, base)
                self.assertEqual(before, base)
                self.assertEqual([b["seq"] for a, b in zip(base, route, strict=True) if a != b], changed)
                self.assertEqual([s["seq"] for s in route if survey.matches(ctx, s)], changed)
                self.assertFalse(any(s["block"] for s in route) or batch.unbound_content(ctx, route))
                self.assertEqual({n for s in route for t in s["sites"] for n in t["clips"]}, batch.movie_scenes(ctx))

    def test_tuliyollal_excludes_residents_who_decline_help(self):
        route = survey.bind(*source(70458))
        for seq, actors, scenes in ((1, [1047048, 1047049, 1047050], [9, 10, 11]),
                                    (2, [1047046, 1047047, 1047051], [18, 19, 20])):
            self.assertEqual(route[seq]["counter"], "UI8AL")
            self.assertEqual([v["actor"] for v in route[seq]["sites"]], actors)
            self.assertEqual([v["scenes"] for v in route[seq]["sites"]], [[n] for n in scenes])
        speech, = route[3]["sites"]
        self.assertEqual((speech["scenes"], speech["clips"], speech["fade"], speech["move"]["pop"]),
                         ([27, 28], [28], True, 10457883))

    def test_station_paired_handlers_and_erenville(self):
        route = survey.bind(*source(70463))
        wait = route[3]
        self.assertEqual((wait["counter"], wait["op"]), ("UI8AL", "wait"))
        self.assertEqual([(v["instance"], v["scenes"], v["eventAction"]) for v in wait["sites"]],
                         [(10411826, [16, 17], 22), (10411827, [18, 19], 22), (10411828, [20, 21], 50)])
        first, = route[4]["sites"]
        self.assertEqual((first["actor"], first["scenes"], first["fade"]), (1047388, [28, 29], True))
        self.assertNotIn("move", first)
        ending, = route[7]["sites"]
        self.assertEqual((ending["scenes"], ending["clips"], ending["move"]["pop"]), ([39, 40], [40], 10411944))

    def test_archeion_survey_and_bird(self):
        route = survey.bind(*source(69899))
        self.assertEqual(route[1]["sites"][0]["move"]["pop"], 9021871)
        self.assertEqual([(v["actor"], v["scenes"]) for v in route[3]["sites"]],
                         [(1038714, [14]), (1038716, [16])])
        self.assertEqual(route[4]["sites"][0]["scenes"], [20])
        bird, = route[5]["sites"]
        self.assertEqual((bird["actor"], bird["scenes"], bird["snipeScene"], bird["clips"], bird["move"]["pop"]),
                         (2011839, [25, 26, 27], 26, [27], 8931115))

    def test_mismatched_sites_counter_and_skip_are_denied(self):
        for qid, seq, edits in ((70458, 1, dict(actor=1047054, scenes=[12])),
                                (70458, 3, dict(scenes=[28], clips=[], move=None)),
                                (70463, 3, dict(eventAction=50, instance=10411827, scenes=[17])),
                                (70463, 7, dict(scenes=[40], fade=True)),
                                (69899, 3, dict(scenes=[15])),
                                (69899, 5, dict(snipeScene=27, scenes=[27], move=None))):
            ctx, base = source(qid)
            valid = survey.bind(ctx, base)[seq]
            for field, value in edits.items():
                with self.subTest(qid=qid, seq=seq, field=field):
                    stage = deepcopy(valid)
                    stage["sites"][0][field] = value
                    self.assertFalse(survey.matches(ctx, stage))
            if "counter" in valid:
                self.assertFalse(survey.matches(ctx, dict(valid, counter="UI8AH")))

    def test_source_drift_missing_landing_and_quest_effects(self):
        ctx, base = source(69899)
        with patch.object(survey, "review_pops", return_value={}):
            self.assertIsNone(survey.bind(ctx, base))
        self.assertIsNone(survey.bind(ctx, base[:-1]))
        cancel = next(v for v in sites._script(ctx)[26] if v["method"] == "CancelEventScene")
        cancel["condition"] = ""
        self.assertIsNone(survey.bind(ctx, base))
        ctx, base = source(70463)
        ctx["definition"]["steps"][3]["targetEobj"][0]["npcTable"][0]["instanceId"] = 10411827
        self.assertIsNone(survey.bind(ctx, base))
        ctx, base = source(70063)
        self.assertTrue(any("IsQuestEffect" in v.get("condition", "")
                            for v in ctx["raw"]["hooks"]["IsAcceptEvent"]["steps"]))
        self.assertIsNone(survey.bind(ctx, base))
        self.assertFalse(survey.matches(ctx, base[3]))


if __name__ == "__main__":
    unittest.main()
