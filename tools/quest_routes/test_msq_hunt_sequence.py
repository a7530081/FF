"""Offline tests for the two 69171 trigger groups and their refusal cases."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from msq_batch import ROOT, context, validate_stage, unbound_content
from msq_hunt_sequence import bind, matches
from msq_sites import make_offer, make_report
from msq_steps import make_steps


def source():
    ctx = context(ROOT, 69171)
    return ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)]


class HuntSequence(unittest.TestCase):
    def test_triggered_groups(self):
        ctx, route = source()
        before = deepcopy(route)
        result = bind(ctx, route)
        self.assertIsNotNone(result)
        self.assertEqual(route, before)
        self.assertFalse(unbound_content(ctx, result))
        self.assertEqual(result[:2] + result[4:], route[:2] + route[4:])
        self.assertEqual(result[4]["sites"][0]["clips"], [17])
        script = Counter(v["scene"] for v in ctx["raw"]["scenes"])
        for seq, obj, instance, pair, field, enemies in (
            (2, 2010094, 7943544, [5, 6], "UI8AL", [(10862, 7943546, 8430, 2524)]),
            (3, 2010095, 7943545, [10, 11], "", [(10863, 7943548, 8431, 2560), (10864, 7943549, 8432, 2686)]),
        ):
            stage = result[seq]
            self.assertTrue(matches(ctx, stage))
            validate_stage(ctx["definition"]["steps"][seq], stage, script, verified_hunt=stage)
            trigger, = stage["triggers"]
            self.assertEqual((trigger["actor"], trigger["instance"], trigger["scenes"]), (obj, instance, pair))
            self.assertNotIn("eventAction", trigger)
            self.assertNotIn("huntGroupCounter", stage)
            self.assertEqual([(s["actor"], s["instance"], s["enemy"]["nameId"], s["enemy"]["model"])
                              for s in stage["sites"]], enemies)
            for s in stage["sites"]:
                e = s["enemy"]
                self.assertEqual((e["range"], e["center"], e["scene"], e["counter"], e["wave"]),
                                 (instance, trigger["position"], pair[1], field, 1))

    def test_reject_missing_extra_or_swapped_actors_and_triggers(self):
        ctx, route = source()
        result = bind(ctx, route)
        first, second = result[2:4]
        for change in (dict(sites=second["sites"][:1]), dict(sites=second["sites"][::-1]),
                       dict(sites=second["sites"] + first["sites"]), dict(triggers=first["triggers"]),
                       dict(seq=2), dict(huntGroupCounter="UI8AH")):
            self.assertFalse(matches(ctx, dict(second, **change)))
        for change in (dict(scene=6), dict(counter="UI8AL"), dict(wave=2), dict(nameId=8430), dict(model=0)):
            altered = deepcopy(second)
            altered["sites"][0]["enemy"].update(change)
            self.assertFalse(matches(ctx, altered))
        self.assertIsNone(bind(ctx, result))

    def test_do_not_enable_either_encounter_after_drift(self):
        for mutation in ("owner", "name", "point", "movie", "hook", "action"):
            with self.subTest(mutation=mutation):
                ctx, route = source()
                step = ctx["definition"]["steps"][3]
                if mutation == "owner":
                    ctx["raw"]["scenes"][13]["steps"][0]["condition"] = ""
                elif mutation == "name":
                    step["kills"][1]["nameStatus"] = "ambiguous"
                elif mutation == "point":
                    step["kills"][0]["placement"]["levelRows"][0]["levelRow"] += 1
                elif mutation == "movie":
                    route[4]["sites"][0]["clips"] = []
                elif mutation == "hook":
                    ctx["raw"]["hooks"]["IsAnnounce"]["steps"].clear()
                else:
                    ctx["raw"]["defines"]["EVENTACTION0"]["value"] = 1
                original = deepcopy(route)
                self.assertIsNone(bind(ctx, route))
                self.assertEqual(route, original)

    def test_exclude_unknown_names_models_and_unbound_movies(self):
        for q in (68078, 69924, 67147):
            self.assertIsNone(bind({"id": q}, []))
            self.assertFalse(matches({"id": q}, {"op": "kill", "seq": 2}))


if __name__ == "__main__":
    unittest.main()
