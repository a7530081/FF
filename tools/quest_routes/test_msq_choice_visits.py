"""Offline checks for guarded contacts and arrival films. No game launch."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_choice_visits as visits
import msq_sites as sites
from msq_steps import make_steps


def source(q):
    ctx = batch.context(batch.ROOT, q)
    return ctx, [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)]


class ChoiceVisits(unittest.TestCase):
    def test_route_scope_and_gates(self):
        for q, changes, i, actor, instance, zone, hint, pop, film in (
            (68681, [1, 3, 255], 1, 1024974, 7226675, 744, 7603486, 7593274, 6),
            (69988, [2, 3], 3, 1039847, 8959190, 960, 8981043, 8959206, 45),
            (70286, [1, 2, 4], 2, 1030533, 8049587, 844, 9939865, 9932159, 9),
            (70448, [1, 2, 3, 4], 2, 1047484, 10465666, 1190, 10467408, 10434585, 5),
            (70780, [2, 3, 4], 4, 1047501, 10602750, 1170, 11067017, 11039847, 8),
        ):
            with self.subTest(q=q):
                ctx, base = source(q)
                snapshot = deepcopy(base)
                route = visits.bind(ctx, base)
                self.assertIsNotNone(route)
                self.assertEqual(snapshot, base)
                self.assertEqual(changes, [v["seq"] for v, old in zip(route, base, strict=True) if v != old])
                self.assertEqual(changes, [v["seq"] for v in route if visits.matches(ctx, v)])
                self.assertFalse(any(v["block"] for v in route) or batch.unbound_content(ctx, route))
                self.assertEqual(route[i]["op"], "arrival")
                entry, gate = route[i]["sites"][0], route[i]["departure"]
                self.assertEqual((entry["actor"], entry["territory"], entry["instance"]), (5020000, zone, hint))
                self.assertEqual(entry["scenes"], [film])
                self.assertEqual(entry["clips"], [film])
                self.assertFalse(entry["fade"] or "move" in entry)
                self.assertEqual((gate["actor"], gate["instance"], gate["scenes"]), (actor, instance, [film+1]))
                self.assertEqual((gate["move"]["territory"], gate["move"]["pop"]), (zone, pop))
                self.assertNotEqual(gate["move"]["position"], entry["position"])
                self.assertFalse(gate["clips"] or "prompt" in gate)
                self.assertIsNone(visits.bind(ctx, route))

    def test_decline_is_distinct_from_an_entry_gate(self):
        for q, seq, n in ((69988, 2, 22), (70286, 1, 7), (70780, 3, 6)):
            ctx, base = source(q)
            route = visits.bind(ctx, base)
            site = route[seq]["sites"][0]
            self.assertEqual((site["prompt"], site["fade"], site["scenes"]), ("normal", True, [n]))
            self.assertEqual(site["move"], route[seq+1]["departure"]["move"])
            changed = deepcopy(route[seq])
            del changed["sites"][0]["prompt"]
            self.assertFalse(visits.matches(ctx, changed))
            modified = dict(ctx, raw=deepcopy(ctx["raw"]))
            cancel = next(v for v in sites._script(modified)[n] if v["method"] == "CancelEventScene")
            cancel["condition"] = "ret#5 == true"
            self.assertIsNone(visits.bind(modified, base))

    def test_enclave_return_and_meeting(self):
        ctx, base = source(68681)
        route = visits.bind(ctx, base)
        dock = route[3]["sites"][0]
        self.assertEqual((dock["scenes"], dock["territory"]), ([14], 759))
        self.assertFalse("move" in dock or "prompt" in dock)
        report, gate = route[-1]["sites"][0], route[-1]["departure"]
        self.assertEqual((report["scenes"], report["clips"], report["rewardScene"]), ([21, 22], [22], 22))
        self.assertEqual((gate["scenes"], gate["move"]["pop"], gate["fade"]), ([28], 7226900, False))
        changed = deepcopy(route[-1])
        changed["departure"]["move"] = route[1]["departure"]["move"]
        self.assertFalse(visits.matches(ctx, changed))
        self.assertFalse(visits.matches(ctx, base[-1]))

    def test_preceding_dialogues_and_film_landings(self):
        for q, order, pop in ((70448, [11, 12], 10434589), (70286, [15, 16], 9940078)):
            ctx, base = source(q)
            route = visits.bind(ctx, base)
            site = route[4]["sites"][0]
            self.assertEqual((site["scenes"], site["clips"], site["move"]["pop"]), (order, order[1:], pop))
            if q == 70448:
                self.assertEqual(route[1]["sites"][0]["scenes"], [2, 3])
                self.assertEqual(route[1]["sites"][0]["move"], route[2]["departure"]["move"])
                self.assertEqual(route[3]["sites"][0]["scenes"], [8])
                self.assertNotIn("prompt", route[3]["sites"][0])
            else:
                self.assertEqual(route[-1], base[-1])
                self.assertEqual(route[-1]["sites"][0]["clips"], [22])

    def test_seat_keeps_conditional_dialogue_and_separate_report(self):
        ctx, base = source(70780)
        route = visits.bind(ctx, base)
        seat = route[2]["sites"][0]
        self.assertEqual((route[2]["op"], seat["actor"], seat["instance"], seat["scenes"]),
                         ("interact", 2014470, 11039686, [4]))
        self.assertNotIn("prompt", seat)
        self.assertEqual(route[-1], base[-1])
        self.assertEqual(route[-1]["sites"][0]["territory"], 1207)
        modified = dict(ctx, raw=deepcopy(ctx["raw"]))
        calls = sites._script(modified)[4]
        next(v for v in calls if v["method"] == "table.insert").pop("condition")
        self.assertIsNone(visits.bind(modified, base))

    def test_refuse_altered_movement_or_missing_territory_guard(self):
        ctx, base = source(69988)
        route = visits.bind(ctx, base)
        for field, value in (("clips", []), ("scenes", [46]), ("actor", 1039847), ("fade", 0)):
            altered = deepcopy(route[3])
            altered["sites"][0][field] = value
            self.assertFalse(visits.matches(ctx, altered))
        rows = visits.landing.review_pops(ctx)
        rows[8959206]["pin"] = (960, 8981043, "level", (0, 0, 0), 0)
        with patch.object(visits.landing, "review_pops", return_value=rows):
            self.assertIsNone(visits.bind(ctx, base))
        modified = dict(ctx, raw=deepcopy(ctx["raw"]))
        hooks = modified["raw"]["hooks"]["IsAcceptEvent"]["steps"]
        guard = next(v for v in hooks if "GetCurrentTerritoryType" in v.get("condition", ""))
        guard["args"] = [False]
        self.assertIsNone(visits.bind(modified, base))

    def test_exact_resident_flags_then_unconditional_menu(self):
        ctx, base = source(70903)
        before = deepcopy(base)
        route = visits.bind(ctx, base)
        self.assertEqual(base, before)
        self.assertEqual([s["seq"] for s in route if visits.matches(ctx, s)], [2, 3, 4])
        self.assertFalse(batch.unbound_content(ctx, route) or any(s["block"] for s in route))
        contacts = route[2]
        self.assertEqual(contacts["counter"], "UI8AH")
        self.assertEqual([(s["instance"], s["flag"], s["scenes"]) for s in contacts["sites"]],
                         [(11860385, "UI8BL", [7]), (11860386, "UI8AL", [9]), (11860387, "UI8BH", [11])])
        menu, arrival = route[3]["sites"][0], route[4]["sites"][0]
        self.assertNotIn("prompt", menu)
        self.assertEqual((menu["scenes"], menu["move"]["pop"]), ([14], 11860530))
        self.assertNotIn("departure", route[4])
        self.assertEqual((arrival["territory"], arrival["instance"], arrival["clips"]), (1186, 11860531, [18]))
        for change in (dict(flag="UI8AL"), dict(scenes=[8])):
            stale = deepcopy(contacts)
            stale["sites"][0].update(change)
            self.assertFalse(visits.matches(ctx, stale))

    def test_transfer_is_opt_in_and_requires_two_real_arrivals(self):
        ctx, base = source(68012)
        before = deepcopy(base)
        self.assertIsNone(visits.bind(ctx, base))
        route = visits.bind_transfer(ctx, base)
        self.assertIsNotNone(route)
        self.assertEqual(before, base)
        self.assertFalse(batch.unbound_content(ctx, route) or any(s["block"] for s in route))
        self.assertEqual([v["op"] for v in route], ["accept", "arrival", "talk", "arrival", "complete"])
        room, pier, coast = (v["sites"][0] for v in route[1:4])
        self.assertEqual((room["territory"], room["instance"], room["scenes"], room["fade"], room["clips"]),
                         (639, 6938724, [8], True, []))
        self.assertNotIn("departure", route[1])
        self.assertNotIn("move", route[0]["sites"][0])
        self.assertEqual((room["move"]["territory"], room["move"]["pop"]), (628, 6938534))
        self.assertEqual((pier["actor"], pier["instance"], pier["scenes"], pier["prompt"]),
                         (1020485, 6843924, [10], "direct"))
        self.assertFalse(pier["fade"] or pier["clips"])
        self.assertEqual((pier["move"]["territory"], pier["move"]["pop"]), (613, 6881549))
        self.assertEqual((coast["territory"], coast["instance"], coast["clips"]), (613, 6881550, [18]))
        self.assertIsNone(visits.bind_transfer(ctx, route))
        self.assertIsNone(visits.bind_transfer(dict(ctx, id=70903), base))
        modified = dict(ctx, raw=deepcopy(ctx["raw"]))
        cancel = next(v for v in sites._script(modified)[10] if v["method"] == "CancelEventScene")
        cancel["condition"] = "not (ret#18 == 2)"
        self.assertIsNone(visits.bind_transfer(modified, base))

    def test_no_synthesized_second_warp(self):
        ctx, base = source(69974)
        self.assertIsNone(visits.bind(ctx, base))
        self.assertFalse(visits.matches(ctx, base[-1]))


if __name__ == "__main__":
    unittest.main()
