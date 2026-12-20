"""Bind the two Yanxia searches to placed actors, not the Level 51 area centres.

An interview has a lead and a repeat. Dispatch aligns only one scene per
listener, so use the next sequence's ambient interaction to identify the
repeat. A site or script change invalidates the whole reviewed route.
"""
import json
import math

import msq_sites as sites
import msq_target_flags as flags
from msq_area_evidence import _check, _one
from msq_landing import _digest, review_pops

# Raw script, Quest, definition, scene dispatch and original route.
_SOURCE = {
    68561: "4169c5993995d0c4235e14a11e20a1ebd39d00b33458237d3a55c13fb3099bb6",
    68607: "c2ae8fc65af7ed305fe19b76ff363844e8a82206c726d7c4047a30cb4b190b60",
}
_ERRORS = (ValueError, KeyError, IndexError, TypeError, OSError, OverflowError, AttributeError)


def _point(ctx, table, seq, actor, instance, name, layer, order):
    from msq_steps import _qualification

    _qualification(ctx, seq)
    step = ctx["definition"]["steps"][-1 if seq == 255 else seq]
    obj = ctx["story"]["objectives"]
    todo = _one(t for t in obj["todos"] if t["completesSeq"] == seq)
    entry = _one(x for x in ctx["dispatch"]["interactions"]
                 if x["sequence"] == seq and x["actor"]["id"] == actor)
    listener = _one(x for x in _one(z for z in obj["sequences"] if z["seq"] == seq)["listeners"]
                    if x["id"] == actor)
    target, hint = _one((v, h) for v, h in zip(todo["targets"], todo["levelDetails"], strict=True)
                        if v["id"] == actor)
    npc = name.startswith("ACTOR")
    kind, base = ("npc", "enpcBaseId") if npc else ("eobj", "eobjBaseId")
    row = _one(v for v in table[kind + "s"] if v[base] == actor)
    _check(step["seq"] == seq and ctx["raw"]["defines"][name]["value"] == actor
           and entry["actor"]["define"] == name and entry["actor"]["condition"] == [0, 0]
           and listener["todoIndex"] == todo["index"] and listener["uint8A"] == 1
           and all(target[k] == listener[k] for k in ("kind", "role", "name"))
           and row["instanceId"] == instance and row["layer"] == layer
           and row["name"] == target["name"] and row["evidence"]["position"] == "client-layout"
           and hint["territoryId"] == 614)
    if seq == 255:
        _check(not npc and target["role"] == "target" and hint["levelType"] == 45
               and hint["levelId"] == instance and hint["object"] == actor
               and math.dist(row["position"], hint["position"]) < .01)
    else:
        _check(target["role"] == "area-target" and hint["levelType"] == 51 and not hint["object"]
               and hint["levelId"] != instance and math.dist(row["position"], hint["position"]) <= hint["radius"])
    if not npc:
        # Type 51 is a search hint only. Pin the actual placed object in
        # the quest layer, including the vertical level of the third stop.
        _check(row["position"] == {
            7350630: [67.2062, 17.4546, 349.3317],
            7445689: [457.2975, 31.2738, 234.8095],
            7445690: [545.39, 84.7112, 126.3547],
            7350631: [546.9615, 72.132, 39.8012],
        }[instance])
    else:
        src = _one(v for v in step["targetEnpc"] if v["enpcBaseId"] == actor)
        match = src["npcTable"]
        pin = _one(match["instances"])
        _check(not match["ambiguous"] and match["territory"] == 614 and match["status"] == "ok"
               and pin["instanceId"] == instance and math.dist(pin["position"], row["position"]) < .01
               and pin["policy"] == row["spawn"]["policy"] and
               (pin["policy"] == "standing" or pin["policy"] == "quest-gated"
                and ctx["id"] in row["spawn"]["questIds"])
               and any(h["kind"] == "Quest" and h["handlerId"] == h["questId"] == ctx["id"]
                       and h["evidence"] == "client-sheet" for h in row["handlers"]))
    return sites.validate_site(ctx, kind, actor, instance, 614, row["position"], order)


def _interviews(ctx, table, seq, group, ids, base, layer):
    step = ctx["definition"]["steps"][seq]
    _check(step["type"] == "talk" and len(flags._targets(ctx, step, "UI8AL", group)) == 2)
    flags._window(ctx, step, group)
    entries = []
    guards = ctx["raw"]["hooks"]["IsAnnounce"]["steps"]
    for i, (target, instance) in enumerate(zip(group, ids, strict=True)):
        name = f"ACTOR{base+i}"
        test = f"p3 == {name} and 2 <= p1:GetQuestUI8AL(p0:GetQuestId())"
        guard = _one(v for v in guards if v.get("condition", "").endswith(test))
        _check(guard["args"] == [False] and f"== SEQ_{seq} and " in guard["condition"])
        flags._binding(ctx, step, target, name, base+i-1, group)
        flags._dialogues(ctx, target, ctx["definition"]["steps"][seq+1], name)
        entries.append(_point(ctx, table, seq, target.actor, instance, name, layer, [target.first]))
    return dict(seq=seq, op="talk", counter="UI8AL", sites=entries, block="")


def _move(points, pop, layer, point, yaw):
    _check(points[pop]["pin"] == (614, pop, layer, point, yaw))
    return dict(territory=614, pop=pop, position=list(point), yaw=yaw)


def _soldiers(ctx, route, table, calls, points):
    from msq_steps import _script

    _check(set(points) == {7186110} and calls[8][0]["method"] == "LoadMovePosition"
           and calls[8][0]["args"] == [{"define": "LOC_MARKER_01"}]
           and _one(v["cutsceneIds"] for v in calls[7] if v["method"] == "PlayCutScene") == [1679]
           and _one(v["cutsceneIds"] for v in calls[24] if v["method"] == "PlayCutScene") == [1680])
    _script(ctx, [6, 7, 18, 24])
    first = _one(route[1]["sites"])
    lead = sites.validate_site(ctx, "npc", 1024842, 7186101, 614, first["position"], [6, 7, 8])
    _check(lead["clips"] == [7] and lead["fade"])
    lead["move"] = _move(points, 7186110, "QST_StmBdc104", (177.208, 5.17, -418.498), 1.90770485)
    # EVENTRANGE0 has no ToDo and only selects a mount state. Do not turn it
    # into a third interview, a battle or automatic credit for walking in.
    group = (flags.Target(1019285, 9, "HANAME", 21), flags.Target(1019286, 11, "KAIDATE", 22))
    two = _interviews(ctx, table, 2, group, (6844069, 6844070), 6, "QST_ENPC_001_HANDLER")
    guard = _point(ctx, table, 3, 1024846, 7186122, "ACTOR12", "QST_StmBdc104", [18])
    _check([v.get("speakerKey") for v in calls[18] if v["method"] == "Talk"
            and v["actor"] == "target"] == ["RESISTANCE03025"])
    return [route[0], dict(route[1], sites=[lead]), two, dict(seq=3, op="talk", sites=[guard], block=""),
            *route[4:]]


def _hat(ctx, route, table, calls, points):
    layer = "QST_StmBdd102_002"
    _check(set(points) == {7356097, 7356098}
           and any(v["method"] == "CreateObject" and v["args"][0] == {"define": "LOC_OBJ_01"}
                   for v in calls[18]))
    start = _move(points, 7356097, layer, (-466.086, 1.23, 540.147), 1.81067434)
    end = _move(points, 7356098, layer, (468.691, 70.3, -59.684), -2.42223046)
    group = (flags.Target(1019297, 4, "GYOSAN", 10), flags.Target(1019303, 6, "GYOKU", 11))
    two = _interviews(ctx, table, 1, group, (6844068, 6844086), 3, "QST_ENPC_004_HANDLER")
    result = [dict(route[0], sites=[dict(_one(route[0]["sites"]), move=start)]), two]
    # Parameter order implies two short lookouts, one longer search, then
    # examining the hat. Empty handlers before each message are not proof
    # of a completed cast. The host still requires a timed acknowledgement.
    rows = ((2, 2009474, 7350630, 68, [8, 9], 28), (3, 2009527, 7445689, 68, [12, 13], 29),
            (4, 2009528, 7445690, 41, [14, 15], 30), (255, 2009475, 7350631, 1, [16, 17, 18, 19], 40))
    _check([ctx["raw"]["defines"][f"EVENTACTION{i}"]["value"] for i in range(3)] == [68, 41, 1])
    for i, (seq, actor, instance, action, order, line) in enumerate(rows):
        site = _point(ctx, table, seq, actor, instance, f"EOBJECT{i}", layer, order)
        message = calls[order[1]]
        _check(calls[order[0]] == [dict(method="return", kind="return", args=[], i=0)]
               and [v["method"] for v in message] == ["SystemTalk", "Wait", "return"]
               and message[0]["textKey"].endswith(f"_{line:03d}") and message[-1]["args"] == [])
        if seq == 255:
            movie, reward, complete = (calls[19][k] for k in (2, 13, 14))
            _check(site["clips"] == [19] and site["fade"] and calls[19][0]["method"] == "StopEventBGM"
                   and movie["method"] == "PlayCutScene" and movie["cutsceneIds"] == [1694]
                   and reward["method"] == "QuestReward" and not reward.get("condition")
                   and complete["method"] == "QuestCompleted" and complete["condition"] == "ret#13"
                   and calls[19][23]["args"] == [{"result": 13}, {"expr": "ret#13[1]"}])
            site.update(rewardScene=19, move=end)
        result.append(dict(seq=seq, op="complete" if seq == 255 else "wait", block="",
                           sites=[dict(site, eventAction=action)]))
    return result


def bind(ctx, route):
    try:
        q = ctx["id"]
        if q not in _SOURCE or ctx["lane"] != "sb-4":
            return None
        _check(_digest([ctx[k] for k in ("raw", "story", "definition", "dispatch")] + [route]) == _SOURCE[q])
        table = json.loads(sites._zone_file(ctx, 614)[0].read_bytes())
        _check(table["territory"] == 614)
        return (_soldiers if q == 68561 else _hat)(ctx, route, table, sites._script(ctx), review_pops(ctx))
    except _ERRORS:
        return None


def matches(ctx, stage):
    from msq_steps import make_steps

    try:
        if ctx["id"] not in _SOURCE:
            return False
        result = bind(ctx, [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)])
        return bool(result and stage in result)
    except _ERRORS:
        return False
