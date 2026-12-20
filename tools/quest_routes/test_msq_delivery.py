"""Read the local definitions, mutate only isolated in-memory witnesses."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msq_batch as batch
import msq_delivery
import msq_steps


def sample(q=68217):
    return batch.context(batch.ROOT, q)


def objective(ctx):
    step, = (s for s in ctx["definition"]["steps"] if s["type"] == "deliver-item")
    return step


class DeliveryTests(unittest.TestCase):
    def test_site_identity_and_unresolved_content(self):
        providers = batch.providers()
        for q, seq, actor, instance, scene, item, closed in (
            (67530, 1, 1011222, 5583561, 2, 2001592, []),
            (67531, 1, 1012169, 5839396, 2, 2001593, []),
            (68217, 2, 1022959, 6948422, 4, 2002283, []),
            (69154, 2, 1029761, 8051944, 6, 2002565, []),
            (69302, 3, 1032513, 8260011, 15, 2002970, [(255, "unbound-clip")]),
            (69310, 2, 1033819, 8370922, 5, 2003003, []),
            (69911, 1, 1038631, 8951244, 2, 2003182, [(2, "scene-choice")]),
        ):
            with self.subTest(q=q):
                ctx = sample(q)
                saved = {k: deepcopy(ctx[k]) for k in ("story", "raw", "definition", "dispatch")}
                steps = batch.compile_row(ctx, providers)["steps"]
                self.assertEqual([(s["seq"], s["block"]) for s in steps if s["block"]], closed)
                delivery, = (s for s in steps if s["op"] == "deliver")
                site, = delivery["sites"]
                self.assertEqual(delivery, dict(seq=seq, op="deliver", sites=[site], block=""))
                self.assertEqual((site["actor"], site["instance"], site["eventItem"]),
                                 (actor, instance, item))
                tail = {69154: [8], 69310: [7]}.get(q, [])
                self.assertEqual((site["kind"], site["scenes"], site["clips"], site["fade"]),
                                 ("npc", [scene, scene+1, *tail], tail, False))
                self.assertEqual(saved, {k: ctx[k] for k in saved})

    def test_other_delivery_patterns_stay_closed(self):
        for q in (65901, 68818, 68827, 69176):
            with self.subTest(q=q):
                ctx = sample(q)
                self.assertFalse(any(s["op"] == "deliver" for s in msq_steps.make_steps(ctx)))

    def test_reply_with_staged_cast_or_movie(self):
        for q, actor, number, n, fade, clips in (
            (68023, 1019178, 2002096, 3, True, []), (69316, 1027690, 2003004, 15, False, [16])):
            with self.subTest(q=q):
                ctx = sample(q)
                stage = msq_delivery.resolve(ctx, objective(ctx), 255)
                site, = stage["sites"]
                self.assertEqual((stage["op"], site["actor"], site["eventItem"], site["scenes"],
                                  site["fade"], site["clips"]), ("deliver", actor, number, [n, n+1], fade, clips))
        for q, n, method, key, bad in (
            (68023, 4, "Position", "args", [True, 1]), (68023, 4, "WalkOut", "actor", "player"),
            (68023, 4, "Wait", "method", "Menu"), (68023, 4, "Talk", "speakerKey", "other"),
            (68023, 4, "FadeOut", "condition", "other"), (68023, 3, "return", "args", [1]),
            (69316, 16, "PlayCutScene", "cutsceneIds", [1]), (69316, 16, "return", "args", [1]),
            (69316, 17, "Talk", "speakerKey", "other"), (69316, 24, "Talk", "speakerKey", "other"),
            (69316, 18, "return", "args", [1])):
            with self.subTest(q=q, scene=n, method=method):
                ctx = sample(q)
                next(v for v in ctx["raw"]["scenes"][n]["steps"] if v["method"] == method)[key] = bad
                self.assertIsNone(msq_delivery.resolve(ctx, objective(ctx), 255))
        ctx = sample(69316)
        op = ctx["raw"]["hooks"]["getNpcTradeItemInfo"]["steps"][0]
        op["condition"] = op["condition"].replace("ACTOR10", "ACTOR9")
        self.assertIsNone(msq_delivery.resolve(ctx, objective(ctx), 255))

    def test_counted_each_trade_requires_one_distinct_area_recipient(self):
        ctx = sample(69952)
        st = objective(ctx)
        stage = msq_delivery.resolve(ctx, st, 255)
        self.assertEqual((stage["seq"], stage["op"], stage["counter"]), (3, "deliver", "UI8AL"))
        self.assertEqual([(s["actor"], s["instance"], s["scenes"]) for s in stage["sites"]],
                         [(1040449, 9051190, [14, 15]), (1037628, 8865418, [17, 18]), (1037629, 8865419, [20, 21])])
        self.assertTrue(all(s["territory"] == 957 and s["eventItem"] == 2003237 for s in stage["sites"]))
        for fault in ("counter", "qty", "same", "announce", "extra", "order", "gate", "cancel", "reuse"):
            with self.subTest(fault=fault):
                ctx = sample(69952)
                st, raw = objective(ctx), ctx["raw"]
                if fault == "counter":
                    st["counters"][0]["max"] -= 1
                elif fault == "qty":
                    st["todos"][0]["qty"] = 2
                elif fault == "same":
                    st["targetEnpc"][2] = st["targetEnpc"][0]
                elif fault == "announce":
                    raw["hooks"]["IsAnnounce"]["steps"].clear()
                elif fault == "extra":
                    raw["hooks"]["getNpcTradeItemInfo"]["steps"].pop(0)
                elif fault == "order":
                    st["interactions"].reverse()
                elif fault == "gate":
                    st["interactions"][1]["playPlan"][1]["when"]["value"] = 0
                elif fault == "cancel":
                    raw["scenes"][20]["steps"][-1]["args"] = [1]
                elif fault == "reuse":
                    ctx["dispatch"]["interactions"][0]["scenes"].append(dict(scene=17))
                self.assertIsNone(msq_delivery.resolve(ctx, st, 255))

    def test_hooks_and_source_agreement(self):
        for fault in ("before", "current", "variable", "actor", "quantity", "second-item",
                      "loop", "define", "params", "macro", "definition", "projection", "actor-id",
                      "role", "guard", "announce", "next", "previous", "extra-target", "battle",
                      "counter", "checked", "decode"):
            with self.subTest(fault=fault):
                ctx = sample()
                raw, d, story = ctx["raw"], ctx["definition"], ctx["story"]
                hooks, st = raw["hooks"], objective(ctx)
                item = hooks["getNpcTradeItemInfo"]["steps"][0]
                events = hooks["GetEventItems"]["steps"]
                if fault == "before":
                    events.pop(0)
                elif fault == "current":
                    events[1]["condition"] += " and p3 == ACTOR2"
                elif fault == "variable":
                    events[0]["args"][1]["expr"] = "p1:GetQuestUI8AL(p0:GetQuestId())"
                elif fault == "actor":
                    item["condition"] = item["condition"].replace("ACTOR2", "ACTOR0")
                elif fault == "quantity":
                    item["args"][0]["expr"] = item["args"][0]["expr"].replace("2=1", "2=2")
                elif fault == "second-item":
                    hooks["getNpcTradeItemInfo"]["steps"].insert(1, deepcopy(item))
                elif fault == "loop":
                    hooks["GetNpcTradeItems"]["steps"][0]["args"].reverse()
                elif fault == "define":
                    raw["defines"]["ITEM0"]["value"] += 1
                elif fault == "params":
                    next(p for p in story["questParams"] if p["instruction"] == "ITEM0")["value"] += 1
                elif fault == "macro":
                    st["todos"][0]["textMacros"][0]["id"] += 1
                elif fault == "definition":
                    d["items"]["trade"][0]["actorDefine"] = "ACTOR1"
                elif fault == "projection":
                    ctx["dispatch"]["eventItemVars"][1]["sequence"] = 0
                elif fault == "actor-id":
                    st["interactions"][0]["actorId"] += 1
                elif fault == "role":
                    st["targetEnpc"][0]["role"] = "present"
                elif fault == "guard":
                    hooks["IsAcceptEvent"]["steps"][3]["condition"] += " and p4 == 1"
                elif fault == "announce":
                    hooks["IsAnnounce"]["steps"].clear()
                elif fault == "next":
                    st["interactions"][0]["nextSequenceOnComplete"] = 3
                elif fault == "previous":
                    d["steps"][1]["interactions"][0]["headScene"] = 4
                elif fault == "extra-target":
                    st["targetEnpc"] *= 2
                elif fault == "battle":
                    st["questBattleId"] = 10
                elif fault == "counter":
                    hooks["GetTodoArgs"]["steps"][2]["args"][0]["expr"] = "p1:GetQuestUI8BH(p0:GetQuestId())"
                elif fault == "checked":
                    hooks["IsTodoChecked"]["steps"][2]["args"] = [False]
                elif fault == "decode":
                    raw["decode"]["stats"]["unknown_ops"] = 1
                self.assertIsNone(msq_delivery.resolve(ctx, st, 255))

    def test_legacy_projection_requires_both_positive_branches(self):
        ctx = sample(67530)
        calls = ctx["raw"]["hooks"]["GetEventItems"]["steps"]
        calls[1]["condition"] = calls[0]["condition"]
        self.assertIsNone(msq_delivery.resolve(ctx, objective(ctx), 255))

    def test_success_animation_does_not_open_another_branch(self):
        ctx = sample(69911)
        calls = next(v for v in ctx["raw"]["scenes"] if v["scene"] == 2)["steps"]
        action = next(v for v in calls if v["method"] == "Wait" and v.get("condition"))
        action["condition"] = "ret#11 == 0"
        self.assertIsNone(msq_delivery.resolve(ctx, objective(ctx), 2))

    def test_unresolved_item_source_cannot_enable_a_later_trade(self):
        ctx = sample()
        ctx["definition"]["steps"][1]["eventActionId"] = 1
        before, delivery = msq_steps.make_steps(ctx)
        self.assertTrue(before["block"])
        self.assertEqual(delivery, dict(seq=2, op="blocked", block="deliver-item", sites=[]))

    def test_exact_return_and_scene_pair(self):
        for fault in ("mode", "size", "unpack", "lookup", "reply", "cancel", "condition", "fade",
                      "movie", "warp", "reuse", "skipped", "gate", "trigger", "battle", "extra"):
            with self.subTest(fault=fault):
                ctx = sample()
                st = objective(ctx)
                links = ctx["dispatch"]["interactions"]
                entry = next(v for v in links if v["sequence"] == 2 and v["completesStep"])
                calls, tail = (v["steps"] for v in ctx["raw"]["scenes"] if v["scene"] in (4, 5))
                if fault == "mode":
                    calls[-3]["args"][0]["define"] = "NPC_TRADE_INVENTORY_MODE_NORMAL"
                elif fault == "size":
                    calls[-3]["args"][-1] = True
                elif fault == "unpack":
                    calls[-4]["args"][1]["expr"] = "unpack(ret#2)"
                elif fault == "lookup":
                    calls[-6]["args"][-1]["expr"] = "ACTOR0"
                elif fault == "reply":
                    calls[-2]["args"] = [1]
                elif fault == "cancel":
                    calls[-1]["args"] = [1]
                elif fault == "condition":
                    calls[-2]["condition"] = "ret#7 == 0"
                elif fault in ("fade", "movie", "warp"):
                    method = dict(fade="FadeOut", movie="PlayCutScene", warp="LoadMovePosition")[fault]
                    tail.insert(-1, dict(kind="animation", method=method))
                elif fault == "reuse":
                    links[-1]["scenes"].append(dict(scene=5))
                elif fault == "skipped":
                    entry["scenes"][1]["scene"] += 1
                elif fault == "gate":
                    for link in (entry, st["interactions"][0]):
                        link["playPlan"][1]["when"]["value"] = True
                elif fault == "trigger":
                    entry["trigger"] = "interact"
                elif fault == "battle":
                    entry["startsQuestBattle"] = 1
                elif fault == "extra":
                    calls.insert(0, deepcopy(calls[-3]))
                self.assertIsNone(msq_delivery.resolve(ctx, st, 255))

    def test_contract(self):
        ctx = sample()
        st = objective(ctx)
        stage = msq_delivery.resolve(ctx, st, 255)
        script = Counter(s["scene"] for s in ctx["raw"]["scenes"])
        batch.validate_stage(st, stage, script)
        for bad in (dict(eventItem=True), dict(eventItem=1999999), dict(eventItem=3000000),
                    dict(eventItem=2002284), dict(scenes=[4]), dict(scenes=[4, 6]), dict(fade=True),
                    dict(clips=[5]), dict(kind="eobj"), dict(actor=1022958), dict(instance=6948423),
                    dict(territory=614)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                batch.validate_stage(st, dict(stage, sites=[dict(stage["sites"][0], **bad)]), script)
        for bad in (dict(op="talk"), dict(counter="UI8AL"), dict(sites=stage["sites"]*2)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                batch.validate_stage(st, dict(stage, **bad), script)


if __name__ == "__main__":
    unittest.main()
