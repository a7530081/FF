"""Fortemps Manor. A territory event starts a conversation with bound actors.

The Level type 51 row identifies the objective on the map. Neither its radius
nor the separate type 40 PopRange is an instruction to teleport the player.
"""
import msq_batch as batch
import msq_sites as sites
from msq_arrival import LISTENER
from msq_delivery import _branch, _check, _one, _reply, _SEQ
from msq_landing import _digest


# Reviewed TC script, story, XDEF, dispatch and unmodified stage projections.
_SOURCE = "f1c99f28b6bc3e1d9f6e4161efdb78753c43a295c875cc9258867bb3a3d63a59"
_ERRORS = (KeyError, ValueError, TypeError, IndexError, AttributeError, OverflowError, OSError)


def _territory(ctx):
    from msq_steps import _qualification

    _qualification(ctx, 2)
    story, raw, definition = ctx["story"], ctx["raw"], ctx["definition"]
    step = definition["steps"][2]
    todo = _one(t for t in story["objectives"]["todos"] if t["completesSeq"] == 2)
    hint = _one(todo["levelDetails"])
    local = _one(step["areaRows"])
    _check(step["type"] == "unknown" and step["kinds"] == ["zone-arrival"]
           and not any(step.get(k) for k in ("targetEnpc", "targetEobj", "kills", "emotes", "alsoTypes"))
           and _one(step["todos"])["index"] == todo["index"] == local["todoIndex"] == 1
           and todo["qty"] == 1 and _one(todo["targets"])["id"] == LISTENER
           and step["counters"] == [dict(todoIndex=1, var="UI8AL", max=0, label="client-lua-static")]
           and hint["levelType"] == 51 and hint["object"] == 0 and hint["mapId"] == 222
           and hint["levelId"] == local["levelRow"] == 5912488 and hint["territoryId"] == 433
           and all(local[k] == hint[k] for k in ("levelType", "position", "territoryId", "radius")))
    _check(not story["content"]["questBattles"] and not story["content"]["instanceContent"]
           and not ctx["dispatch"]["questBattleIds"] and not story["itemsUsed"]
           and _one(story["content"]["territoryParams"])["territoryId"] == 433
           and _one(v["value"] for v in story["questParams"] if v["instruction"] == "TERRITORYTYPE0")
           == raw["defines"]["TERRITORYTYPE0"]["value"] == 433)
    hooks = raw["hooks"]
    for key, response in (("IsTodoChecked", [True]), ("GetTodoArgs", [{"expr": "p1:GetQuestUI8AL(p0:GetQuestId())"}, 0])):
        _reply(hooks[key]["steps"][2], response, _branch("p2", 1, prefix=""))
    names = ["BASE_ID_TERRITORY_TYPE", "ACTOR5", "ACTOR4", "ACTOR3"]
    listeners = _one(v["listeners"] for v in story["objectives"]["sequences"] if v["seq"] == 2)
    _check([v["id"] for v in listeners] == [LISTENER, 1012581, 1014643, 1014644]
           and listeners[0]["role"] == "content-result" and listeners[0]["uint8A"] == 15
           and listeners[0]["todoIndex"] == 1
           and all(v["role"] == "present" and v["todoIndex"] == 255
                   and v["id"] == raw["defines"][key]["value"]
                   for v, key in zip(listeners[1:], names[1:], strict=True)))
    for hook in ("IsAcceptEvent", "IsAnnounce"):
        prefix = _branch(_SEQ, 2)
        rows = [v for v in hooks[hook]["steps"] if v.get("condition", "").startswith(prefix + " and ")]
        for i, (key, call) in enumerate(zip(names, rows, strict=True)):
            _reply(call, [hook == "IsAcceptEvent" or i == 0], prefix + " and p3 == " + key)
            prefix += " and not (p3 == " + key + ")"
    return local


def _conversation(ctx):
    from msq_steps import _script

    raw, dispatch, definition = ctx["raw"], ctx["dispatch"], ctx["definition"]
    cross = dispatch["e28"]["crossCheck"]
    # The automatic alignment dropped the territory listener and assigned its
    # scene to Haurchefant. One offer pair plus 22 single scenes accounts for
    # all 23 native listeners. His own scene, immediately after arrival, is empty.
    order = cross["listenerOrder"]
    conflict = _one(cross["conflicts"])
    _check(cross["readable"] and cross["orderConsistent"] and not cross["violations"]
           and len(order) == cross["listeners"] == 23
           and [(v["sequence"], v["actorDefine"]) for v in order[12:18]] ==
           [(1, "ACTOR10"), (2, "BASE_ID_TERRITORY_TYPE"), (2, "ACTOR5"),
            (2, "ACTOR4"), (2, "ACTOR3"), (255, "ACTOR11")]
           and _one(dispatch["noScene"])["actor"]["id"] == LISTENER
           and conflict["sequence"] == 2 and conflict["actorDefine"] == "ACTOR5"
           and conflict["pipelineHead"] == 14 and conflict["isAcceptScenes"] == [15]
           and dispatch["unusedScenes"] == [dict(scene=15, role="empty-handler")])
    script = sites._script(ctx)
    _check(sorted(script) == list(range(24)) and len(script[15]) == 1)
    _reply(_one(script[15]), [])
    _script(ctx, [14])
    body = script[14]
    _check(all(not v.get("condition") and v.get("actor") != "target" and {"param": 2} not in v["args"]
               for v in body)
           and [v["method"] for v in body if v["kind"] == "fade"] == ["FadeIn", "FadeOut"]
           and [v["method"] for v in body[-3:]] == ["FadeOut", "WaitForFade", "return"])
    _reply(_one(v for v in body if v["method"] == "return"), [])
    for n, key in ((13, "EDMONT"), (16, "ALPHINAUD"), (17, "TATARU"), (18, "ALPHINAUD")):
        _check({v["speakerKey"] for v in script[n] if v["method"] == "Talk"} == {key})
    # Each speaker was explicitly bound to a layout in this room. No talk
    # recipient or host-side spawn is necessary for the conversation.
    anchors = (("LOC_ACTOR5", 5852745, 1012581, "HAURCHEFANT"),
               ("LOC_ACTOR0", 5852743, 1012584, "EDMONT"),
               ("LOC_ACTOR1", 5852741, 1012582, "ARTOIREL"),
               ("LOC_ACTOR2", 5852742, 1012583, "EMMANELLAIN"))
    bindings = [v for v in body if v["method"] == "BindCharacter"]
    for i, (binding, (key, instance, actor, voice)) in enumerate(zip(bindings, anchors, strict=True)):
        npc = _one(v for v in definition["sceneActors"] if v["enpcBaseId"] == actor)
        _check(binding["id"] == i and binding["args"] == [{"define": key}]
               and npc["territoryId"] == 433 and npc["levelRow"] == raw["defines"][key]["value"] == instance
               and {v["speakerKey"] for v in body if v["method"] == "Talk" and v["actor"] == f"${i}"} == {voice})
        sites._placement(ctx, "npc", actor, instance, 433, npc["position"])


def bind(ctx, route):
    """Leave unrelated objectives and all director-result battles closed."""
    try:
        if type(ctx["id"]) is not int or ctx["id"] != 67138 or type(route) is not list:
            return None
        docs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
        _check(ctx["root"] == batch.ROOT and _digest(docs + [route]) == _SOURCE
               and route[2] == batch.blocked(2, "objective-unknown")
               and _one(route[1]["sites"])["territory"] == 419 and _one(route[3]["sites"])["territory"] == 433)
        marker = _territory(ctx)
        _conversation(ctx)
        site = dict(kind="arrival", actor=LISTENER, instance=marker["levelRow"], territory=marker["territoryId"],
                    position=list(marker["position"]), scenes=[14], clips=[], fade=True)
        result = list(route)
        result[2] = dict(seq=2, op="arrival", sites=[site], block="")
        _check(not any(s["block"] for s in result) and not batch.unbound_content(ctx, result))
        return result
    except _ERRORS:
        return None


def matches(ctx, stage):
    from msq_steps import make_steps

    try:
        if ctx["id"] == 67138 and stage["seq"] == 2:
            result = bind(ctx, [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)])
            return result is not None and _digest(stage) == _digest(result[2]) and stage == result[2]
    except _ERRORS:
        pass
    return False
