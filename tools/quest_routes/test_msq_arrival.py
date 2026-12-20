"""Focused checks for the chapter arrival compiler, including wrong duty-like evidence."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_arrival as arrival


class ArrivalEvidence(unittest.TestCase):
    def test_territory_events_have_one_hook_and_a_map_change(self):
        for q, zone in ((67145, 398), (67782, 433), (67983, 635), (67991, 620), (68027, 614),
                        (68070, 620), (68084, 621), (68166, 622), (68858, 844), (69599, 351)):
            with self.subTest(q=q):
                row = batch.compile_row(batch.context(batch.ROOT, q), batch.providers())
                self.assertFalse(any(s["block"] for s in row["steps"]))
                step, = [s for s in row["steps"] if s["op"] == "arrival"]
                site, = step["sites"]
                self.assertEqual((site["actor"], site["territory"], site["scenes"]),
                                 (arrival.LISTENER, zone, site["clips"]))
                self.assertNotEqual(row["steps"][step["seq"]-1]["sites"][0]["territory"], zone)

    def test_movie_or_listener_alone_is_not_a_clear(self):
        ctx = batch.context(batch.ROOT, 68027)
        for alter in (
            lambda c: c["story"]["content"]["territoryParams"][0].update(territoryId=999),
            lambda c: c["raw"]["hooks"]["IsAcceptEvent"].update(steps=[]),
            lambda c: c["definition"]["steps"][1]["areaRows"][0].update(levelRow=1),
            lambda c: c["definition"]["steps"][1].update(questBattleId=1),
            lambda c: c["definition"]["steps"][1].update(kinds=["talk", "zone-arrival"]),
            lambda c: c["story"]["objectives"]["todos"][0].update(qty=2),
            lambda c: c["dispatch"]["e28"]["crossCheck"].update(orderConsistent=False),
            lambda c: next(d for d in c["dispatch"]["interactions"] if d["headScene"] == 4)
                     ["scenes"][0]["cutscenes"].reverse(),
            lambda c: next(d for d in c["raw"]["scenes"] if d["scene"] == 4)["steps"]
                     .insert(-1, dict(method="Warp", args=[])),
        ):
            bad = deepcopy(ctx)
            alter(bad)
            self.assertIsNone(arrival.resolve(bad, bad["definition"]["steps"][1], 2, "objective-unknown"))


if __name__ == "__main__":
    unittest.main()
