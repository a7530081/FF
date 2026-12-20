"""Prove a single interaction inside a type-51 search hint using existing TC records."""
import json
import math
import re

from msq_sites import _zone_file, validate_site


def _check(ok):
    if not ok:
        raise ValueError("special-objective")


def _one(rows):
    row, = rows
    return row


def _npc(ctx, source, row, layer, zone):
    actor, instance = row["enpcBaseId"], row["instanceId"]
    script = _one(v for v in ctx["story"]["scriptActors"] if v["id"] == actor)
    handler = _one(h for h in row["handlers"] if h["kind"] == "Quest" and h["questId"] == ctx["id"])
    _check(handler["handlerId"] == ctx["id"] and handler["evidence"] == "client-sheet"
           and row["name"] == script["name"] == source["name"])
    spawn, table = row["spawn"], source["npcTable"]
    numbered = re.fullmatch(re.escape(layer) + r"_\d{3}", row["layer"])
    if spawn["policy"] == "standing":
        # A permanent NPC must have both an exact Level row and an explicit quest handler.
        _check(not spawn["questIds"] and re.fullmatch(r"(QST|PUB)_ENPC_\d{3}_HANDLER", row["layer"]))
    else:
        _check(spawn["policy"] == "quest-gated" and spawn["questIds"] == [ctx["id"]]
               and (row["layer"] == layer or numbered))
    if not script.get("placementCandidates"):
        # DT 70908 has no Level actor row. The unique client layout itself is quest-bound.
        _check(ctx["lane"].startswith("dt-") and numbered and row["layerClass"] == "quest" and row["levelRow"] is None
               and table["status"] == "no-level-row-candidate" and not source["levelRowCandidates"]
               and all(source[k] is None for k in ("levelRow", "territoryId", "position")))
        return
    point = _one(script["placementCandidates"])
    _check(point["object"] == actor and point["levelType"] == 8 and table["status"] == "ok"
           and point["levelId"] == table["instanceId"] == row["levelRow"]["row"] == instance
           and point["territoryId"] == table["territory"] == row["levelRow"]["territory"] == zone
           and table["policy"] == spawn["policy"] and table["layer"] == row["layer"]
           and math.dist(point["position"], row["position"]) < .01
           and source["territoryId"] in (None, point["territoryId"])
           and source["levelRow"] in (None, instance)
           and (source["position"] is None or math.dist(source["position"], row["position"]) < .01))


def _resolve(ctx, step, following):
    from msq_steps import _objective_listeners, _qualification, _script, _verify_hook, _witness

    seq, typ = step["seq"], step["type"]
    story, dispatch = ctx["story"], ctx["dispatch"]
    order = ctx["definition"]["steps"]
    _check(ctx["id"] != 66726 and 0 < seq < 255 and typ in ("talk", "interact-eobj")
           and ctx["id"] == story["id"] == ctx["raw"]["questId"] == dispatch["questId"]
           and ctx["id"] == ctx["definition"]["questId"]
           and _one(b["seq"] for a, b in zip(order, order[1:]) if a == step) == following
           and not step.get("alsoTypes") and step["kinds"] == [typ]
           and not any(step.get(k) for k in ("kills", "followAreas", "attunes", "emotes", "eventRanges",
               "eventActionId", "actionIds", "emoteIds", "tradeItems", "questBattleId", "standingBy",
               "eventItem", "dutyClearCfcId", "special")))
    _qualification(ctx, seq)
    npc = typ == "talk"
    kind, key, sheet = ("npc", "enpcBaseId", "ENpcResident") if npc else ("eobj", "eobjId", "EObj")
    todo = _one(v for v in story["objectives"]["todos"] if v["completesSeq"] == seq)
    local, target = _one(step["todos"]), _one(todo["targets"])
    hint, area = _one(todo["levelDetails"]), _one(step["areaRows"])
    actor, ti, zone = target["id"], todo["index"], hint["territoryId"]
    source = _one(step["targetEnpc" if npc else "targetEobj"])
    _check(type(todo["qty"]) is type(local["qty"]) is int and todo["qty"] == local["qty"] == 1
           and todo["countableNum"] == 255 and not todo["standingBy"] and local["index"] == ti
           and hint["levelType"] == area["levelType"] == 51 and hint["object"] == 0
           and todo["levels"] == [hint["levelId"]] and hint["position"] == area["position"]
           and type(hint["radius"]) in (int, float) and math.isfinite(hint["radius"])
           and hint["radius"] == area["radius"] > 0 and zone == area["territoryId"]
           and target["kind"] == sheet and target["role"] == "area-target" and source[key] == actor
           and not step["targetEobj" if npc else "targetEnpc"])
    listeners = _one(v["listeners"] for v in story["objectives"]["sequences"] if v["seq"] == seq)
    lead = listeners[0]
    _check(lead["role"] == "area-target" and lead["todoIndex"] == ti and lead["id"] == actor
           and lead["kind"] == sheet and lead["uint8A"] == 1 and lead["name"] == source["name"] == target["name"]
           and all(v["role"] == "present" and v["todoIndex"] == 255 for v in listeners[1:]))
    group = sorted((v for v in dispatch["interactions"] if v["sequence"] == seq),
                   key=lambda v: v["headScene"])
    entry, binding = group[0], _one(v for v in step["interactions"] if v["actorId"] == actor)
    _check(entry["actor"]["id"] == actor and entry["actor"]["define"] == binding["actorDefine"]
           and not any(v.get("needsFadeOrZoneMove") for v in (entry, binding))
           and not any(v.get(k) for v in entry["scenes"] for k in ("offer", "accepted", "reward", "completed")))
    hw = ctx["lane"] == "hw-2"
    if hw:
        # This schema keeps the counter on the ToDo and the actual instance on targetEobj.
        _check(not npc and "counters" not in step and local["counter"] == "UI8AL"
               and local["counterMax"] == 0 and local["levels"] == [area]
               and area["levelId"] == hint["levelId"] and area["object"] == 0
               and not dispatch["noScene"] and not dispatch["unassignedBranches"]
               and not dispatch["eventItemVars"] and not dispatch["questBattleIds"]
               and not ctx["definition"]["eventItems"] and not ctx["definition"]["eventItemVars"]
               and _one(v for v in group if v["completesStep"]) is entry
               and _one(v for v in step["interactions"] if v["completesStep"]) is binding
               and all(v["confidence"] == "order-exact" for v in group)
               and all(v["headScene"] == entry["headScene"] + i for i, v in enumerate(group)))
        names = [v["actor"]["define"] for v in group]
        _check([v["actor"]["id"] for v in group] == [v["id"] for v in listeners])
    else:
        # A nearby unpinned EObj may actually be a continuation of the first
        # interaction (67995). Require an independent speaker join on the right.
        right = min((v for v in dispatch["interactions"] if v["headScene"] > entry["headScene"]),
                    key=lambda v: v["headScene"])
        _check(right["confidence"] == "join" and right["actor"]["listenerKind"] == "npc"
               and (right is group[1] and right["actor"]["id"] in {v["id"] for v in listeners[1:]}
                    if len(group) > 1 else right["sequence"] == following))
        _objective_listeners(ctx, seq, entry, area=True)
        count = _one(step["counters"])
        cross = dispatch["e28"]["crossCheck"]
        names = [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq]
        _check(source["role"] == "area-target" and source["todoIndex"] == area["todoIndex"] == ti
               and area["levelRow"] == hint["levelId"] and count["todoIndex"] == ti
               and count["var"] == "UI8AL" and count["max"] == 0 and cross["readable"]
               and not cross.get("conflicts") and not any(v["sequence"] == seq for v in cross["violations"])
               and not any(v["completesStep"] for v in group + step["interactions"])
               and ((binding["pinned"] is False and entry["confidence"] == "order-dp")
                    or (binding["pinned"] is True and entry["confidence"] in ("join", "order-exact", "speaker-pair"))))
    _check(names[0] == binding["actorDefine"] and len(set(names)) == len(names) == len(listeners)
           and len({v["id"] for v in listeners}) == len(names) and all(
               ctx["raw"]["defines"][name]["value"] == v["id"] and ctx["raw"]["defines"][name]["kind"] == v["kind"]
               for name, v in zip(names, listeners)))
    _verify_hook(ctx["raw"], seq, names)
    scenes = _witness(ctx, step, kind, actor, following, local=True, area=True)
    _script(ctx, scenes, local=True)

    table = json.loads(_zone_file(ctx, zone)[0].read_bytes())
    base = "enpcBaseId" if npc else "eobjBaseId"
    row = _one(r for r in table["npcs" if npc else "eobjs"] if r[base] == actor)
    instance, pos = row["instanceId"], row["position"]
    layer = "QST_" + story["nativeId"].split("_")[0]
    _check(table["territory"] == zone and row["evidence"]["position"] == "client-layout"
           and instance != hint["levelId"] and math.dist(pos, hint["position"]) <= hint["radius"])
    if npc:
        _check(source.get("areaRows", todo["levels"]) == todo["levels"])
        _npc(ctx, source, row, layer, zone)
    elif hw:
        link = _one(source["rows"])
        _check(link["instanceId"] == instance and link["territoryId"] == zone and link["position"] == pos
               and link["layer"] == row["layer"] == layer and not source["missingDatum"])
    else:
        link = _one(source["levelRows"])
        _check(link["levelRow"] == hint["levelId"] and link["levelType"] == 51 and link["eobjObject"] == 0
               and link["territoryId"] == zone and link["position"] == hint["position"]
               and link["radius"] == hint["radius"] and row["layer"] == layer)
    site = validate_site(ctx, kind, actor, instance, zone, pos, scenes)
    return dict(seq=seq, op="talk" if npc else "interact", sites=[site], block="")


# The older HW projection calls a search for a named NPC "enter-area".
# The circle locates the search only. A real talk with the correct placement
# and the normal scene return are required. Pin all four inputs together.
_SEARCHES = {
    67532: (1, 2, "THEPOORA01996", "c8ed0ce50150103ca2406c30297320d848f1f795c49bd1e40dc2fa4dc0424b3f"),
    67165: (3, 8, "CID", "3ffee351b3a2f664fbc511bb4e4ab72f539b295bc213395747e3bebe4d37ba4e"),
}


def _search(ctx, stages):
    from msq_landing import _digest, review_pops
    from msq_steps import _qualification
    q = ctx["id"]
    seq, scene, speaker, fingerprint = _SEARCHES[q]
    _check(_digest([ctx[k] for k in ("raw", "story", "definition", "dispatch")]) == fingerprint
           and stages[-2]["seq"] == seq and stages[-2]["block"] == "enter-area" and
           stages[-1]["op"] == "complete" and not any(s["block"] for s in stages[:-2]))
    _qualification(ctx, seq)
    step = ctx["definition"]["steps"][-2]
    todo = _one(t for t in ctx["story"]["objectives"]["todos"] if t["completesSeq"] == seq)
    area, target = _one(step["areaRows"]), _one(step["targetEnpc"])
    actor, zone, placement = target["enpcBaseId"], target["territoryId"], target["levelRow"]
    _check(todo["targets"] == [dict(id=actor, kind="ENpcResident", role="area-target", name=target["name"])]
           and todo["qty"] == 1 and step["type"] == "enter-area" and area["levelType"] == 51
           and not area["object"] and area["territoryId"] == zone and placement != area["levelId"])
    npc = _one(r for r in json.loads(_zone_file(ctx, zone)[0].read_bytes())["npcs"]
               if r["enpcBaseId"] == actor and r["instanceId"] == placement)
    _check(npc["spawn"]["policy"] == "quest-gated" and q in npc["spawn"]["questIds"]
           and npc["name"] == target["name"] and math.dist(npc["position"], target["position"]) < .01
           and math.dist(npc["position"], area["position"]) <= area["radius"]
           and any(h["kind"] == "Quest" and h["handlerId"] == q for h in npc["handlers"]))
    calls = _one(v["steps"] for v in ctx["raw"]["scenes"] if v["scene"] == scene)
    _check({c.get("speakerKey") for c in calls if c["method"] == "Talk" and c["actor"] == "target"} == {speaker}
           and _one(c for c in calls if c["method"] == "return") is calls[-1] and not calls[-1]["args"])
    site = validate_site(ctx, "npc", actor, placement, zone, target["position"], [scene])
    report = _one(stages[-1]["sites"])
    if q == 67532:
        # All menu responses except answer 1 cancel this same scene.
        _check(ctx["dispatch"]["unusedScenes"] == [scene] and not site["fade"]
               and [c["condition"] for c in calls if c["method"] == "CancelEventScene"] ==
               ["not (ret#4 == 1) and ret#4 == 2", "not (ret#4 == 1) and not (ret#4 == 2)"])
    else:
        # Fade out in 419, then the only quest pop in 418 faces the receiver.
        # The order of his dialogue, movie and reward is inferred, not a capture.
        dest, pop, layer, point, yaw = _one(review_pops(ctx).values())["pin"]
        _check(ctx["dispatch"]["unusedScenes"] == [13, 14] and site["fade"] and
               (dest, pop, layer) == (418, 5907906, "QST_HeaVna328") and
               (report["actor"], report["instance"], report["territory"]) == (1012714, 5859587, dest)
               and report["scenes"] == [15] and math.dist(report["position"], point) <= 2)
        site["move"] = dict(territory=dest, pop=pop, position=list(point), yaw=yaw)
        report = validate_site(ctx, "npc", report["actor"], report["instance"], dest,
                               report["position"], [13, 14, 15])
        _check(report["clips"] == [14] and not report["fade"])
        report["rewardScene"] = 15
    return [*stages[:-2], dict(seq=seq, op="talk", sites=[site], block=""), dict(stages[-1], sites=[report])]


def bind_search(ctx, stages):
    if ctx["id"] in _SEARCHES:
        try:
            return _search(ctx, stages)
        except (ValueError, KeyError, TypeError, IndexError, AttributeError, OSError, OverflowError):
            pass
    return None


def resolve(ctx, step, following, reason):
    """An ambiguous area retains the original refusal. Never grant credit for entering it."""
    if reason == "special-objective" and step.get("areaRows"):
        try:
            return _resolve(ctx, step, following)
        except (ValueError, TypeError, KeyError, AttributeError, IndexError, OSError, OverflowError):
            pass
    return None
