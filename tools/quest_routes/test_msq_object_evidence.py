"""Offline checks for timed object pairs. No game, service or manifest writes."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from msq_batch import ROOT, context, unbound_content
from msq_dialogue_evidence import bind_movie_tail
from msq_steps import make_steps
from msq_object_evidence import resolve
from msq_sites import _zone_file, make_offer, make_report


def source(q, seq):
    ctx = context(ROOT, q)
    rows = ctx["definition"]["steps"]
    i, = (i for i, row in enumerate(rows) if row["seq"] == seq)
    return ctx, rows[i], rows[i+1]["seq"]


class TimedLookout(unittest.TestCase):
    def test_timers_and_consecutive_handlers(self):
        evidence = json.loads((ROOT / "work/codex/lookups/05-event-actions.json").read_bytes())
        times = {r["id"]: r["row"]["CastTime"] for r in evidence["declared_parameter_ids"] if r["row"]}
        for q, seq, action, duration, zone, counter, expected in (
            (65957, 3, 41, 10, 134, None, [(2005073, 5583562, [5, 6], True, None)]),
            (67154, 2, 50, 5, 400, "UI8AH", [(2005450, 5858214, [7, 8], False, "UI8BL"),
                                           (2005451, 5858215, [9, 10], False, "UI8AL"),
                                           (2005452, 5858216, [11, 12], False, "UI8BH")]),
        ):
            with self.subTest(quest=q):
                stage = resolve(*source(q, seq), "special-objective")
                self.assertEqual((stage["op"], stage["seq"], stage["block"], stage.get("counter")),
                                 ("wait", seq, "", counter))
                self.assertEqual(times[action], duration)
                self.assertEqual([(s["actor"], s["instance"], s["scenes"], s["fade"], s.get("flag"))
                                  for s in stage["sites"]], expected)
                for s in stage["sites"]:
                    self.assertEqual((s["kind"], s["territory"], s["eventAction"], s["clips"]),
                                     ("eobj", zone, action, []))

    def test_feather_retains_the_reaction_and_followup_movie(self):
        ctx, step, following = source(67995, 1)
        stage = resolve(ctx, step, following, "special-objective")
        self.assertEqual((stage["op"], stage["seq"], stage["block"]), ("wait", 1, ""))
        site, = stage["sites"]
        self.assertEqual((site["actor"], site["instance"], site["territory"], site["eventAction"],
                          site["scenes"], site["clips"], site["fade"]),
                         (2008684, 6943715, 620, 21, [3, 4, 5], [], True))
        stages = [make_offer(ctx), stage, make_steps(ctx)[1], make_report(ctx)]
        self.assertEqual(unbound_content(ctx, stages), "unbound-clip")
        route = bind_movie_tail(ctx, stages)
        self.assertEqual(unbound_content(ctx, route), "")
        follow, = route[2]["sites"]
        self.assertEqual((follow["actor"], follow["scenes"], follow["clips"]), (1020385, [13, 14], [14]))

    def test_feather_decoy_missing_dialogue_or_movie_is_closed(self):
        for bad in ("decoy", "reply", "movie", "timer"):
            with self.subTest(bad=bad):
                ctx, step, following = source(67995, 1)
                scenes = {v["scene"]: v["steps"] for v in ctx["raw"]["scenes"]}
                if bad == "decoy":
                    ctx["story"]["objectives"]["todos"][0]["targets"][0]["id"] = 2008066
                elif bad == "reply":
                    scenes[5].clear()
                elif bad == "movie":
                    scenes[14][1]["cutsceneIds"] = []
                else:
                    ctx["raw"]["defines"]["EVENTACTION0"]["value"] = 3
                self.assertIsNone(resolve(ctx, step, following, "special-objective"))

    def test_no_inferred_actions_minigames_or_inventory(self):
        for q, seq, reason in ((68821, 2, "special-objective"),
                               (68851, 1, "special-objective"), (70439, 5, "scene-target-count"),
                               (68843, 1, "objective-quantity")):
            with self.subTest(quest=q):
                self.assertIsNone(resolve(*source(q, seq), reason))

    def test_changed_evidence_is_closed(self):
        for q, seq, bad in ((65957, 3, "cast"), (65957, 3, "reaction"), (65957, 3, "fade"),
                            (67154, 2, "duplicate"), (67154, 2, "guard"), (67154, 2, "announce"),
                            (67154, 2, "count"), (67154, 2, "action"), (67154, 2, "missing"),
                            (67154, 2, "later"), (67154, 2, "area"), (67154, 2, "reply")):
            with self.subTest(quest=q, bad=bad):
                ctx, step, following = source(q, seq)
                raw, story = ctx["raw"], ctx["story"]
                calls = {h["scene"]: h["steps"] for h in raw["scenes"]}
                if bad == "cast":
                    step["eventAction"]["CastTime"] = 5
                elif bad == "reaction":
                    calls[6].pop(0)
                elif bad == "fade":
                    calls[6][-4]["method"] = "FadeIn"
                elif bad == "duplicate":
                    step["targetEobj"][1] = step["targetEobj"][0]
                elif bad in ("guard", "announce"):
                    hook = "IsAcceptEvent" if bad == "guard" else "IsAnnounce"
                    op = next(v for v in raw["hooks"][hook]["steps"] if "UI8BL" in v.get("condition", ""))
                    op["condition"] = op["condition"].replace("UI8BL", "UI8BH")
                elif bad == "count":
                    story["objectives"]["todos"][1]["qty"] = 2
                elif bad == "action":
                    raw["defines"]["EVENT_ACTION_LOOKOUT_MIDDLE"]["value"] = 41
                elif bad == "missing":
                    calls[12].clear()
                elif bad == "later":
                    following = 3
                elif bad == "area":
                    story["objectives"]["todos"][1]["levelDetails"][0]["position"][0] += 1000
                elif bad == "reply":
                    calls[10][-1]["args"] = [1]
                self.assertIsNone(resolve(ctx, step, following, "special-objective"))

    def test_unverified_speaker_location(self):
        ctx, step, following = source(67154, 2)
        table = json.loads(_zone_file(ctx, 400)[0].read_bytes())
        next(v for v in table["npcs"] if v["instanceId"] == 5858218)["position"][0] += 100
        with patch("msq_object_evidence._zone_file") as zone:
            zone.return_value[0].read_bytes.return_value = json.dumps(table).encode()
            self.assertIsNone(resolve(ctx, step, following, "special-objective"))


if __name__ == "__main__":
    unittest.main()
