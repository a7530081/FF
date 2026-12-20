"""Atomic TC bindings for repeated waits and the ordered crystal search."""
from collections import Counter
import hashlib
import json
import math

import msq_batch
from msq_area_evidence import _check, _one
from msq_landing import _pop_rows, _terrain
from msq_object_evidence import _guards
from msq_sites import _zone_file, validate_site


# Also pin the existing stages. A changed talk, movie, report, or surrounding
# handler can invalidate the association even if the object did not change.
_ROUTES = {
    69993: ("ew-3", "AktKmg108_04457", 960, "QST_AktKmg108",
            "c38300e4f85d39c1043212a72862c29f45a2891a797d175c0ecd36fee543bec0"),
    69312: ("shb-4", "LucKmi106_03776", 818, "QST_LucKmi106_001",
            "5e686f7dd54813af25039ae21cef6858f44de8b8d5b793236b5b47bfd27881bd"),
}

# review_pops(69312) joined both Level rows to planevent PopRange transforms
# on layers QST_LucKmi106_001 and QST_LucKmi106_002 respectively.
_LANDINGS = (
    (818, 8401632, (-300.89, -229.19, 651.44), 1.60570288, "n4f6",
     "7be92188818b61a3b02fe22362c4f979ff16a8e27da789c63316ada8ff7085ed"),
    (814, 8401629, (-497.93, 8.987, 586.94), 3.14159265, "n4f2",
     "bae054b13b082d83769134ce02e4d2e2a08dd78b5c3b091be1d9b84607c14f2e"),
)


def _fingerprint(ctx, stages):
    story, raw, dispatch = ctx["story"], ctx["raw"], ctx["dispatch"]
    records = [stages, ctx["definition"]["steps"], story["objectives"], story["questParams"],
               story["scriptEventObjects"], raw["hooks"], raw["defines"], raw["scenes"],
               dispatch["interactions"], dispatch["unusedScenes"], dispatch["noScene"],
               dispatch["e28"]["crossCheck"]]
    data = json.dumps(records, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode()).hexdigest()


def _object(ctx, step, table, layer, actor, instance, scene, area):
    from msq_steps import _qualification

    seq, raw, story = step["seq"], ctx["raw"], ctx["story"]
    _qualification(ctx, seq)
    objectives = story["objectives"]
    todo = _one(v for v in objectives["todos"] if v["completesSeq"] == seq)
    target, hint = _one(todo["targets"]), _one(todo["levelDetails"])
    source, local = _one(step["targetEobj"]), _one(step["todos"])
    link = _one(source["levelRows"])
    group = _one(v["listeners"] for v in objectives["sequences"] if v["seq"] == seq)
    names = [v["actorDefine"] for v in step["interactions"]]
    _guards(raw, seq, names, ["UI8AL"])
    row = _one(v for v in table["eobjs"] if v["eobjBaseId"] == actor)
    script = _one(v for v in story["scriptEventObjects"] if v["id"] == actor)
    role = "area-target" if area else "target"
    _check([v["id"] for v in group] == [raw["defines"][name]["value"] for name in names]
           and all(v["role"] == "present" and v["todoIndex"] == 255 for v in group[1:])
           and names[0] == script["instruction"] and step["interactions"][0]["headScene"] == scene
           and target["kind"] == group[0]["kind"] == "EObj" and group[0]["uint8A"] == 1
           and target["role"] == source["role"] == group[0]["role"] == role
           and actor == target["id"] == group[0]["id"] == source["eobjId"]
           and source["name"] == row["name"] == script["name"] == target["name"] == group[0]["name"]
           and todo["index"] == local["index"] == source["todoIndex"] == group[0]["todoIndex"] == seq-1
           and todo["qty"] == local["qty"] == 1 and not todo["standingBy"] and todo["countableNum"] == 255
           and step["counters"] == [dict(todoIndex=seq-1, var="UI8AL", max=0, label="client-lua-static")]
           and todo["levels"] == [link["levelRow"]] == [hint["levelId"]]
           and table["territory"] == hint["territoryId"] == link["territoryId"]
           and hint["position"] == link["position"] and row["instanceId"] == instance
           and row["layer"] == layer and row["evidence"]["position"] == "client-layout")
    if area:
        marker = _one(step["areaRows"])
        _check(hint["levelType"] == link["levelType"] == marker["levelType"] == 51
               and hint["object"] == link["eobjObject"] == 0 and marker["position"] == hint["position"]
               and marker["levelRow"] == hint["levelId"] != instance
               and math.dist(row["position"], hint["position"]) <= hint["radius"] == marker["radius"])
    else:
        _check(not step["areaRows"] and link["levelType"] == hint["levelType"] == 45
               and link["eobjObject"] == hint["object"] == actor and hint["levelId"] == instance
               and math.dist(row["position"], hint["position"]) < .001)
    return row


def _waits(ctx, route, table, layer):
    from msq_steps import _script

    # Both ToDos name the same object. Only the second wait plays the party
    # conversation. The dialogue on 28 answers 17 and leads directly to 29.
    # EventAction 12 has CastTime 5 in work/codex/lookups/05-event-actions.json.
    raw, story = ctx["raw"], ctx["story"]
    events = [v for v in story["questParams"] if v["instruction"].startswith("EVENT")]
    _check(events == [dict(instruction="EVENTACTION0", value=12)] and raw["defines"]["EVENTACTION0"]["value"] == 12
           and not story["content"]["popRanges"] and not ctx["definition"]["zone"]["popRanges"]
           and route[1]["op"] == "talk" and route[-1]["sites"][0]["territory"] == 960)
    for seq, scenes in ((2, [16, 17]), (3, [27, 28, 29])):
        step = ctx["definition"]["steps"][seq]
        _check(route[seq]["block"] == step["type"] == "wait-at-location")
        row = _object(ctx, step, table, layer, 2012358, 8960254, scenes[-1], False)
        header = _one(_one(h["steps"] for h in raw["scenes"] if h["scene"] == scenes[0]))
        _check(header["method"] == "return" and not header["args"] and not header.get("condition"))
        _script(ctx, scenes[1:])
        notice = _one(v for h in raw["scenes"] if h["scene"] == scenes[1]
                      for v in h["steps"] if v["method"] == "SystemTalk")
        _check("再等一等" in notice["text"] if seq == 2 else "還是沒有" in notice["text"])
        site = validate_site(ctx, "eobj", 2012358, 8960254, 960, row["position"], scenes)
        _check(not site["clips"] and site["fade"] is (seq == 3))
        route[seq] = dict(seq=seq, op="wait", block="", sites=[dict(site, eventAction=12)])


def _crystals(ctx, route, table, layer):
    from msq_steps import _script

    raw = ctx["raw"]
    _check(not any(v["instruction"].startswith("EVENT") for v in ctx["story"]["questParams"])
           and route[1]["sites"][0]["scenes"] == [3] and route[6]["sites"][0]["clips"] == [13]
           and route[7]["sites"][0]["instance"] == 8370975)
    for seq, (actor, instance, companion, layout, scene) in enumerate((
        (2011091, 8371044, 2011226, 8401582, 5),
        (2011093, 8371050, 2011227, 8401583, 7),
        (2011095, 8371054, 2011228, 8401584, 9),
        (2011097, 8371055, 2011229, 8401585, 11),
    ), 2):
        step = ctx["definition"]["steps"][seq]
        _check(route[seq]["block"] == "special-objective" and step["type"] == "interact-eobj")
        row = _object(ctx, step, table, layer, actor, instance, scene, True)
        # The unnamed second listener is the graphic that BindObject uses.
        # Its empty handler cannot stand in for investigating the named crystal.
        other = _one(v for v in table["eobjs"] if v["eobjBaseId"] == companion)
        calls = _one(h["steps"] for h in raw["scenes"] if h["scene"] == scene)
        empty = _one(_one(h["steps"] for h in raw["scenes"] if h["scene"] == scene+1))
        name = f"LOC_BIND_EOBJ_SOULCRYSTAL_{seq+1:02d}"
        _check(step["interactions"][1]["actorId"] == companion and raw["defines"][name]["value"] == layout
               and other["instanceId"] == layout and other["layer"] == layer and not other["name"]
               and other["position"] == row["position"] and other["evidence"]["position"] == "client-layout"
               and _one(v for v in calls if v["method"] == "BindObject")["args"] == [{"define": name}]
               and empty["method"] == "return" and not empty["args"] and not empty.get("condition")
               and all(v["kind"] == "camera" for v in calls if v.get("condition")))
        _script(ctx, [scene])
        site = validate_site(ctx, "eobj", actor, instance, 818, row["position"], [scene])
        _check(not site["clips"] and site["fade"])
        route[seq] = dict(seq=seq, op="interact", block="", sites=[site])

    # Scene 3 directs the player out of the hall to the first search area.
    # After the last crystal's movie, the only other pop is by the receiver.
    _check(any(v["method"] == "SystemTalk" and "議事堂的外面" in v.get("text", "")
               for h in raw["scenes"] if h["scene"] == 3 for v in h["steps"]))
    for seq, level, pin in zip((1, 6), _pop_rows(ctx), _LANDINGS, strict=True):
        zone, pop, point, yaw, bg, digest = pin
        terrain = _terrain(ctx["root"], zone)
        target = _one(route[seq+1]["sites"])
        _check(terrain[0] == bg and terrain[2:5] == ("field", "msq-packs", digest)
               and level["levelId"] == pop and level["levelType"] == 40 and level["object"] == 0
               and level["position"] == list(point) and level["territoryId"] == target["territory"] == zone
               and (seq == 1 or math.dist(point, target["position"]) < 3))
        if seq == 1:
            areas = [(s["seq"], area) for s in ctx["definition"]["steps"] for area in s["areaRows"]]
            _check([n for n, a in areas if math.dist(a["position"], point) <= a["radius"]] == [2])
        move = dict(pop=pop, territory=zone, position=list(point), yaw=yaw)
        route[seq] = dict(route[seq], sites=[dict(_one(route[seq]["sites"]), move=move)])


def _bind(ctx, stages):
    q = ctx["id"]
    lane, native, zone, layer, digest = _ROUTES[q]
    raw, story, dispatch, definition = (ctx[k] for k in ("raw", "story", "dispatch", "definition"))
    stats, items = raw["decode"]["stats"], definition["items"]
    _check(ctx["lane"] == lane and q == story["id"] == definition["questId"] == dispatch["questId"] == raw["questId"]
           and native == story["nativeId"] == definition["nativeId"] == dispatch["nativeId"] == raw["nativeId"]
           and stats["visited"] == stats["instructions"] and stats["args"] == stats["args_resolved"]
           and stats["unknown_ops"] == 0 and stats["conds_complex"] == (6 if q == 69312 else 0)
           and not any(items[k] for k in ("eventItems", "eventItemVars", "trade", "tradeScenes"))
           and not story["itemsUsed"] and not story["content"]["questBattles"] and not story["content"]["instanceContent"]
           and not any(dispatch[k] for k in ("override", "previousBuildDisagreements", "eventItemVars", "questBattleIds"))
           and [v["cutsceneId"] for v in definition["cutscenes"]]
           == [v["cutsceneId"] for v in story["cutscenes"]] == ([2322] if q == 69312 else [])
           and _fingerprint(ctx, stages) == digest)
    table = json.loads(_zone_file(ctx, zone)[0].read_bytes())
    _check(table["territory"] == zone)
    route = list(stages)
    (_waits if q == 69993 else _crystals)(ctx, route, table, layer)
    _check(not any(s["block"] for s in route) and not msq_batch.unbound_content(ctx, route))
    script = Counter(h["scene"] for h in raw["scenes"])
    for original, stage in zip(definition["steps"], route, strict=True):
        msq_batch.validate_stage(original, stage, script)
    return route


def bind(ctx, stages):
    """Return an independent complete plan, or leave the original blocks intact."""
    try:
        if ctx.get("id") in _ROUTES:
            return _bind(ctx, stages)
    except (ValueError, TypeError, KeyError, IndexError, AttributeError, OSError, OverflowError):
        pass
    return None
