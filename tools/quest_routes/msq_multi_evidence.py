"""Verify complete routes with multiple independent search objectives, or leave them closed."""
import json
import math

import msq_area_evidence as area
import msq_batch as batch
import msq_landing as landing
import msq_sites as sites
from msq_area_evidence import _check, _one
from msq_search_contact import _unconditional


# Pin the reviewed raw script, story, definition and scene dispatch together.
# Each contact gives sequence, actor, instance, territory and native scene.
# The first uses the ordinary area resolver. The remaining contacts need additional proofs.
_ROUTES = {
    69922: ("a773d568ff445b5ef63b15f84770373fc0778041baa3b51a8b2e6000d5ebeaa7",
            (6, 1038865, 8950257, 958, 35), (2, 1038858, 8950153, 958, 5), (5, 2012083, 8950247, 958, 24)),
    69953: ("732aacafff2497211de2f68ddba5278d8026f0aa893cd3bfaa98f92975678758",
            (3, 1040358, 8953421, 963, 17), (4, 1040359, 8953427, 963, 19)),
    69215: ("f433468faa29461eedf9b980e7b5be11d3906d2d47e6cfe9af21875c9366cac7",
            (1, 1027306, 7790767, 814, 3), (3, 1031753, 8132746, 814, 9)),
    69935: ("42d930e03cace79288578685446ccc3983e516ff5b97713468b2850617d560c3",
            (5, 2012176, 8949779, 959, 25), (1, 1038872, 8949226, 959, 2)),
}
_EXIT = (959, 8949267, "QST_AktKmc101", (-386.31, 169.004, 547.539), 1.05750465)


def _speech(ctx, step, entry, listeners, scene):
    import msq_steps as st

    raw = ctx["raw"]
    handler = _one(v for v in raw["scenes"] if v["scene"] == scene)
    calls = handler["steps"]
    if ctx["id"] != 69935:
        # One unconditional listener is omitted from the conditional hook.
        # Rebuild both complete hooks, including the other sequences.
        _check(len(listeners) == 1 and entry["confidence"] == "order-exact"
               and _one(step["interactions"])["pinned"] is True)
        _unconditional(ctx, step, entry)
        st._script(ctx, [scene], local=True)
        if ctx["id"] == 69215:
            # Both native answers affect only animation and rejoin before the reply.
            menu = _one(v for v in calls if v["kind"] == "menu")
            branches = [v for v in calls if v.get("condition")]
            _check(menu["id"] == menu["i"] == 132 and len(menu["texts"]) == 3
                   and [v["i"] for v in branches] == list(range(133, 140))
                   and [v["condition"] for v in branches] == ["ret#132 == 1"] * 3
                   + ["not (ret#132 == 1)"] * 4
                   and all(v["method"] in ("PlayActionTimeline", "WaitForActionTimeline") for v in branches)
                   and any(v.get("speakerKey") == "CHAINUZZ" and v["actor"] == "$2 (LOC_ACTOR_CHAINUZZ)"
                           for v in calls if v["kind"] == "talk"))
        else:
            _check({(v["actor"], v["speakerKey"]) for v in calls if v["kind"] == "talk"}
                   == {("target", "HANNISHMAN04417")})
        return

    # The race check precedes the camera setup. Keep the native handler intact.
    names = ["ACTOR1", "ACTOR2", "ACTOR3", "ACTOR4"]
    st._verify_hook(raw, step["seq"], names)
    jump = calls[0]
    _check([raw["defines"][k]["value"] for k in names] == [v["id"] for v in listeners]
           and handler["structureFlags"] == ["jmp"] and jump["kind"] == "jmp"
           and jump["raw"] == {"target": 40, "dir": "forward"}
           and jump["condition"] == "not (not p1:GetRace() == RACE_ROEGADYN)"
           and all(v["kind"] in st._PRESENTATION and v["method"] not in
                   ("LoadMovePosition", "ContinueEventBGMUntilWarp") for v in calls[1:])
           and all(v["method"] == "PlayTargetRelationCamera" for v in calls[1:] if v.get("condition"))
           and any(v["i"] > 40 and v["actor"] == "target" and v["speaker"] == listeners[0]["name"]
                   for v in calls if v["kind"] == "talk")
           and _one(v for v in calls if v["method"] == "return") is calls[-1]
           and not calls[-1].get("condition") and calls[-1]["args"] == [])


def _contact(ctx, pin):
    import msq_steps as st

    seq, actor, instance, zone, scene = pin
    steps, story = ctx["definition"]["steps"], ctx["story"]
    step, following = steps[seq], steps[seq + 1]["seq"]
    st._qualification(ctx, seq)
    todo = _one(t for t in story["objectives"]["todos"] if t["completesSeq"] == seq)
    target, marker = _one(todo["targets"]), _one(todo["levelDetails"])
    source, hint = _one(step["targetEnpc"]), _one(step["areaRows"])
    local, count = _one(step["todos"]), _one(step["counters"])
    entry = _one(v for v in ctx["dispatch"]["interactions"]
                 if v["sequence"] == seq and v["actor"]["id"] == actor)
    listeners = st._objective_listeners(ctx, seq, entry, area=True)
    lead = listeners[0]
    _check(step["type"] == "talk" and step["kinds"] == ["talk"] and not step["targetEobj"]
           and todo["qty"] == local["qty"] == 1 and todo["countableNum"] == 255 and not todo["standingBy"]
           and seq - 1 == local["index"] == todo["index"] == source["todoIndex"] == hint["todoIndex"]
           and count["var"] == "UI8AL" and count["max"] == 0 and count["label"] == "client-lua-static"
           and target["id"] == lead["id"] == source["enpcBaseId"] == actor
           and target["kind"] == lead["kind"] == "ENpcResident" and source["role"] == target["role"] == "area-target"
           and target["name"] == lead["name"] == source["name"] == entry["actor"]["name"]
           and marker["levelType"] == hint["levelType"] == 51 and marker["object"] == 0
           and todo["levels"] == [marker["levelId"]] == [hint["levelRow"]] and instance != marker["levelId"]
           and marker["territoryId"] == hint["territoryId"] == zone and marker["position"] == hint["position"]
           and marker["radius"] == hint["radius"] > 0 and not entry["needsFadeOrZoneMove"]
           and not any(v.get("completesStep") for v in step["interactions"]))
    test = " and ".join([f"not (p2 == {i})" for i in range(seq - 1)] + [f"p2 == {seq - 1}"])
    for key, args in (("GetTodoArgs", [{"expr": "p1:GetQuestUI8AL(p0:GetQuestId())"}, 0]), ("IsTodoChecked", [True])):
        op = _one(v for v in ctx["raw"]["hooks"][key]["steps"] if v.get("condition") == test)
        _check(op["method"] == "return" and op["args"] == args)
    _check(st._witness(ctx, step, "npc", actor, following, local=True, area=True) == [scene])
    _speech(ctx, step, entry, listeners, scene)

    table = json.loads(sites._zone_file(ctx, zone)[0].read_bytes())
    row = _one(r for r in table["npcs"] if r["enpcBaseId"] == actor)
    _check(table["territory"] == zone and row["instanceId"] == instance
           and row["evidence"]["position"] == "client-layout"
           and math.dist(row["position"], marker["position"]) <= marker["radius"])
    area._npc(ctx, source, row, "QST_" + story["nativeId"].split("_")[0], zone)
    site = sites.validate_site(ctx, "npc", actor, instance, zone, row["position"], [scene])
    return dict(seq=seq, op="talk", sites=[site], block="")


def _report(ctx, report):
    """The final conversation precedes the movie. Only successful turn-in transfers the player."""
    import msq_steps as st

    dispatch, raw = ctx["dispatch"], ctx["raw"]
    target = st._target(ctx, ctx["definition"]["steps"][-1], "npc")
    entry = _one(v for v in dispatch["interactions"] if v["sequence"] == 255 and v["completesStep"])
    lead = st._objective_listeners(ctx, 255, entry)[0]
    st._script(ctx, [30])
    lines = [v for v in raw["scenes"][30]["steps"] if v["kind"] == "talk"]
    _check(target[:3] == (1038876, 8949236, 959) and lead["id"] == target[0]
           and entry["confidence"] == "structure" and entry["headScene"] == 31
           and report["sites"] == [sites.validate_site(ctx, "npc", *target, [31])]
           and [v["scene"] for v in dispatch["unusedScenes"] if v["role"] != "empty-handler"] == [30]
           and len(lines) == 6 and all(v["actor"] == "target" and v["speaker"] == lead["name"] for v in lines))
    calls = raw["scenes"][31]["steps"]
    reward = _one(v for v in calls if v["method"] == "QuestReward")
    warp = _one((s["scene"], v) for s in raw["scenes"] for v in s["steps"]
                if v["method"] in ("ContinueEventBGMUntilWarp", "LoadMovePosition"))
    done = _one(v for v in calls if v["method"] == "QuestCompleted")
    _check(warp[0] == 31 and reward["i"] < warp[1]["i"] < done["i"]
           and warp[1]["condition"] == done["condition"] == "ret#8" and reward["id"] == 8)
    _check(_one(landing.review_pops(ctx).values())["pin"] == _EXIT)
    zone, pop, _, position, yaw = _EXIT
    following = batch.read(ctx["root"], batch.STORY / "msq/quests/69936.json")
    issuer = following["issuer"]["placement"]
    _check(following["id"] == 69936 and _one(following["requirements"]["previousQuests"])["id"] == ctx["id"]
           and issuer["levelId"] == 8949261 and issuer["territoryId"] == zone and issuer["levelType"] == 8
           and issuer["object"] == following["issuer"]["id"] == 1038880
           and issuer["position"] == [-382.273, 169.004, 549.696] and math.dist(issuer["position"], position) < 5)
    site = sites.validate_site(ctx, "npc", *target, [30, 31])
    _check(site["clips"] == [31] and site["fade"] is False)
    move = dict(territory=zone, pop=pop, position=list(position), yaw=yaw)
    return dict(report, sites=[dict(site, rewardScene=31, move=move)])



def _search_pin(ctx, seq, entry, source):
    """Include ambient actors without dialogue in the hook, never in the progress plan."""
    import msq_steps as st

    raw, dispatch = ctx["raw"], ctx["dispatch"]
    cross = dispatch["e28"]["crossCheck"]
    listeners = st._objective_listeners(ctx, seq, entry, area=True)
    names = [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq]
    silent = [v["actor"] for v in dispatch["noScene"] if v["sequence"] == seq]
    absent = (["ACTOR10"] if seq == 6 else []) + ["ACTOR5", "ACTOR6"]
    group = [v for v in dispatch["interactions"] if v["sequence"] == seq]
    _check(cross["readable"] and cross["orderConsistent"] and not cross["violations"] and not cross.get("conflicts")
           and [v["define"] for v in silent] == absent
           and all(v["id"] == raw["defines"][v["define"]]["value"] for v in silent)
           and len(names) == len(listeners) == len(set(names))
           and all((raw["defines"][key]["value"], raw["defines"][key]["kind"]) == (v["id"], v["kind"])
                   for key, v in zip(names, listeners))
           and group[0] is entry and entry["confidence"] == "order-dp" and entry["alignCost"] <= 0
           and source["pinned"] is False and not source["needsFadeOrZoneMove"] and not entry["needsFadeOrZoneMove"]
           and names[0] == entry["actor"]["define"] == source["actorDefine"]
           and [v["actor"]["define"] for v in group] == [k for k in names if k not in absent])
    st._verify_hook(raw, seq, names)


def _search_route(ctx, stages, pins):
    """69922 has three searches in Garlemald. The film returns to normal play on the same map."""
    import msq_steps as st

    raw, story, steps = ctx["raw"], ctx["story"], ctx["definition"]["steps"]
    out = list(stages)
    table = json.loads(sites._zone_file(ctx, 958)[0].read_bytes())
    _check(table["territory"] == 958 and not story["content"]["territoryParams"]
           and not ctx["definition"]["zone"]["territoryParams"])
    for seq, actor, instance, zone, scene in pins:
        step, following = steps[seq], steps[seq + 1]["seq"]
        st._qualification(ctx, seq)
        kind = "eobj" if seq == 5 else "npc"
        mapping, base = ("targetEobj", "eobjBaseId") if seq == 5 else ("targetEnpc", "enpcBaseId")
        source, hint = _one(step[mapping]), _one(step["areaRows"])
        todo = _one(t for t in story["objectives"]["todos"] if t["completesSeq"] == seq)
        marker, target, count = _one(todo["levelDetails"]), _one(todo["targets"]), _one(step["counters"])
        row = _one(v for v in table[kind + "s"] if v[base] == actor)
        _check(target["id"] == source["eobjId" if seq == 5 else base] == actor
               and target["name"] == source["name"] == row["name"]
               and target["role"] == source["role"] == "area-target"
               and todo["qty"] == _one(step["todos"])["qty"] == 1 and todo["countableNum"] == 255
               and not todo["standingBy"] and not step.get("eventActionId") and not step.get("eventItem")
               and seq - 1 == todo["index"] == count["todoIndex"] == hint["todoIndex"] == source["todoIndex"]
               and count["var"] == "UI8AL" and count["max"] == 0
               and hint["levelType"] == marker["levelType"] == 51 and marker["object"] == 0
               and hint["levelRow"] == marker["levelId"] != instance and hint["territoryId"] == marker["territoryId"] == zone
               and hint["position"] == marker["position"] and hint["radius"] == marker["radius"] > 0
               and row["instanceId"] == instance and row["layer"] == "QST_AktKmb107"
               and row["evidence"]["position"] == "client-layout"
               and math.dist(row["position"], marker["position"]) <= marker["radius"])
        _check(st._witness(ctx, step, kind, actor, following, area=True, pin_check=_search_pin) == [scene])
        st._script(ctx, [scene], local=True)
        calls = raw["scenes"][scene]["steps"]
        site = sites.validate_site(ctx, kind, actor, instance, zone, row["position"], [scene])
        if seq == 6:
            # No warp command, fade handoff or server choice accompanies film 2629.
            _check([v["method"] for v in calls] == ["BeginCutScene", "PlayCutScene", "EndCutScene",
                   "DisableSceneSkip", "Skip", "EnableSceneSkip", "return"]
                   and calls[1]["cutsceneIds"] == [_one(story["cutscenes"])["cutsceneId"]] == [2629]
                   and calls[4]["args"] == [{"define": "SKIP_FINALIZE_AUTO_FADEIN"}]
                   and not any(v.get("condition") for v in calls) and site["clips"] == [35])
            out[seq] = area.resolve(ctx, step, following, "special-objective")
            _check(out[seq] == dict(seq=seq, op="talk", sites=[site], block=""))
        elif seq == 2:
            area._npc(ctx, source, row, "QST_AktKmb107", zone)
            speech = next((v for v in calls if v["kind"] == "talk"), None)
            _check(speech and speech["actor"] == "target" and speech["speaker"] == target["name"]
                   and speech["speakerKey"] == "ALPHINAUD")
            out[seq] = dict(seq=seq, op="talk", sites=[site], block="")
        else:
            obj = _one(v for v in story["scriptEventObjects"] if v["id"] == actor)
            _check(obj["instruction"] == "EOBJECT3" and obj["name"] == target["name"]
                   and _one(source["levelRows"])["levelRow"] == marker["levelId"]
                   and [v["method"] for v in calls] == ["SystemTalk", "SystemTalk", "return"]
                   and all(v["speakerKey"] == "SYSTEM" and "血跡" in v["text"] for v in calls[:2]))
            out[seq] = dict(seq=seq, op="interact", sites=[site], block="")
    report = _one(out[-1]["sites"])
    _check(report["actor"] == 1038867 and report["instance"] == 8950275 and report["scenes"] == [47]
           and all(not v["block"] and _one(v["sites"])["territory"] == 958 and "move" not in v["sites"][0]
                   for v in out) and not batch.unbound_content(ctx, out))
    return out


def bind(ctx, stages):
    """Return the complete new route only if all gaps and neighbouring stages match."""
    import msq_steps as st

    try:
        q = ctx["id"]
        if q not in _ROUTES:
            return stages
        digest, *pins = _ROUTES[q]
        gaps = {i: v["block"] for i, v in enumerate(stages) if v["block"]}
        _check(gaps == {pin[0]: "special-objective" for pin in pins}
               and landing._digest([ctx[k] for k in ("raw", "story", "definition", "dispatch")]) == digest
               and stages == [sites.make_offer(ctx), *st.make_steps(ctx), sites.make_report(ctx)])
        if q == 69922:
            return _search_route(ctx, stages, pins)
        ordinary, special = pins
        out = list(stages)
        i = ordinary[0]
        out[i] = area.resolve(ctx, ctx["definition"]["steps"][i], stages[i + 1]["seq"], gaps[i])
        _check(out[i] is not None)
        out[special[0]] = _contact(ctx, special)
        for index, actor, instance, zone, scene in (ordinary, special):
            stage = out[index]
            site = _one(stage["sites"])
            _check(stage["seq"] == index and stage["op"] == ("talk" if site["kind"] == "npc" else "interact")
                   and site["actor"] == actor and site["instance"] == instance and site["territory"] == zone
                   and site["scenes"] == [scene] and site["clips"] == [] and "move" not in site)
        if q == 69935:
            out[-1] = _report(ctx, stages[-1])
        _check(all(not v["block"] for v in out) and not batch.unbound_content(ctx, out))
        return out
    except (ValueError, KeyError, TypeError, AttributeError, IndexError, OSError, OverflowError):
        return stages
