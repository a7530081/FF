"""Targeted TC coda checks. Reads the quest records without starting the host."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_coda_contacts as coda
import msq_sites as sites
import msq_steps as steps


def source(qid=70066):
    ctx = batch.context(batch.ROOT, qid)
    return ctx, [sites.make_offer(ctx), *steps.make_steps(ctx), sites.make_report(ctx)]


class CodaContacts(unittest.TestCase):
    def test_70066_route(self):
        ctx, stages = source()
        old = deepcopy(stages)
        self.assertEqual([s["block"] for s in stages],
                         ["", "scene-unbound", "scene-unbound", "site-report-clip-owner"])
        result = coda.bind(ctx, stages)
        self.assertEqual(stages, old)
        self.assertEqual(result[0], old[0])
        self.assertEqual([(s["seq"], s["op"], v["actor"], v["instance"], v["territory"],
                           v["scenes"], v["clips"], v["fade"]) for s in result for v in s["sites"]],
                         [(0, "accept", 1039591, 9159687, 1056, [0, 1], [1], True),
                          (1, "talk", 1039595, 9162336, 1056, [7], [], False),
                          (2, "talk", 1039600, 9160176, 963, [13], [], True),
                          (255, "complete", 1039600, 9160176, 963, [19, 20], [20], False)])
        self.assertFalse(batch.unbound_content(ctx, result))
        self.assertEqual(batch.movie_scenes(ctx), {1, 20})
        self.assertNotIn("rewardScene", result[-1]["sites"][0])
        with patch.object(steps, "REVIEWED_BINDERS", (coda.bind,)):
            row = batch.compile_row(ctx, batch.providers())
        self.assertEqual(row["steps"], result)
        self.assertEqual(row["previous"], [70065])
        self.assertEqual((row["rewards"]["gil"], row["rewards"]["block"]), (1087, ""))

    def test_glynard_credit_inn_confirmation_and_reward_return(self):
        ctx, stages = source(68837)
        before = deepcopy(stages)
        route = coda.bind(ctx, stages)
        self.assertEqual(stages, before)
        self.assertEqual(route[:3], before[:3])
        contact, = route[3]["sites"]
        report, = route[-1]["sites"]
        self.assertEqual((contact["actor"], contact["instance"], contact["scenes"], contact["fade"]),
                         (1027322, 7828240, [27], True))
        self.assertNotIn("move", contact)
        self.assertEqual((report["actor"], report["scenes"], report["clips"], report["move"]["pop"]),
                         (1030610, [34, 35], [35], 7947223))
        self.assertFalse(batch.unbound_content(ctx, route))
        with patch.object(steps, "REVIEWED_BINDERS", (coda.bind,)):
            self.assertEqual(batch.compile_row(ctx, batch.providers())["steps"], route)
        calls = sites._script(ctx)
        with patch.object(coda, "_digest", return_value=coda._SOURCE[68837]):
            with patch.dict(next(v for v in calls[34] if v["method"] == "CancelEventScene"), condition=None):
                self.assertIsNone(coda.bind(ctx, stages))
            with patch.dict(next(v for v in calls[27] if v["method"] == "CreateCharacter"), actor="player"):
                self.assertIsNone(coda.bind(ctx, stages))
            with patch.dict(next(v for v in calls[33] if v["method"] == "Talk"), speakerKey="GLYNARD"):
                self.assertIsNone(coda.bind(ctx, stages))

    def test_two_red_moon_landings_and_optional_reward(self):
        ctx, stages = source(70283)
        original = deepcopy(stages)
        route = coda.bind(ctx, stages)
        self.assertEqual(stages, original)
        self.assertEqual(route[:2], original[:2])
        self.assertEqual([(v["actor"], v["scenes"], v["clips"]) for s in route[2:] for v in s["sites"]],
                         [(1039645, [5, 6], []), (1045652, [11, 12], [12]), (1045658, [18, 19], [19])])
        self.assertEqual([s["sites"][0]["move"]["pop"] for s in route[3:]], [9963945, 9995153])
        self.assertEqual(batch.movie_scenes(ctx), {12, 19})
        self.assertNotIn("rewardScene", route[-1]["sites"][0])
        with patch.object(steps, "REVIEWED_BINDERS", (coda.bind,)):
            row = batch.compile_row(ctx, batch.providers())
        self.assertEqual(row["steps"], route)
        self.assertEqual([v["id"] for v in row["rewards"]["optional"]], [33918, 33919, 33920])
        calls = sites._script(ctx)
        with patch.object(coda, "_digest", return_value=coda._SOURCE[70283]):
            with patch.dict(next(v for v in calls[17] if v["method"] == "Talk"), speakerKey="LIVINGWAY"):
                self.assertIsNone(coda.bind(ctx, stages))
            with patch.dict(calls[12][0], method="ContinueEventBGM"):
                self.assertIsNone(coda.bind(ctx, stages))
            with patch.dict(calls[19][-2], args=[]):
                self.assertIsNone(coda.bind(ctx, stages))

    def test_missing_or_reversed_landings_deny_the_whole_route(self):
        for qid in (68837, 70283):
            ctx, stages = source(qid)
            before = deepcopy(stages)
            with self.subTest(qid=qid), patch.object(coda, "review_pops", return_value={}):
                self.assertIsNone(coda.bind(ctx, stages))
                self.assertEqual(stages, before)
        ctx, stages = source(70283)
        points = coda.review_pops(ctx)
        points[9963945], points[9995153] = points[9995153], points[9963945]
        with patch.object(coda, "review_pops", return_value=points):
            self.assertIsNone(coda.bind(ctx, stages))

    def test_wrong_source_and_partial_recovery_are_denied(self):
        ctx, stages = source()
        self.assertIsNone(coda.bind(ctx, stages[:-1]))
        self.assertIsNone(coda.bind(ctx, coda.bind(ctx, stages)))
        self.assertIsNone(coda.bind(dict(ctx, id=70066.0), stages))
        for key in ("raw", "story", "definition", "dispatch"):
            with self.subTest(key=key):
                changed = dict(ctx, **{key: dict(ctx[key], nativeId="unreviewed")})
                self.assertIsNone(coda.bind(changed, stages))
        for qid in (68049, 69552, 70276, 70495):
            with self.subTest(qid=qid):
                self.assertIsNone(coda.bind(*source(qid)))

    def test_recheck_credited_speaker_and_noncredit_alchemist(self):
        ctx, stages = source()
        with patch.object(coda, "_digest", return_value=coda._SOURCE[70066]):
            calls = sites._script(ctx)
            talk = next(v for v in calls[7] if v["method"] == "Talk" and v["actor"] == "target")
            with patch.dict(talk, speakerKey="VARSHAHN"):
                self.assertIsNone(coda.bind(ctx, stages))
            slot = next(v for v in ctx["dispatch"]["interactions"] if v["headScene"] == 20)
            with patch.dict(slot, completesStep=True):
                self.assertIsNone(coda.bind(ctx, stages))
            with patch.dict(ctx["raw"]["defines"]["BIND_ACTOR09"], value=9160176):
                self.assertIsNone(coda.bind(ctx, stages))
            with patch.dict(next(v for v in calls[18] if v["method"] == "Talk"), speakerKey="ESTINIEN"):
                self.assertIsNone(coda.bind(ctx, stages))
            with patch.object(sites, "_placement", side_effect=ValueError("missing placement")):
                self.assertIsNone(coda.bind(ctx, stages))

    def test_decline_returned_menu_missing_movie_and_unconditional_reward(self):
        ctx, stages = source()
        calls = sites._script(ctx)
        cases = [(calls[13][-1], dict(args=[dict(result=313)])),
                 (next(v for v in calls[19] if v["method"] == "QuestCompleted"), dict(condition=None)),
                 (calls[20][1], dict(cutsceneIds=[2816])),
                 (calls[20][1], dict(condition="ret#34")),
                 (calls[20][-2], dict(args=[True]))]
        # Check the semantic guards independently of the source digest.
        with patch.object(coda, "_digest", return_value=coda._SOURCE[70066]):
            for call, changes in cases:
                with self.subTest(changes=changes), patch.dict(call, changes):
                    self.assertIsNone(coda.bind(ctx, stages))


if __name__ == "__main__":
    unittest.main()
