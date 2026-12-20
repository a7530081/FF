"""ARR Market, Fork and Intercept. A station opens enemies, never awards a kill.

RunService.WhiteTrail and RunService.Fork supply the reviewed station rules.
Names remain trial candidates. Match TC quest listeners to exact Level rows
for placement and BNpcBase for appearance, including repeated base 3566.
"""
from math import dist

import msq_batch as batch
import msq_hunt as hunt
import msq_sites as sites
from msq_area_evidence import _check, _one
from msq_landing import _digest, _terrain
from msq_object_hunt import _enemy, _handlers, _listeners


# Pin Quest, Lua, trial, both dispatch exports, untouched route, bindings,
# selected Level records, quest-layer objects and the referenced action row.
_REVIEW = {
    65900: (145, (2, 3), "44478f96780eeb548ab66277499dfb5e1bda96661d010a4968ea629b4d52c593"),
    65958: (137, (3, 4), "df66f96b19c195639ba649f33681f25e3b36117609b903a7ddc480c86dcbd317"),
    65904: (147, (1, 2, 3, 4), "644bd7d7ac5703f1a9e1174366a416b4edd46423395716f7c1f848c08ae0c879"),
}
_ERRORS = (ValueError, KeyError, TypeError, AttributeError, IndexError, OSError, OverflowError)


def _object(ctx, zone):
    q, root, raw = ctx["id"], ctx["root"], ctx["raw"]
    actor, row, action, symbol, bg = {
        65900: (2005112, 5581446, 12, "EVENT_ACTION_WAITING2_MIDDLE", "w1f3"),
        65958: (2005064, 5584487, 56, "EVENT_ACTION_WATCHGUARD_MIDDLE", "s1f3"),
    }[q]
    step = ctx["definition"]["steps"][3]
    obj = _one(step["targetEobj"])
    layer = "QST_" + ctx["story"]["nativeId"].split("_")[0]
    _check(_terrain(root, zone)[0] == bg)
    geo = batch.read(root, f"state/conversion-cache/territories/{bg}/scene/markers.json", 32 << 20)
    markers = [v for v in geo["markers"]["eventObjects"] if v["layer"] == layer]
    marker = _one(v for v in markers if v["InstanceId"] == row)
    table = batch.read(root, "work/codex/lookups/05-event-actions.json")
    entry = _one(v for v in table["declared_parameter_ids"] if v["id"] == action)
    _check(zone in geo["territoryTypes"] and marker["layerFile"] == "planevent"
           and marker["type"] == "EventObject" and not marker["effectiveTemporary"]
           and not marker["effectiveFestivalId"] and obj["layer"] == layer
           and obj["territoryId"] == zone and obj["layoutInstanceId"] == obj["levelRow"] == row
           and obj["eobjId"] == marker["nativeData"]["ParentData"]["BaseId"] == actor
           == raw["defines"]["EOBJECT0"]["value"] and dist(marker["position"], obj["position"]) < .0001
           and _one(u for u in entry["uses"] if u["quest"] == q)["symbol"] == symbol
           and action == step["eventActionId"] == raw["defines"][symbol]["value"]
           and step["eventAction"] == entry["row"] and entry["row"]["CastTime"] == 5
           and entry["row"]["Name"] in _one(step["todos"])["text"])
    if q == 65900:
        site = sites.validate_site(ctx, "eobj", actor, row, zone, obj["position"], [11])
    else:
        # ForkScene expects (56,-1,-1) after the cast, without playing the
        # empty/ownership handlers. The watch is not a separate wait stage.
        point = sites._placement(ctx, "eobj", actor, row, zone, obj["position"])
        site = dict(kind="eobj", actor=actor, instance=row, territory=zone, position=point,
                    scenes=[], clips=[], fade=False)
    return markers, entry["row"], dict(site, eventAction=action)


def _sources(ctx, route):
    root, q = ctx["root"], ctx["id"]
    zone, _, seal = _REVIEW[q]
    _check(root == batch.ROOT and ctx["lane"] == "arr")
    original = batch.read(root, batch.QUESTS / f"scenes/{q}.json")
    binding = hunt._bindings(root)[str(q)]
    records = binding["enemies"]
    keys = {v["layoutInstanceId"] for v in records.values()}
    spawns = batch.read(root, f"data/original-client/spawns/{zone}.json")
    rows = [v for v in spawns["separate"]["levelSheet"] if v["levelRowId"] in keys]
    levels = {v["levelRowId"]: v for v in rows}
    markers, action, obj = _object(ctx, zone) if q != 65904 else ([], None, None)
    docs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
    _check(spawns["territory"]["territoryType"] == zone and keys == levels.keys()
           and len(rows) == len(records) == len(levels) == len(ctx["definition"]["trial"]["eventEnemies"])
           and _digest([*docs, original, route, binding, rows, markers, action]) == seal)
    return original, records, levels, obj


def _dispatch(ctx, seq, actor, scene, following):
    step = ctx["definition"]["steps"][seq]
    entry = _one(v for v in ctx["dispatch"]["interactions"] if v["sequence"] == seq)
    local = _one(step["interactions"])
    _check(entry["actor"]["id"] == local["actorId"] == actor
           and _one(step["scenes"])["scene"] == entry["headScene"] == local["headScene"] == scene
           and entry["nextSequenceOnComplete"] == following
           and entry["completesStep"] == local["completesStep"] == (following is not None))


def _talk(ctx, seq, scene, speaker, fade):
    from msq_steps import _target

    step = ctx["definition"]["steps"][seq]
    site = sites.validate_site(ctx, "npc", *_target(ctx, step, "npc"), [scene])
    _dispatch(ctx, seq, site["actor"], scene, ctx["definition"]["steps"][seq+1]["seq"])
    calls = ctx["raw"]["scenes"][scene]["steps"]
    # Scene 10 moves Tataru. Scene 9 stages the player relative to the
    # cast. Both end in a fade without a player transfer or a server move.
    _check(step["type"] == "talk" and not site["clips"] and site["fade"] is fade
           and speaker in {v["speakerKey"] for v in calls if v["method"] == "Talk"}
           and [v["actor"] for v in calls if v["method"] == "Move"] == (["target"]*2 if scene == 10 else [])
           and all(v["args"][1]["define"].startswith("ARRANGE_TYPE_") for v in calls
                   if v.get("actor") == "player" and v["method"] == "Position"))
    return dict(seq=seq, op="talk", sites=[site], block="")


def _market(ctx, original, obj):
    raw, steps = ctx["raw"], ctx["definition"]["steps"]
    npc = _one(steps[2]["targetEnpc"])
    _dispatch(ctx, 2, 1010847, 4, None)
    contact = sites.validate_site(ctx, "npc", 1010847, 5580512, 145, npc["position"], [4])
    _check(npc["levelRow"] == contact["instance"] and not contact["fade"]
           and [s["scene"] for s in raw["scenes"] if s["steps"] == hunt._POP] == [6, 7, 8, 9])
    # The old order guess assigns 8 (an ownership warning) to the wait.
    # Trial 11 actually reacts to the object. Level 5589296 is a map hint.
    _dispatch(ctx, 3, obj["actor"], 11, 255)
    todo = _one(t for t in ctx["story"]["objectives"]["todos"] if t["completesSeq"] == 3)
    hint, target = _one(todo["levelDetails"]), _one(todo["targets"])
    reaction = _one(v for v in raw["scenes"][11]["steps"] if v["method"] == "PlayQuestGimmickReaction")
    _check(_one(v for v in original["interactions"] if v["sequence"] == 3)["headScene"] == 8
           and reaction["actor"] == "target" and obj["fade"] and not obj["clips"]
           and hint["levelType"] == 51 and hint["levelId"] == 5589296
           and dist(hint["position"], obj["position"]) < hint["radius"]
           and target["id"] == obj["actor"] and target["role"] == "area-target"
           and hunt._counter(raw, _one(steps[3]["todos"])) == "UI8AL")
    return contact, dict(seq=3, op="wait", sites=[obj], block="")


def _range(ctx, step, todo):
    seq, raw = step["seq"], ctx["raw"]
    row, scene, radius = {3: (5584274, 21, 6.056), 4: (5584276, 27, 6.142)}[seq]
    group, *slots = _one(v["listeners"] for v in ctx["story"]["objectives"]["sequences"] if v["seq"] == seq)
    event, hint = step["eventRange"], _one(todo["levelDetails"])
    index = seq - 3
    symbol = f"EVENTRANGE{index}"
    _check(group["id"] == todo["targets"][0]["id"] == 5000000 and group["role"] == "enemy-group"
           and group["todoIndex"] == todo["index"] and group["uint8A"] == event["eventType"] == 10
           and event["seq"] == seq and event["despawnSeq"] == seq-1 and event["define"] == symbol
           and event["levelRow"] == raw["defines"][symbol]["value"] == row
           and event["levelRadius"] == radius and event["layer"] == "QST_GaiUse506"
           and event["shape"] == "cylinder" and event["gateClass"] == "accept-no-counter"
           and event["territory"] == hint["territoryId"] == 147 and hint["levelType"] == 51
           and dist(event["centre"], hint["position"]) < hint["radius"]
           and raw["scenes"][scene]["steps"] == hunt._POP
           and all(raw["scenes"][scene+j]["steps"] == hunt._EMPTY for j in (1, 2, 3))
           and [v["role"] for v in slots[3:]] == ["present", "present"])
    links = [dict(actorKind="range", actorDefine=symbol)]
    links += [dict(actorKind="enemy", actorDefine=f"ENEMY{3*index+i}") for i in range(3)]
    links += [dict(actorKind="present", actorDefine=k) for k in (f"EOBJECT{index}", "ACTOR0")]
    hunt._branches(raw, dict(seq=seq, interactions=links))
    return dict(territory=147, instance=row, position=event["centre"], scenes=[scene]), slots[:3]


def _hunt(ctx, seq, records, levels, trigger):
    raw, story, definition = ctx["raw"], ctx["story"], ctx["definition"]
    step = definition["steps"][seq]
    local = _one(step["todos"])
    todo = _one(t for t in story["objectives"]["todos"] if t["completesSeq"] == seq)
    trial = [v for v in definition["trial"]["eventEnemies"] if v["seq"] == seq]
    # The one-enemy watch immediately advances on death. UI8AL is the
    # generic one-item ToDo, not an increment on cast or an enemy counter.
    _check(step["type"] == "station-proof" and not step["kills"]
           and local["index"] == todo["index"] == seq-1 and local["qty"] == todo["qty"] == len(trial)
           and hunt._counter(raw, local) == ("UI8AL" if ctx["id"] == 65958 else ""))
    if trigger is None:
        trigger, slots = _range(ctx, step, todo)
        stage = dict(seq=seq, op="kill", sites=[], block="")
    else:
        owner, *slots = _listeners(ctx, seq, todo).values()
        point = _one(todo["levelDetails"])
        _check(owner["id"] == point["object"] == trigger["actor"] and owner["todoIndex"] == todo["index"]
               and point["levelId"] == trigger["instance"] and point["territoryId"] == trigger["territory"]
               and dist(point["position"], trigger["position"]) < .001)
        stage = dict(seq=seq, op="kill", sites=[], block="", triggers=[trigger])
    signal = dict(trigger, scenes=trigger["scenes"] or [-1])
    for slot, target, label in zip(slots, todo["targets"][1:], trial, strict=True):
        row, base = slot["layoutInstanceId"], slot["id"]
        level = levels[row]
        key = _one(v["instruction"] for v in story["enemies"] if v["layoutInstanceId"] == row)
        record, placement = records[key], label["eventEnemy"]["placement"]
        model = record["identityEvidence"]
        _check(slot["role"] == target["role"] == "enemy" and slot["kind"] == target["kind"] == "BNpcBase"
               and slot["todoIndex"] == 255 and slot["uint8A"] == 5 and record["instruction"] == key
               and row == raw["defines"][key]["value"] == target["layoutInstanceId"]
               == label["eventEnemy"]["levelRow"] == placement["levelId"] and placement["levelType"] == 9
               and base == target["id"] == level["bnpcBase"]["value"] == placement["object"] == label["bnpcBaseId"]
               and label["qty"] == 1 and label["todoIndex"] == todo["index"] and label["counter"] is None
               and label["nameEvidence"] and label.get("rangeLevelRow", trigger["instance"]) == trigger["instance"]
               and placement["territoryId"] == trigger["territory"] and level["radius"] == record["radius"] == 6
               and all(dist(v["position"], level["position"]) < .001 and abs(v["yaw"] - level["yaw"]) < .0001
                       for v in (placement, record)))
        point = dict(record, position=level["position"], yaw=level["yaw"])
        site = _enemy(point, local, base, row, signal, "", label["bnpcNameId"], label["name"])
        if model["modelType"] == 1:
            _check(model["modelCharaId"] == 0)
            site["enemy"]["human"] = True
        else:
            _check(model["modelType"] == 3 and model["modelCharaId"] > 0)
        if "eventRange" in step and step["eventRange"]:
            site["enemy"]["radius"] = step["eventRange"]["levelRadius"]
        stage["sites"].append(site)
    return stage


def bind(ctx, route):
    from msq_steps import _qualification

    try:
        q = ctx["id"]
        if type(q) is not int or q not in _REVIEW or type(route) is not list:
            return None
        original, records, levels, obj = _sources(ctx, route)
        result = list(route)
        for seq in _REVIEW[q][1]:
            _qualification(ctx, seq)
        if q == 65900:
            contact, result[3] = _market(ctx, original, obj)
            result[2] = _hunt(ctx, 2, records, levels, contact)
        elif q == 65958:
            _handlers(ctx["raw"], [dict(enemies=records)], [5])
            result[3] = _hunt(ctx, 3, records, levels, obj)
            result[4] = _talk(ctx, 4, 10, "TATARU", True)
        else:
            result[1] = _talk(ctx, 1, 9, "ALIANNE", True)
            # Original order guess assigns 17 to ACTOR10. The ToDo,
            # trial and target's own lines identify ACTOR8 (Yuyuhase).
            result[2] = _talk(ctx, 2, 17, "YUYUHASE", False)
            for seq in (3, 4):
                result[seq] = _hunt(ctx, seq, records, levels, None)
        used = [site["instance"] for stage in result if stage["op"] == "kill" for site in stage["sites"]]
        _check(len(used) == len(set(used)) == len(levels) and not any(s["block"] for s in result)
               and not batch.unbound_content(ctx, result))
        return result
    except _ERRORS:
        return None


def matches(ctx, stage):
    from msq_steps import make_steps

    try:
        seq = stage["seq"]
        if type(seq) is int and seq in _REVIEW[ctx["id"]][1]:
            result = bind(ctx, [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)])
            return result is not None and stage == result[seq] and _digest(stage) == _digest(result[seq])
    except _ERRORS:
        pass
    return False
