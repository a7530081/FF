"""Isolated perturbations of the supplied quest and client scene witnesses."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_passage as passage
import msq_dialogue_evidence as evidence


def witness(q):
    ctx = batch.context(batch.ROOT, q)
    sites, middle, _ = batch.providers()
    stages = [sites.make_offer(ctx), *middle.make_steps(ctx), sites.make_report(ctx)]
    return ctx, stages


class PassageTests(unittest.TestCase):
    def test_harbour_prompts_and_arrival_receipts(self):
        for q, seq, gate, pop, marker, scenes, clips, finish in (
            (67135, 1, 5, 5866506, 5866511, [3, 4], [3], None),
            (69917, 2, 10, 4081378, 9033359, [9], [], 8538503),
            (69893, 2, 14, 8927135, 8927140, [13], [13], None),
        ):
            with self.subTest(q=q):
                ctx, stages = witness(q)
                original = deepcopy(stages)
                route = passage.resolve(ctx, stages, seq)
                self.assertEqual(stages, original)
                self.assertIsNotNone(route)
                stage = route[seq]
                dep, dest = stage["departure"], stage["sites"][0]
                port = (1038570, 8927037) if q == 69893 else (1001029, 4054953)
                self.assertEqual((dep["actor"], dep["instance"], dep["territory"]), (*port, 129))
                self.assertEqual((dep["scenes"], dep["clips"], dep["fade"]), ([gate], [], q != 67135))
                self.assertEqual((dep["move"]["pop"], dep["move"]["territory"]), (pop, dest["territory"]))
                self.assertEqual((dest["actor"], dest["instance"], dest["territory"]),
                                 (5020000, marker, 962 if q == 69893 else 198))
                self.assertEqual((dest["scenes"], dest["clips"], dest["fade"]), (scenes, clips, q != 69893))
                self.assertEqual(dest.get("move", {}).get("pop"), finish)
                if finish:
                    self.assertEqual(dest["move"]["territory"], 129)
                compiled = batch.compile_row(ctx, batch.providers())["steps"]
                self.assertEqual(compiled[seq], stage)
                self.assertFalse(any(x["block"] for x in compiled))
                self.assertFalse(batch.unbound_content(ctx, compiled))
                if q == 69893:
                    self.assertEqual(compiled[1]["sites"][0]["scenes"], [3, 4])
                    self.assertEqual(compiled[1]["sites"][0]["clips"], [4])

    def test_ferry_requires_the_first_movie(self):
        ctx, _ = witness(69893)
        film, = (v for v in ctx["raw"]["scenes"] if v["scene"] == 4)
        next(v for v in film["steps"] if v["method"] == "PlayCutScene")["cutsceneIds"] = [999]
        row = batch.compile_row(ctx, batch.providers())
        self.assertEqual(row["steps"][2]["block"], "objective-unknown")

    def test_harbour_ambiguity_keeps_objective_closed(self):
        for q, seq, n in ((67135, 1, 4), (69917, 2, 9), (69893, 2, 13)):
            ctx, stages = witness(q)
            changes = [
                lambda c, s, h: s[seq-1]["sites"][0].update(territory=198),
                lambda c, s, h: s[-1]["sites"][0].update(actor=1001029),
                lambda c, s, h: c["definition"]["steps"][seq]["targetEnpc"][0].update(levelRow=1),
                lambda c, s, h: c["definition"]["steps"][seq]["areaRows"][0].update(levelRow=1),
                lambda c, s, h: c["definition"]["steps"][seq]["counters"][0].update(var="UI8CH"),
                lambda c, s, h: c["raw"]["hooks"]["IsAnnounce"].update(steps=[]),
                lambda c, s, h: c["raw"]["hooks"]["IsAcceptEvent"].update(steps=[]),
                lambda c, s, h: c["raw"]["hooks"]["GetTodoArgs"].update(steps=[]),
                lambda c, s, h: c["dispatch"]["e28"]["crossCheck"].update(conflicts=[{}]),
                lambda c, s, h: c["dispatch"]["interactions"].append(dict(
                    sequence=255, actor={"id": 1}, playPlan=[{"scene": n+1}])),
                lambda c, s, h: h[n][-1].update(args=[1]),
                lambda c, s, h: h[n+1][-2].update(args=[True]),
                lambda c, s, h: next(x for x in h[n+1] if x["method"] == "YesNo").update(method="Talk"),
            ]
            if q == 67135:
                changes += [
                    lambda c, s, h: c["raw"]["defines"]["Ncut_heavna20110"].update(value=800),
                    lambda c, s, h: h[3][1].update(cutsceneIds=[800]),
                    lambda c, s, h: h[7][0].update(method="Warp"),
                    lambda c, s, h: c["dispatch"].update(unusedScenes=[]),
                ]
            elif q == 69917:
                changes += [
                    lambda c, s, h: h[9][442].update(actor="target"),
                    lambda c, s, h: h[9][351].update(method="YesNo"),
                    lambda c, s, h: h[10][8].update(condition="ret#7 == false"),
                    lambda c, s, h: c["story"]["content"]["popRanges"].pop(),
                    lambda c, s, h: c["story"]["objectives"]["sequences"][-1]["listeners"].pop(),
                ]
            else:
                changes += [
                    lambda c, s, h: c["dispatch"].update(noScene=[]),
                    lambda c, s, h: h[13][4].update(cutsceneIds=[2594]),
                    lambda c, s, h: h[14][2].update(condition="ret#0 == false"),
                    lambda c, s, h: c["story"]["objectives"]["todos"][1]["levelDetails"][1].update(object=1001029),
                ]
            for change in changes:
                with self.subTest(q=q, line=change.__code__.co_firstlineno):
                    alt = dict(ctx, **{k: deepcopy(ctx[k]) for k in ("story", "definition", "raw", "dispatch")})
                    test = deepcopy(stages)
                    handlers = {x["scene"]:x["steps"] for x in alt["raw"]["scenes"]}
                    change(alt, test, handlers)
                    self.assertIsNone(passage.resolve(alt, test, seq))

    def test_five_contacts(self):
        for q, gate, movie, pop, end in [
                (68008, 14, 13, 6843443, None),
                (68860, 9, 8, 7926739, None),
                (70401, 9, 8, 10312802, None),
                (70407, 9, 8, 10265410, 10265411),
                (70469, 8, 7, 10413042, 10465686)]:
            with self.subTest(q=q):
                ctx, stages = witness(q)
                old = deepcopy(stages)
                route = passage.resolve(ctx, stages, 2)
                self.assertEqual(old, stages)
                self.assertEqual(route, batch.compile_row(ctx, batch.providers())["steps"])
                self.assertFalse(batch.unbound_content(ctx, route))
                entry = route[2]
                departure = entry["departure"]
                self.assertEqual(departure["scenes"], [gate])
                self.assertEqual(entry["sites"][0]["clips"], [movie])
                self.assertEqual(departure["move"]["pop"], pop)
                self.assertEqual(route[-1]["sites"][0].get("move", {}).get("pop"), end)
                self.assertNotEqual(departure["territory"], departure["move"]["territory"])
                self.assertEqual(departure["move"]["territory"], entry["sites"][0]["territory"])

    def test_wrong_source_missing_hook_and_cancel(self):
        for q in (68008, 68860, 70401, 70407, 70469):
            ctx, stages = witness(q)
            good = passage.resolve(ctx, stages, 2)
            gate = good[2]["departure"]["scenes"][0]
            for failure in ("marker","trigger","cancel","movie","sequence","order","owner","destination"):
                with self.subTest(q=q, failure=failure):
                    alt = dict(ctx, **{k:deepcopy(ctx[k]) for k in ("definition","story","raw","dispatch")})
                    test = deepcopy(stages)
                    raw = alt["raw"]
                    if failure == "marker":
                        alt["definition"]["steps"][2]["areaRows"][0]["territoryId"] += 1
                    elif failure == "trigger":
                        raw["hooks"]["IsAcceptEvent"]["steps"] = []
                    elif failure == "cancel":
                        row, = (s for s in raw["scenes"] if s["scene"] == gate)
                        next(s for s in row["steps"] if s["method"] == "return")["args"] = [False]
                    elif failure == "movie":
                        row, = (s for s in raw["scenes"] if s["scene"] == gate-1)
                        next(s for s in row["steps"] if s["method"] == "PlayCutScene")["cutsceneIds"] = [123]
                    elif failure == "sequence":
                        test[2]["seq"] += 1
                    elif failure == "order":
                        alt["dispatch"]["e28"]["crossCheck"]["listenerOrder"] = []
                    elif failure == "owner":
                        alt["dispatch"]["interactions"].append(dict(sequence=255,actor={"id":999},
                                                                    playPlan=[{"scene":gate}]))
                    elif failure == "destination":
                        test[3]["sites"][0]["territory"] += 1
                    self.assertIsNone(passage.resolve(alt,test,2))

    def test_invalid_published_shape(self):
        ctx, _ = witness(70401)
        from collections import Counter
        script = Counter(r["scene"] for r in ctx["raw"]["scenes"])
        st = batch.compile_row(ctx,batch.providers())["steps"][2]
        for key, val in (("territory",1), ("pop",0), ("yaw",float("inf")), ("position",[0,1,float("nan")])):
            alt = deepcopy(st)
            alt["departure"]["move"][key] = val
            with self.assertRaises((ValueError, RuntimeError)):
                batch.validate_stage(ctx["definition"]["steps"][2],alt,script)

    def test_followups_require_unowned_film_and_both_neighbours(self):
        for q, seq, n in ((69154,2,8),(69310,2,7),(70432,4,22)):
            ctx, stages = witness(q)
            stages = batch.compile_row(ctx,batch.providers())["steps"]
            st = deepcopy(stages)
            site = st[seq]["sites"][0]
            self.assertEqual(site["clips"], [n])
            site["scenes"].pop()
            site["clips"] = []
            self.assertEqual(evidence.bind_movie_tail(ctx, st), stages)
            for failure in ("dialogue", "actor", "claimed", "branch", "films"):
                with self.subTest(q=q, failure=failure):
                    alt = dict(ctx, raw=deepcopy(ctx["raw"]), dispatch=deepcopy(ctx["dispatch"]))
                    rows = {v["scene"]:v["steps"] for v in alt["raw"]["scenes"]}
                    if failure == "dialogue":
                        next(v for v in rows[n+1] if v["method"] == "Talk")["speakerKey"] = "OTHER"
                    elif failure == "actor":
                        next(v for v in alt["dispatch"]["interactions"] if v["sequence"] == seq)["actor"]["id"] += 1
                    elif failure == "claimed":
                        alt["dispatch"]["unusedScenes"] = []
                    elif failure == "branch":
                        rows[n][1]["condition"] = "ret#1"
                    elif failure == "films":
                        next(v for v in rows[n] if v["method"] == "PlayCutScene")["cutsceneIds"] = [19]
                    self.assertIsNone(evidence.bind_movie_tail(alt, st))
        ctx, stages = witness(69302)
        self.assertIsNone(evidence.bind_movie_tail(ctx, stages))


if __name__ == "__main__":
    unittest.main()
