"""Two territory-triggered conversations, checked against the four small quest records."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_arrival as arrival
import msq_batch as batch
from msq_steps import recover_single


def source(q, lane):
    file = f"{q}.json"
    folder = batch.QUESTS / f"e28-xdef-{lane}"
    return dict(id=q, lane=lane,
                story=batch.read(batch.ROOT, batch.STORY / "msq/quests" / file),
                raw=batch.read(batch.ROOT, batch.STORY / "scenes" / file),
                definition=batch.read(batch.ROOT, folder / file),
                dispatch=batch.read(batch.ROOT, folder / "scenes" / file))


class ArrivalTalk(unittest.TestCase):
    def test_territory_result_requires_hook_and_native_film(self):
        for q, zone, n, films in ((67168, 351, 2, [1038]), (67173, 433, 3, [851, 852])):
            ctx = source(q, "hw-2")
            step = ctx["definition"]["steps"][1]
            site, = arrival.resolve(ctx, step, 255, "content-result")["sites"]
            self.assertEqual((site["territory"], site["scenes"], site["clips"]), (zone, [n], [n]))
            event, = [v for v in ctx["dispatch"]["interactions"] if v["sequence"] == 1]
            self.assertEqual(event["scenes"][0]["cutscenes"], films)
            for path, key, value in (
                    (("raw", "hooks", "IsAcceptEvent"), "steps", []),
                    (("raw", "defines", "TERRITORYTYPE0"), "value", zone+1),
                    (("story", "content"), "instanceContent", [1]),
                    (("definition", "steps", 1), "eventRanges", [1]),
                    (("definition", "steps", 1), "contentKind", "duty"),
                    (("definition", "steps", 1, "areaRows", 0), "levelId", 123),
                    (("definition", "steps", 1, "todos", 0), "counterMax", 3),
                    (("dispatch",), "questBattleIds", [1]),
                    (("dispatch",), "unassignedBranches", [2]),
                    (("definition", "cutscenes", 0), "cutsceneId", 99999)):
                bad = deepcopy(ctx)
                where = bad
                for field in path:
                    where = where[field]
                where[key] = value
                with self.subTest(q=q, key=key):
                    self.assertIsNone(arrival.resolve(bad, bad["definition"]["steps"][1], 255, "content-result"))

    def test_territory_dialogue_has_no_movie_acknowledgement(self):
        for q, lane, seq, zone, level, n, pos in (
            (67882, "hw-4", 4, 212, 6446152, 15, [1.017, -11.337, 0.783]),
            (68062, "sb-3", 1, 639, 6994561, 6, [0.005, 0.0, -2.141]),
        ):
            with self.subTest(q=q):
                ctx = source(q, lane)
                step = ctx["definition"]["steps"][seq]
                stage = arrival.resolve(ctx, step, seq + 1, "objective-unknown")
                self.assertEqual(stage, dict(seq=seq, op="arrival", block="", sites=[
                    dict(kind="arrival", actor=5020000, instance=level, territory=zone,
                         position=pos, scenes=[n], clips=[], fade=True)]))
                script = Counter(s["scene"] for s in ctx["raw"]["scenes"])
                batch.validate_stage(step, stage, script)
                for change in (dict(clips=[n]), dict(fade=False), dict(actor=5010000), dict(territory=129)):
                    bad = deepcopy(stage)
                    bad["sites"][0].update(change)
                    with self.assertRaises(ValueError):
                        batch.validate_stage(step, bad, script)
                self.assertIsNone(arrival.resolve(ctx, step, 255, "objective-unknown"))
                self.assertIsNone(arrival.resolve(ctx, step, seq + 1, "special-objective"))

    def test_reject_changed_evidence(self):
        for q, lane, seq, n in ((67882, "hw-4", 4, 15), (68062, "sb-3", 1, 6)):
            original = source(q, lane)
            for alter in (
                lambda c, s, e, ops: c["story"]["objectives"]["sequences"][seq]["listeners"][0].update(uint8A=1),
                lambda c, s, e, ops: c["story"]["objectives"]["todos"][seq-1]["levelDetails"][0].update(mapId=1),
                lambda c, s, e, ops: c["definition"]["steps"][seq-1]["targetEnpc"][0].update(
                    territoryId=s["areaRows"][0]["territoryId"]),
                lambda c, s, e, ops: c["raw"]["defines"]["TERRITORYTYPE0"].update(value=1),
                lambda c, s, e, ops: c["raw"]["defines"]["LOC_ACTOR3"].update(value=1010001),
                lambda c, s, e, ops: c["raw"]["decode"]["stats"].update(unknown_ops=1),
                lambda c, s, e, ops: c["raw"]["hooks"]["IsAnnounce"].update(steps=[]),
                lambda c, s, e, ops: c["raw"]["hooks"]["IsAcceptEvent"].update(steps=[]),
                lambda c, s, e, ops: c["raw"]["hooks"]["GetTodoArgs"].update(steps=[]),
                lambda c, s, e, ops: c["dispatch"]["e28"]["crossCheck"].update(conflicts=[{}]),
                lambda c, s, e, ops: s["counters"][0].update(var="UI8AH"),
                lambda c, s, e, ops: s["areaRows"][0].update(levelRow=1),
                lambda c, s, e, ops: s["interactions"][0].update(actorId=5010000),
                lambda c, s, e, ops: s.update(questBattleId=1),
                lambda c, s, e, ops: e["actor"].update(condition=[1, 0]),
                lambda c, s, e, ops: e["actor"].update(listenerKind="npc"),
                lambda c, s, e, ops: e["scenes"][0].update(hasFade=False),
                lambda c, s, e, ops: e["scenes"][0].update(isCutscene=True),
                lambda c, s, e, ops: e.update(needsFadeOrZoneMove=True),
                lambda c, s, e, ops: e.update(headScene=n+1),
                lambda c, s, e, ops: ops[-1].update(args=[1]),
                lambda c, s, e, ops: ops[0].update(method="Warp"),
                lambda c, s, e, ops: ops[0].update(method="PlayCutScene", kind="cutscene"),
                lambda c, s, e, ops: next(v for v in ops if v["method"] == "Talk").update(actor="target"),
                lambda c, s, e, ops: next(v for v in ops if v["method"] == "FadeOut").update(method="FadeIn"),
                lambda c, s, e, ops: ops[76].update(condition="p1:GetQuestUI8AL(p0:GetQuestId()) == 1"),
            ):
                with self.subTest(q=q, line=alter.__code__.co_firstlineno):
                    ctx = deepcopy(original)
                    step = ctx["definition"]["steps"][seq]
                    entry = next(x for x in ctx["dispatch"]["interactions"] if x["headScene"] == n)
                    calls = next(x["steps"] for x in ctx["raw"]["scenes"] if x["scene"] == n)
                    alter(ctx, step, entry, calls)
                    self.assertIsNone(arrival.resolve(ctx, step, seq+1, "objective-unknown"))

    def test_previous_site_is_already_inside(self):
        ctx = source(68062, "sb-3")
        stages = [dict(seq=0, block="", sites=[dict(territory=639)]),
                  batch.blocked(1, "objective-unknown"), dict(seq=2, block="")]
        self.assertIsNone(recover_single(ctx, stages))

    def test_missing_or_mixed_listener_cannot_count_as_arrival(self):
        for q, lane, seq in ((67138, "hw-1", 2), (67135, "hw-1", 1), (69917, "ew-1", 2)):
            with self.subTest(q=q):
                ctx = source(q, lane)
                steps = ctx["definition"]["steps"]
                self.assertIsNone(arrival.resolve(ctx, steps[seq], steps[seq+1]["seq"], "objective-unknown"))


if __name__ == "__main__":
    unittest.main()
