"""Offline checks for DT enemy identity, trigger grouping and scene handoffs."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_dt_hunt as dt
from msq_sites import make_offer, make_report
from msq_steps import make_steps


def source(q):
    ctx = batch.context(batch.ROOT, q)
    return ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)]


class DtHunt(unittest.TestCase):
    def reviewed(self, q):
        ctx, route = source(q)
        before = deepcopy(route)
        result = dt.bind(ctx, route)
        self.assertIsNotNone(result)
        self.assertEqual(route, before)
        self.assertEqual(result[:2] + result[-1:], route[:2] + route[-1:])
        self.assertFalse(batch.unbound_content(ctx, result))
        self.assertFalse(any(stage["block"] for stage in result))
        self.assertIsNone(dt.bind(ctx, result))
        for stage in result:
            self.assertEqual(dt.matches(ctx, stage), 2 <= stage["seq"] < 255)
        return ctx, result

    def test_three_hunts_wait_warp_and_report(self):
        ctx, result = self.reviewed(70405)
        for seq, actor, row, head, base, name_id, name, model, levels in (
            (2, 2013630, 10313104, 12, 17688, 13509, "徘徊臭殼蛇頸龜", 1718, [10313117]),
            (3, 2013631, 10313105, 23, 17689, 13510, "不語蜂鳥", 4175, [10313118, 10313119]),
            (4, 2013632, 10313106, 36, 17690, 13511, "飢餓豹貓", 1816, [10313121, 10313122]),
        ):
            stage = result[seq]
            trigger, = stage["triggers"]
            self.assertEqual((trigger["actor"], trigger["instance"], trigger["scenes"]), (actor, row, [head, head+1]))
            self.assertNotIn("eventAction", trigger)
            self.assertNotIn("huntGroupCounter", stage)
            self.assertEqual([s["instance"] for s in stage["sites"]], levels)
            for site in stage["sites"]:
                e = site["enemy"]
                self.assertEqual((site["actor"], e["nameId"], e["name"], e["model"]), (base, name_id, name, model))
                self.assertEqual((e["range"], e["center"], e["counter"], e["wave"], e["scene"]),
                                 (row, trigger["position"], "UI8AL", 1, head+1))
        wait, = result[5]["sites"]
        self.assertEqual((result[5]["op"], wait["actor"], wait["instance"], wait["eventAction"]),
                         ("wait", 2013633, 10313107, 12))
        self.assertEqual((wait["scenes"], wait["clips"], wait["move"]["pop"]), ([49, 50, 51], [51], 10313115))
        self.assertEqual(result[-1]["sites"][0]["scenes"], [59])
        for changed in (dict(scenes=[49, 51]), dict(clips=[]), dict(eventAction=50), dict(move=None)):
            self.assertFalse(dt.matches(ctx, dict(result[5], sites=[dict(wait, **changed)])))

    def test_distinct_interviews_and_independent_trigger_counts(self):
        ctx, result = self.reviewed(70465)
        talks, handoff, stage = result[2:5]
        self.assertEqual(talks["counter"], "UI8AL")
        self.assertEqual([(v["actor"], v["instance"], v["scenes"]) for v in talks["sites"]],
                         [(1047408, 10415950, [6]), (1047409, 10415951, [8]), (1047410, 10415952, [10])])
        site, = handoff["sites"]
        self.assertEqual((site["actor"], site["scenes"], site["move"]["pop"]), (1047411, [17, 18], 10415957))
        self.assertFalse(dt.matches(ctx, dict(handoff, sites=[dict(site, scenes=[14])])))
        self.assertEqual(stage["huntGroupCounter"], "UI8AH")
        self.assertEqual([(t["actor"], t["instance"], t["scenes"]) for t in stage["triggers"]],
                         [(2013820, 10415959, [26, 27]), (2013821, 10415968, [30, 31])])
        for point, trigger, enemy, (row, counter) in zip(
                ctx["definition"]["steps"][4]["kills"][0]["placement"]["levelRows"],
                stage["triggers"], stage["sites"], [(10415966, "UI8BH"), (10415969, "UI8AL")], strict=True):
            e = enemy["enemy"]
            self.assertEqual(enemy["position"], point["position"])
            self.assertEqual((enemy["instance"], enemy["actor"], e["nameId"], e["name"], e["model"]),
                             (row, 17701, 13111, "雷靈", 2886))
            self.assertEqual((e["range"], e["center"], e["counter"], e["scene"]),
                             (trigger["instance"], trigger["position"], counter, trigger["scenes"][-1]))
        self.assertEqual(result[-1]["sites"][0]["scenes"], [36])
        for change in (dict(triggers=stage["triggers"][::-1]), dict(huntGroupCounter="UI8AL"),
                       dict(sites=stage["sites"][:1]), dict(sites=stage["sites"][::-1])):
            self.assertFalse(dt.matches(ctx, dict(stage, **change)))
        for change in (dict(counter="UI8AL"), dict(nameId=0), dict(model=0), dict(wave=True), dict(range=10415968)):
            altered = deepcopy(stage)
            altered["sites"][0]["enemy"].update(change)
            self.assertFalse(dt.matches(ctx, altered))

    def test_reject_missing_or_ambiguous_regional_evidence(self):
        ctx, route = source(70465)
        _, _, observed, _, _ = dt._evidence(ctx, route)
        kill = ctx["definition"]["steps"][4]["kills"][0]
        for fault in ("missing", "conflicting", "far", "reused", "unverified", "wrong-name"):
            with self.subTest(fault=fault):
                groups = deepcopy(observed)
                group = groups[0]
                a, b = group["clusters"]
                if fault == "missing":
                    groups.clear()
                elif fault == "conflicting":
                    groups.append(deepcopy(group))
                    groups[-1]["bnpcName"]["id"]["value"] += 1
                elif fault == "far":
                    b["centroid"][0] += 100
                elif fault == "reused":
                    b["observationIds"][0] = a["observationIds"][0]
                elif fault == "unverified":
                    group["bnpcBase"]["rowInTcSheet"] = False
                else:
                    group["bnpcName"]["tcName"]["value"] = ""
                with self.assertRaises(ValueError):
                    dt._observations(kill, 1191, groups, 13111, "雷靈")
        with patch.object(batch, "read", side_effect=FileNotFoundError):
            self.assertIsNone(dt.bind(ctx, route))

    def test_drift_in_one_stage_leaves_every_block_intact(self):
        for q in (70405, 70465):
            ctx, original = source(q)
            for fault in ("listener", "hook", "scene", "model-target", "report"):
                with self.subTest(q=q, fault=fault):
                    changed = dict(ctx, **{k: deepcopy(ctx[k]) for k in ("definition", "raw", "story")})
                    route = deepcopy(original)
                    if fault == "listener":
                        changed["story"]["objectives"]["sequences"][4]["listeners"][1]["id"] += 1
                    elif fault == "hook":
                        changed["raw"]["hooks"]["IsAnnounce"]["steps"].clear()
                    elif fault == "scene":
                        changed["raw"]["scenes"][50 if q == 70405 else 18]["steps"].clear()
                    elif fault == "model-target":
                        changed["definition"]["steps"][4]["kills"][0]["placement"]["levelRows"][0]["levelObject"] += 1
                    else:
                        route[-1]["sites"][0]["actor"] += 1
                    before = deepcopy(route)
                    self.assertIsNone(dt.bind(changed, route))
                    self.assertEqual(route, before)
        for q in (70404, 70422, 70449, 70467, 70486, 70487):
            self.assertIsNone(dt.bind({"id": q}, []))
            self.assertFalse(dt.matches({"id": q}, {"seq": 4, "op": "kill"}))


if __name__ == "__main__":
    unittest.main()
