"""Prove search contacts from the TC sheet, script and actual layout."""
import json
import math

from msq_area_evidence import _check, _one
from msq_multi import _counter, _group, _npc_location
from msq_sites import _zone_file, validate_site


# Like 70206/1, these single-listener sequences have no conditional event
# branch. Require a whole-script cross-check and the original movie, never
# synthesize an IsAcceptEvent result or infer an interaction from distance.
_MOVIES = {
    68038: ("StmBda403_02502", 1, 255, 1020279, 622, 6798911, 6877414, 5, 1437),
    69991: ("AktKmg106_04455", 2, 3, 1040306, 960, 8959453, 8959469, 11, 2716),
}


def _unconditional(ctx, step, entry):
    raw, d, seq = ctx["raw"], ctx["dispatch"], step["seq"]
    cross = d["e28"]["crossCheck"]
    stats = raw["decode"]["stats"]
    _check(stats["visited"] == stats["instructions"] and stats["unknown_ops"] == stats["conds_complex"] == 0
           and stats["args_resolved"] == stats["args"] and not d["noScene"]
           and cross["readable"] and cross["orderConsistent"] and not cross["violations"]
           and not cross.get("conflicts") and not raw["hooks"].get("IsQualified"))
    ordered = sorted(d["interactions"], key=lambda x: x["headScene"])
    listeners = [(s["seq"], v["id"]) for s in ctx["story"]["objectives"]["sequences"] for v in s["listeners"]]
    _check(ordered[0]["actor"]["listenerKind"] == "offer"
           and [(e["sequence"], e["actor"]["id"]) for e in ordered[1:]] == listeners
           and all(e["actor"]["listenerRow"] == i and e["actor"]["condition"] == [0, 0]
                   and raw["defines"][e["actor"]["define"]]["value"] == e["actor"]["id"]
                   for i, e in enumerate(ordered[1:])))
    other = [(e["sequence"], e["actor"]["define"]) for e in ordered if e is not entry]
    _check(other == [(v["sequence"], v["actorDefine"]) for v in cross["listenerOrder"]]
           and all(n != seq and token != entry["actor"]["define"] for n, token in other))
    for key in ("IsAcceptEvent", "IsAnnounce"):
        expected = []
        earlier = []
        for n in dict.fromkeys(num for num, name in other):
            label = "FINISH" if n == 255 else str(n)
            match = f"p1:GetQuestSequence(p0:GetQuestId()) == SEQ_{label}"
            names = [name for num, name in other if num == n]
            for i, name in enumerate(names):
                prefix = earlier + [match] + [f"not (p3 == {a})" for a in names[:i]]
                test = " and ".join(prefix + ["p3 == " + name])
                if not i and n != 255:
                    expected.append((test + " and 1 <= p1:GetQuestUI8AL(p0:GetQuestId())", [False]))
                result = [key == "IsAcceptEvent" or i == 0]
                if key == "IsAnnounce" and n == 255 and name == "EOBJECT2" and ctx["id"] == 69991:
                    result = [True, True]
                expected.append((test, result))
            earlier.append(f"not ({match})")
        calls = raw["hooks"][key]["steps"]
        expected.extend([(None, [False]), (None, [])])
        _check(all(v["method"] == "return" and all(type(x) is bool for x in v["args"]) for v in calls)
               and [(v.get("condition"), v["args"]) for v in calls] == expected)


def _movie_pin(ctx, seq, entry, source):
    """The two ambient dragon lines are identical and bracketed by named speakers."""
    from msq_steps import _hw_speaks
    raw = ctx["raw"]
    _check(ctx["id"] == 69991 and seq == 2 and not source["pinned"] and entry["confidence"] == "order-dp")
    for n in (2, 10):
        ambient = _one(v for v in ctx["dispatch"]["interactions"] if v["headScene"] == n)
        _check(ambient["actor"]["id"] == 1039776 and ambient["actor"]["define"] == "ACTOR1"
               and ambient["sequence"] == (0 if n == 2 else 1) and not ambient["completesStep"]
               and _one(ambient["scenes"])["speakers"] == ["ELDERDRAGON04454"])
    _check(raw["scenes"][2]["steps"] == raw["scenes"][10]["steps"]
           and {v["speakerKey"] for v in raw["scenes"][10]["steps"] if v["kind"] == "talk"} == {"ELDERDRAGON04454"})
    for n in (9, 12):
        anchor = _one(v for v in ctx["dispatch"]["interactions"] if v["headScene"] == n)
        _check(anchor["confidence"] == "join" and _hw_speaks(raw, raw["scenes"][n], anchor["actor"]["name"]))


def _movie(ctx, step, todo, following):
    from msq_area_evidence import _npc
    from msq_steps import _objective_listeners, _script, _witness
    native, seq, after, actor, zone, instance, level, n, movie = _MOVIES[ctx["id"]]
    story, raw, d = ctx["story"], ctx["raw"], ctx["dispatch"]
    target, local, source = _one(todo["targets"]), _one(step["todos"]), _one(step["targetEnpc"])
    hint, area, counter = _one(todo["levelDetails"]), _one(step["areaRows"]), _one(step["counters"])
    index = todo["index"]
    _check(story["nativeId"] == native and seq == step["seq"] and following == after
           and type(todo["qty"]) is type(local["qty"]) is int and todo["qty"] == local["qty"] == 1
           and todo["countableNum"] == 255 and not todo["standingBy"]
           and index == seq - 1 == local["index"] == area["todoIndex"] == source["todoIndex"] == counter["todoIndex"]
           and counter["var"] == "UI8AL" and counter["max"] == 0 and counter["label"] == "client-lua-static"
           and target["id"] == source["enpcBaseId"] == actor and target["kind"] == "ENpcResident"
           and target["role"] == source["role"] == "area-target"
           and hint["levelType"] == area["levelType"] == 51 and hint["object"] == 0
           and hint["levelId"] == area["levelRow"] == level and todo["levels"] == [level]
           and zone == area["territoryId"] == hint["territoryId"] and hint["position"] == area["position"]
           and math.isfinite(hint["radius"]) and hint["radius"] == area["radius"] > 0)
    test = " and ".join([f"not (p2 == {i})" for i in range(index)] + [f"p2 == {index}"])
    for key, args in (("GetTodoArgs", [{"expr": "p1:GetQuestUI8AL(p0:GetQuestId())"}, 0]), ("IsTodoChecked", [True])):
        op = _one(v for v in raw["hooks"][key]["steps"] if v.get("condition") == test)
        _check(op["method"] == "return" and op["args"] == args)
    entry = _one(v for v in d["interactions"] if v["sequence"] == seq)
    binding, scene = _one(step["interactions"]), _one(entry["scenes"])
    listener = _one(_objective_listeners(ctx, seq, entry, area=True))
    _check(listener["id"] == actor and listener["kind"] == target["kind"]
           and listener["name"] == target["name"] == source["name"] == binding["actorName"] == entry["actor"]["name"]
           and entry["alignCost"] == 0 and entry["confidence"] == ("order-exact" if seq == 1 else "order-dp")
           and binding["pinned"] is (seq == 1) and scene["role"] == "cutscene"
           and not any(v.get(k) for v in (binding, entry, scene) for k in ("offer", "accepted", "reward",
               "completed", "completesStep", "needsFadeOrZoneMove", "tradeItems", "handsOverItems", "startsQuestBattle")))
    _unconditional(ctx, step, entry)
    scenes = _witness(ctx, step, "npc", actor, following, area=True, pin_check=_movie_pin)
    _check(scenes == [n] and [v["scene"] for v in raw["scenes"]] == list(range(len(raw["scenes"]))))
    for j, adjacent in ((n - 1, seq - 1), (n + 1, following)):
        neighbor = _one(v for v in d["interactions"] if any(s["scene"] == j for s in v["scenes"]))
        _check(neighbor["sequence"] == adjacent and neighbor["headScene"] == j
               and not any(v["scene"] in (n, j) for v in d["unusedScenes"]))
    _script(ctx, scenes)
    ops = raw["scenes"][n]["steps"]
    clip = _one(story["cutscenes"])
    token = clip["instruction"]
    _check([v["method"] for v in ops] == ["BeginCutScene", "PlayCutScene", "EndCutScene", "return"]
           and not any(v.get("condition") for v in ops) and ops[1]["cutsceneIds"] == [movie]
           and ops[1]["args"] == [{"define": token}] and scene["cutscenes"] == [{"define": token, "id": movie}]
           and raw["defines"][token]["value"] == clip["cutsceneId"] == movie
           and all(_one(ctx["definition"]["cutscenes"])[k] == v for k, v in clip.items()))
    table = json.loads(_zone_file(ctx, zone)[0].read_bytes())
    row = _one(v for v in table["npcs"] if v["enpcBaseId"] == actor)
    _check(table["territory"] == zone and row["evidence"]["position"] == "client-layout"
           and row["instanceId"] == instance and row["spawn"]["questIds"] == [ctx["id"]]
           and math.dist(row["position"], hint["position"]) <= hint["radius"])
    _npc(ctx, source, row, "QST_" + native.split("_")[0], zone)
    site = validate_site(ctx, "npc", actor, instance, zone, row["position"], scenes)
    _check(site["clips"] == [n] and not site["fade"])
    return dict(seq=seq, op="talk", sites=[site], block="")


def _room(ctx, step, todo, following):
    """Three contacts share one indoor map hint. Credit only their actual instances."""
    _check(ctx["id"] == 68004 and ctx["story"]["nativeId"] == "StmBda138_02468"
           and step["seq"] == 2 and following == 255 and todo["index"] == 1
           and todo["qty"] == len(step["targetEnpc"]) == len(step["areaRows"]) == 3)
    hint = todo["levelDetails"][0]
    _check(todo["levelDetails"] == [hint] * 3 and hint["levelId"] == 6847873
           and hint["levelType"] == 51 and hint["object"] == 0 and hint["territoryId"] == 351
           and hint["mapId"] == 136 and hint["position"] == [8.509, -10.23, -2.012] and hint["radius"] == 3
           and all(a["levelRow"] == hint["levelId"] and a["todoIndex"] == todo["index"]
                   and all(a[k] == hint[k] for k in ("territoryId", "levelType", "position", "radius"))
                   for a in step["areaRows"]))
    counter = _counter(ctx, step, todo)
    scenes = _group(ctx, step, todo, 1, following, counter)
    _check(counter == "UI8AL" and scenes == [6, 8, 10])
    table = json.loads(_zone_file(ctx, 351)[0].read_bytes())
    _check(table["territory"] == 351)
    sites = []
    # _group proves each first speech against both repeat handlers. Keep the
    # speaker-to-instance join independent of the unpinned DP head scenes.
    expected = ((1020499, 6847856, "HOMEI"), (1020528, 6847861, "HOZAN"), (1020529, 6847858, "HIGIRI"))
    for (actor, instance, speaker), target, n in zip(expected, todo["targets"], scenes, strict=True):
        source = _one(v for v in step["targetEnpc"] if v["enpcBaseId"] == actor)
        row = _one(v for v in table["npcs"] if v["enpcBaseId"] == actor)
        script = _one(v for v in ctx["raw"]["scenes"] if v["scene"] == n)
        _check(target["id"] == actor and target["role"] == source["role"] == "area-target"
               and target["kind"] == "ENpcResident" and target["name"] == source["name"]
               and source["todoIndex"] == todo["index"] and row["instanceId"] == instance
               and row["evidence"]["position"] == "client-layout" and row["spawn"]["policy"] == "standing"
               and row["layer"] == "QST_ENPC_038" and source["levelRow"] == instance
               and math.dist(source["npcTable"]["position"], row["position"]) < .01
               and {v["speakerKey"] for v in script["steps"] if v["kind"] == "talk"} == {speaker})
        _npc_location(ctx, source, row, 351, "QST_StmBda138")
        site = validate_site(ctx, "npc", actor, instance, 351, row["position"], [n])
        _check(site["scenes"] == [n] and not site["clips"] and not site["fade"])
        sites.append(site)
    return dict(seq=2, op="talk", sites=sites, block="", counter=counter)


def _resolve(ctx, step, following):
    from msq_steps import _qualification
    story, raw, d, definition = ctx["story"], ctx["raw"], ctx["dispatch"], ctx["definition"]
    seq, items = step["seq"], definition["items"]
    steps = definition["steps"]
    _check(ctx["id"] == story["id"] == raw["questId"] == d["questId"] == definition["questId"]
           and story["nativeId"] == raw["nativeId"] == d["nativeId"] == definition["nativeId"]
           and 0 < seq < following <= 255 and steps[seq] == step and steps[seq + 1]["seq"] == following
           and [s["seq"] for s in steps] == d["sequences"] == [*range(len(steps) - 1), 255]
           and step["type"] == "talk" and step["kinds"] == ["talk"] and step["areaRows"]
           and not any(step.get(k) for k in ("targetEobj", "alsoTypes", "kills", "followAreas", "attunes",
               "emotes", "eventRanges", "eventActionId", "actionIds", "emoteIds", "tradeItems", "questBattleId",
               "standingBy", "eventItem", "dutyClearCfcId", "special"))
           and not story["itemsUsed"] and not story["content"]["questBattles"]
           and not d["eventItemVars"] and not d["questBattleIds"] and not d.get("override")
           and not d.get("previousBuildDisagreements") and not items["eventItems"]
           and not items["eventItemVars"] and not items.get("trade"))
    _qualification(ctx, seq)
    todo = _one(v for v in story["objectives"]["todos"] if v["completesSeq"] == seq)
    if ctx["id"] in _MOVIES:
        return _movie(ctx, step, todo, following)
    return _room(ctx, step, todo, following)


def resolve(ctx, step, following, reason):
    if reason == "special-objective" and (ctx.get("id") == 68004 or ctx.get("id") in _MOVIES):
        try:
            return _resolve(ctx, step, following)
        except (ValueError, KeyError, TypeError, AttributeError, OSError, IndexError, OverflowError):
            pass
    return None
