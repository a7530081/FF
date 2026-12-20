"""Original TC records and isolated mutations of the search evidence."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from msq_batch import ROOT, context
from msq_search_contact import resolve


def sample(q, seq=2):
    ctx = context(ROOT, q)
    steps = ctx["definition"]["steps"]
    return ctx, steps[seq], steps[seq + 1]["seq"]


def search(ctx, step, following):
    return resolve(ctx, step, following, "special-objective")


class SearchContact(unittest.TestCase):
    def test_reviewed_sites(self):
        for q, seq, zone, expected in (
            (68004, 2, 351, [(1020499, 6847856, [6], []), (1020528, 6847861, [8], []),
                             (1020529, 6847858, [10], [])]),
            (68038, 1, 622, [(1020279, 6798911, [5], [5])]),
            (69991, 2, 960, [(1040306, 8959453, [11], [11])]),
        ):
            with self.subTest(q=q):
                ctx, step, following = sample(q, seq)
                before = repr((step, ctx["raw"], ctx["dispatch"]))
                result = search(ctx, step, following)
                self.assertEqual((result["seq"], result["op"], result["block"]), (seq, "talk", ""))
                self.assertEqual([(v["actor"], v["instance"], v["scenes"], v["clips"]) for v in result["sites"]],
                                 expected)
                self.assertEqual(result.get("counter"), "UI8AL" if q == 68004 else None)
                for site in result["sites"]:
                    self.assertEqual(site["territory"], zone)
                    self.assertNotEqual(site["position"], step["areaRows"][0]["position"])
                self.assertEqual(before, repr((step, ctx["raw"], ctx["dispatch"])))
                self.assertIsNone(search(ctx, step, 4))
                self.assertIsNone(resolve(ctx, step, following, "objective-quantity"))

    def test_no_missing_actions_or_guessed_contacts(self):
        for q in (68029, 69156, 69902):
            self.assertIsNone(search(*sample(q)))
        for q, seq in ((68004, 2), (68038, 1), (69991, 2)):
            for key, value in (("actionIds", [1]), ("alsoTypes", ["emote"]), ("eventItem", 1),
                               ("questBattleId", 1), ("followAreas", [1])):
                with self.subTest(q=q, key=key):
                    ctx, step, following = sample(q, seq)
                    step[key] = value
                    self.assertIsNone(search(ctx, step, following))

    def test_room_needs_all_first_speeches_and_actual_instances(self):
        for bad in ("count", "hint", "order", "repeat", "speaker", "actor", "layout", "branch"):
            with self.subTest(bad=bad):
                ctx, step, following = sample(68004)
                raw = ctx["raw"]
                if bad == "count":
                    step["counters"][0]["max"] = 2
                if bad == "hint":
                    step["areaRows"][1]["levelRow"] += 1
                if bad == "order":
                    step["interactions"][0]["headScene"] = 6
                if bad == "repeat":
                    next(v for v in raw["scenes"][7]["steps"] if v["kind"] == "talk")["text"] += "!"
                if bad == "speaker":
                    next(v for v in raw["scenes"][8]["steps"] if v["kind"] == "talk")["speakerKey"] = "HOMEI"
                if bad == "actor":
                    step["targetEnpc"][0]["enpcBaseId"] = 1020528
                if bad == "layout":
                    step["targetEnpc"][1]["position"][0] += 1
                if bad == "branch":
                    next(v for v in raw["hooks"]["IsAnnounce"]["steps"] if "3 <=" in v.get("condition", ""))["args"] = [True]
                self.assertIsNone(search(ctx, step, following))

    def test_single_movie_requires_independent_evidence(self):
        for q, seq, n in ((68038, 1, 5), (69991, 2, 11)):
            for bad in ("hook", "actor", "count", "radius", "duplicate", "script", "movie", "result", "neighbor",
                        "declaration", "pin", "guard", "extra"):
                with self.subTest(q=q, bad=bad):
                    ctx, step, following = sample(q, seq)
                    raw, d = ctx["raw"], ctx["dispatch"]
                    calls = raw["scenes"][n]["steps"]
                    if bad == "hook":
                        raw["hooks"]["IsAcceptEvent"]["steps"][0]["condition"] = (
                            f"p1:GetQuestSequence(p0:GetQuestId()) == SEQ_{seq} and p3 == ACTOR0")
                    if bad == "actor":
                        step["targetEnpc"][0]["enpcBaseId"] += 1
                    if bad == "count":
                        step["todos"][0]["qty"] = 2
                    if bad == "radius":
                        step["areaRows"][0]["radius"] = 0
                    if bad == "duplicate":
                        step["targetEnpc"] *= 2
                    if bad == "script":
                        calls[1]["method"] = "LoadMovePosition"
                    if bad == "movie":
                        calls[1]["cutsceneIds"][0] += 1
                    if bad == "result":
                        calls[-1]["args"] = [True]
                    if bad == "neighbor":
                        next(v for v in d["interactions"] if v["headScene"] == n + 1)["sequence"] = seq
                    if bad == "declaration":
                        ctx["story"]["cutscenes"][0]["cutsceneId"] += 1
                    if bad == "pin":
                        step["interactions"][0]["pinned"] = seq != 1
                    if bad == "guard":
                        raw["hooks"]["IsQualified"] = {"steps": []}
                    if bad == "extra":
                        d["e28"]["crossCheck"]["listenerOrder"].append(dict(sequence=seq, actorDefine="ACTOR0"))
                    self.assertIsNone(search(ctx, step, following))

    def test_unpinned_dragon_requires_repeat_and_anchor(self):
        for n in (2, 9, 10, 12):
            with self.subTest(n=n):
                ctx, step, following = sample(69991)
                speak = next(v for v in ctx["raw"]["scenes"][n]["steps"] if v["kind"] == "talk")
                speak["speakerKey"] = "WRONG"
                self.assertIsNone(search(ctx, step, following))


if __name__ == "__main__":
    unittest.main()
