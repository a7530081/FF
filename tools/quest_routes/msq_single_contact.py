"""Two single area conversations with independent listener and scene evidence."""
import json
import math

from msq_area_evidence import _check, _npc, _one
from msq_sites import _zone_file, make_offer, make_report, validate_site


# The shared Yugiri layout retains an earlier quest's layer name. Verify its
# actual quest handler and Level row instead of inferring a layer from the title.
_CONTACTS = {
    (68471, 1): ("StmBda326_02935", 1020053, 614, 6782475, "QST_StmBda322", 2),
    (69178, 2): ("LucKme113_03642", 1030293, 814, 7935270, "QST_LucKme113", 6),
}


def _announce(raw, seq, names):
    """Only the lead listener can announce progress, and only before the UI8AL guard."""
    from msq_steps import _NEGATED, _SEQUENCES
    got = []
    for call in raw["hooks"]["IsAnnounce"]["steps"]:
        condition = _NEGATED.sub("", call.get("condition") or "")
        if str(seq) in _SEQUENCES.findall(condition):
            terms = [v for v in condition.split(" and ") if v]
            _check(call["method"] == "return" and _SEQUENCES.fullmatch(terms[0])
                   and len(call["args"]) == 1 and type(call["args"][0]) is bool)
            got.append((call["args"][0], terms[1:]))
    expected = [(False, ["p3 == " + names[0], "1 <= p1:GetQuestUI8AL(p0:GetQuestId())"])]
    for i, name in enumerate(names):
        expected.append((i == 0, [f"not (p3 == {n})" for n in names[:i]] + ["p3 == " + name]))
    _check(got == expected)


def _camera_dialogue(ctx, scene, name):
    """Two race-specific cameras on the second answer have no server result."""
    from msq_steps import _hw_speaks, _script
    script = _one(v for v in ctx["raw"]["scenes"] if v["scene"] == scene)
    calls = script["steps"]
    menu = _one(v for v in calls if v["kind"] == "menu")
    _check(_hw_speaks(ctx["raw"], script, name) and menu["id"] == 90 and len(menu["args"]) == 3)
    arm = "not (ret#90 == 1)"
    race = "p1:GetRace() == RACE_LALAFELL"
    cameras = [v for v in calls if arm + " and " in (v.get("condition") or "")]
    _check([v["condition"] for v in cameras] == [arm + " and " + race, arm + " and not (" + race + ")"]
           and all(v["kind"] == "camera" and v["method"] == "PlayTargetRelationCamera"
                   and calls.index(v) > calls.index(menu) for v in cameras))
    # Check the same local answer on each race path. Keep both cameras and
    # all original commands in the delivered handler, without mutating inputs.
    for camera in cameras:
        path = [dict(v, condition=arm) if v is camera else v for v in calls if v not in cameras or v is camera]
        raw = dict(ctx["raw"], scenes=[dict(script, steps=path)])
        _script(dict(ctx, raw=raw), [scene], local=True)


def _pin_movie(ctx, seq, entry, binding):
    """The complete span from QuestAccepted to QuestReward has no spare dialogue slot."""
    from msq_steps import _verify_hook
    raw, d = ctx["raw"], ctx["dispatch"]
    _check(seq == 2 and not binding["pinned"] and entry["confidence"] == "order-dp"
           and entry["alignCost"] == 0 and not d["noScene"])
    _check(make_offer(ctx)["sites"][0]["scenes"] == [0, 1]
           and make_report(ctx)["sites"][0]["scenes"] == [12, 13])
    cross = d["e28"]["crossCheck"]
    ordered = sorted(d["interactions"], key=lambda v: v["headScene"])
    _check([(v["sequence"], v["actor"]["define"]) for v in ordered] ==
           [(v["sequence"], v["actorDefine"]) for v in cross["listenerOrder"]])
    listeners = [(s["seq"], v["id"]) for s in ctx["story"]["objectives"]["sequences"] for v in s["listeners"]]
    _check([(v["sequence"], v["actor"]["id"]) for v in ordered[1:]] == listeners
           and [v["actor"]["listenerRow"] for v in ordered[1:]] == list(range(len(listeners)))
           and ordered[4] is entry and ordered[9]["headScene"] == 12
           and all(v["actor"]["condition"] == [0, 0] and not v.get("isAcceptConflict")
                   and raw["defines"][v["actor"]["define"]]["value"] == v["actor"]["id"]
                   for v in ordered[1:]))
    _verify_hook(raw, 1, ["ACTOR1", "ACTOR0"])
    _check([v["scene"] for v in raw["scenes"]] == list(range(16)))
    available = []
    for n in range(2, 12):
        h = raw["scenes"][n]
        _check(h["handler"] == f"OnScene{n:05d}")
        if n in (5, 10):
            _check(h["steps"] == [dict(kind="return", method="return", args=[], i=0)]
                   and dict(scene=n, role="empty-handler") in d["unusedScenes"])
        else:
            _check(any(v["method"] != "return" for v in h["steps"]))
            available.append([n])
    _check([[s["scene"] for s in v["scenes"]] for v in ordered[1:9]] == available)
    _check([v["cutsceneIds"] for v in raw["scenes"][6]["steps"] if v["method"] == "PlayCutScene"] == [[2047]])


def _bind(ctx, step, following, spec):
    from msq_steps import _objective_listeners, _qualification, _script, _verify_hook, _witness
    native, actor, zone, instance, layer, scene = spec
    seq, story, d = step["seq"], ctx["story"], ctx["dispatch"]
    _check(ctx["id"] == story["id"] == ctx["definition"]["questId"] == ctx["raw"]["questId"] == d["questId"]
           and native == story["nativeId"] == ctx["definition"]["nativeId"] == ctx["raw"]["nativeId"] == d["nativeId"]
           and following == 255 and ctx["definition"]["steps"][-2] == step
           and ctx["definition"]["steps"][-1]["seq"] == following and step["type"] == "talk"
           and step["kinds"] == ["talk"] and not any(step.get(k) for k in (
               "targetEobj", "alsoTypes", "kills", "followAreas", "attunes", "emotes", "eventRanges", "standingBy",
               "eventActionId", "actionIds", "emoteIds", "tradeItems", "questBattleId", "eventItem",
               "dutyClearCfcId", "special")))
    _qualification(ctx, seq)
    todo = _one(v for v in story["objectives"]["todos"] if v["completesSeq"] == seq)
    target, hint = _one(todo["targets"]), _one(todo["levelDetails"])
    source, area, local = _one(step["targetEnpc"]), _one(step["areaRows"]), _one(step["todos"])
    _check(todo["qty"] == local["qty"] == 1 and type(todo["qty"]) is type(local["qty"]) is int
           and not todo["standingBy"] and todo["countableNum"] == 255 and _one(step["counters"])["max"] == 0
           and todo["index"] == local["index"] == source["todoIndex"] == area["todoIndex"]
           and todo["levels"] == [area["levelRow"]] == [hint["levelId"]] and instance != hint["levelId"]
           and zone == area["territoryId"] == hint["territoryId"] and hint["object"] == 0
           and area["levelType"] == hint["levelType"] == 51 and area["position"] == hint["position"]
           and math.isfinite(hint["radius"]) and area["radius"] == hint["radius"] > 0 and target["kind"] == "ENpcResident"
           and target["role"] == source["role"] == "area-target" and target["id"] == source["enpcBaseId"] == actor)
    group = [v for v in d["interactions"] if v["sequence"] == seq]
    entry = _one(v for v in group if v["actor"]["id"] == actor)
    binding = _one(v for v in step["interactions"] if v["actorId"] == actor)
    listeners = _objective_listeners(ctx, seq, entry, area=True)
    cross = d["e28"]["crossCheck"]
    names = [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq]
    _check(listeners[0]["name"] == source["name"] == target["name"] == entry["actor"]["name"]
           and listeners[0]["kind"] == "ENpcResident" and len({v["id"] for v in listeners}) == len(listeners)
           and cross["readable"] and cross["orderConsistent"] and not cross["violations"] and not cross.get("conflicts")
           and not d.get("override") and not d.get("previousBuildDisagreements")
           and names[0] == binding["actorDefine"] and len(names) == len(set(names)) == len(listeners)
           and all(ctx["raw"]["defines"][k]["value"] == v["id"] and ctx["raw"]["defines"][k]["kind"] == v["kind"]
                   for k, v in zip(names, listeners))
           and not any(v["completesStep"] for v in group + step["interactions"])
           and not any(v.get("needsFadeOrZoneMove") for v in (binding, entry))
           and not any(v.get(k) for v in entry["scenes"] for k in ("offer", "accepted", "reward", "completed")))
    _verify_hook(ctx["raw"], seq, names)
    _announce(ctx["raw"], seq, names)
    if seq == 1:
        _check(binding["pinned"] is True and entry["confidence"] == "join")
        _camera_dialogue(ctx, scene, source["name"])
    else:
        _check(binding["pinned"] is False and entry["confidence"] == "order-dp")
        _script(ctx, [scene])
    scenes = _witness(ctx, step, "npc", actor, following, area=True, pin_check=_pin_movie)
    _check(scenes == [scene])
    table = json.loads(_zone_file(ctx, zone)[0].read_bytes())
    row = _one(v for v in table["npcs"] if v["enpcBaseId"] == actor)
    _check(table["territory"] == zone and row["instanceId"] == instance and row["layer"] == layer
           and row["evidence"]["position"] == "client-layout" and row["spawn"]["questIds"] == [ctx["id"]]
           and math.dist(row["position"], hint["position"]) <= hint["radius"])
    _npc(ctx, source, row, layer, zone)
    site = validate_site(ctx, "npc", actor, instance, zone, row["position"], scenes)
    _check(site["scenes"] == scenes and site["clips"] == ([] if seq == 1 else [6]))
    return dict(seq=seq, op="talk", sites=[site], block="")


def resolve(ctx, step, following, reason):
    if reason == "special-objective" and (spec := _CONTACTS.get((ctx["id"], step["seq"]))):
        try:
            return _bind(ctx, step, following, spec)
        except (ValueError, KeyError, TypeError, AttributeError, OSError, IndexError, OverflowError):
            pass
    return None
