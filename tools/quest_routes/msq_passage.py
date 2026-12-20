"""Two listeners on one objective: departure is transport, destination arrival advances.

A generated dispatch can associate the first film with the NPC even though the
native territory hook comes first. Match both listener rows, the two return
signatures and the actual source and destination layouts. Never infer a win.
"""
import re

import msq_landing
from msq_sites import validate_site

# Reviewed, adjacent arrival / gate slots, plus optional confirmed post-reward warp.
# Scoped by sheet event, not by a generic NPC name or the first free scene slot.
_PASSAGES = {
    # quest: (source actor, gate instance, destination marker, movie, final warp scene)
    68008: (1020463, 6843417, 6997879, 1403, None),
    68860: (1028303, 7944369, 7928649, 2002, None),
    70401: (1046686, 10312697, 10312801, 3274, None),
    70407: (1046542, 10261501, 10284568, 3280, 15),
    70469: (1048053, 10412983, 10413036, 3356, 11),
}
# Last objective before reporting. The adjacent stations need not be in the
# harbour or the audience room. Keep both identities and all reviewed handlers.
# native, sequence, gate NPC / instance, destination / hint, main scene,
# previous and report sites, handlers whose arguments and branches were reviewed.
_VISITS = {
    67135: ("HeaVna201_01599", 1, 1001029, 4054953, 198, 5866511, 4,
            (1012387, 5852961, 433), (1013018, 5852797, 156), (3, 4, 5),
            "21a1f7c9d304ec9b6d0652278e3ccb36dc7101a4227a4931706fd5cb7157bf27"),
    69917: ("AktKmb102_04381", 2, 1001029, 4054953, 198, 9033359, 9,
            (1038784, 8948982, 987), (1038796, 8949045, 621), (9, 10, 18),
            "d5384740e292077b35474b4253a07a06c3114495461e0a9831821f479f9495a0"),
    69893: ("AktKma101_04357", 2, 1038570, 8927037, 962, 8927140, 13,
            (1038570, 8927037, 129), (1038578, 8927121, 962), (13, 14),
            "cc3251fc2a0ac2a7334b39c868404707e3f1902b711aacf78752240b9bc6e2a6"),
}
_LISTENER = 5020000
_MOVIE_CALLS = frozenset("""
    BeginCutScene PlayCutScene EndCutScene EnableSceneSkip DisableSceneSkip
    Skip ResetBGM ChangeBGMVolume PlayBGM PlayBGMWithVolume StopEventBGM Wait return
""".split())
_GATE_CALLS = frozenset("""
    FadeOut WaitForFade Skip ChangeBGMVolume Wait LastingBGM PlayBGMWithVolume
    ContinueEventBGM YesNo Talk TurnTo WaitForTurn LookAt PlayActionTimeline return
""".split())


def _check(condition):
    if not condition:
        raise ValueError("unverified passage")


def _handler(raw, n, allowed):
    scene, = (row for row in raw["scenes"] if row["scene"] == n)
    _check(scene["handler"] == f"OnScene{n:05d}" and
           all(c["method"] in allowed and not c.get("condition") for c in scene["steps"]))
    return scene["steps"]


def _pair(ctx, step, seq, actor, movie):
    raw, d = ctx["raw"], ctx["dispatch"]
    cross = d["e28"]["crossCheck"]
    entries = [e for e in d["interactions"] if e["sequence"] == seq]
    gate, = (e for e in entries if e["actor"]["id"] == actor)
    symbol = gate["actor"]["define"]
    _check(cross["readable"] and cross["orderConsistent"] and not cross["violations"]
           and not cross.get("conflicts") and not d.get("override") and not d.get("previousBuildDisagreements")
           and [r["actorDefine"] for r in cross["listenerOrder"] if r["sequence"] == seq][:2]
           == ["BASE_ID_TERRITORY_TYPE", symbol] and raw["defines"][symbol]["value"] == actor
           and gate["trigger"] == "talk" and gate["actor"]["condition"] == [0, 0]
           and not any(e.get("completesStep") or e.get("handsOverItems") or e.get("startsQuestBattle")
                       for e in entries + step["interactions"]))
    # Exact sequence hook, plus the client-territory guard present in the later scripts.
    prefix = r"(?:not \(p1:GetQuestSequence\(p0:GetQuestId\(\)\) == SEQ_\d+\) and )*"
    event = rf"p1:GetQuestSequence\(p0:GetQuestId\(\)\) == SEQ_{seq} and p3 == BASE_ID_TERRITORY_TYPE"
    suffix = r"(?: and p2 == OBJ_KIND_PC and p0:GetCurrentTerritoryType\(\) == TERRITORYTYPE0)?"
    hook, = (c for c in raw["hooks"]["IsAcceptEvent"]["steps"]
             if re.fullmatch(prefix + event + suffix, c.get("condition") or ""))
    _check(hook["method"] == "return" and hook["args"] == [True])

    first = entries[0]
    intro, = first["scenes"]
    n = intro["scene"]
    primary = step["interactions"][0]
    explicit = first["actor"]["id"] == _LISTENER
    _check(first["actor"]["id"] == primary["actorId"] and first["actor"]["id"] in (_LISTENER, actor)
           and first["headScene"] == primary["headScene"] == n and primary["pinned"] is True
           and first["confidence"] == primary["confidence"] == "order-exact"
           and intro["isCutscene"] and intro["role"] == "cutscene" and intro["returns"] == [{"cond":None,"args":"[]"}]
           and not intro["hasFade"] and primary["playPlan"] == first["playPlan"] ==
           [{"scene":n, "playAfter":None, "when":None}])
    owners = [(e["sequence"], e["actor"]["id"], p["scene"]) for e in d["interactions"]
              for p in e.get("playPlan", ()) if p["scene"] in (n, n+1)]
    if explicit:
        _check(first["trigger"] == "duty-entry" and gate["headScene"] == n+1 and
               owners == [(seq, _LISTENER, n), (seq, actor, n+1)])
    else:
        _check(owners == [(seq, actor, n)] and
               [v["role"] for v in d["unusedScenes"] if v["scene"] == n+1] in (["fade-transition"], ["other"]))

    calls = _handler(raw, n, _MOVIE_CALLS)
    _check([v["method"] for v in calls if v["method"] in ("BeginCutScene", "PlayCutScene", "EndCutScene", "return")]
           == ["BeginCutScene", "PlayCutScene", "EndCutScene", "return"] and calls[-1]["args"] == [])
    play, = (c for c in calls if c["method"] == "PlayCutScene")
    ref, = play["args"]
    key = ref["define"]
    _check(play["cutsceneIds"] == [movie] and raw["defines"][key]["value"] == movie
           and intro["cutscenes"] == [dict(define=key,id=movie)] and
           [v["cutsceneId"] for v in ctx["story"]["cutscenes"] if v["instruction"] == key] == [movie])
    calls = _handler(raw, n+1, _GATE_CALLS)
    prompt = [v for v in calls if v["method"] == "YesNo"]
    if prompt:
        question, = prompt
        _check(question["args"][0]["define"].startswith("TEXT_" + raw["nativeId"].upper() + "_"))
        expected = [{"result": question["id"]}]
    else:
        _check([c["method"] for c in calls[:2]] == ["FadeOut", "WaitForFade"])
        expected = [True]
    _check([c["args"] for c in calls if c["method"] == "return"] == [expected, []])
    return n


def _event_hooks(ctx, seq, names, counter):
    """Match both the map branch and the separate NPC prompt on this sequence."""
    hooks = ctx["raw"]["hooks"]
    conditions = [f"not (p2 == {i})" for i in range(seq-1)] + [f"p2 == {seq-1}"]
    for key, result in (("GetTodoArgs", [{"expr": f"p1:GetQuest{counter}(p0:GetQuestId())"}, 0]),
                        ("IsTodoChecked", [True])):
        call, = (x for x in hooks[key]["steps"] if x.get("condition") == " and ".join(conditions))
        _check(call["method"] == "return" and call["args"] == result)
    query = "p1:GetQuestSequence(p0:GetQuestId()) == SEQ_"
    earlier = [v["seq"] for v in ctx["story"]["objectives"]["sequences"] if v["seq"] < seq]
    prefix = [f"not ({query}{i})" for i in earlier] + [f"{query}{seq}"]
    for key in ("IsAcceptEvent", "IsAnnounce"):
        checks = []
        for i, name in enumerate(names):
            base = " and ".join(prefix + [f"not (p3 == {k})" for k in names[:i]] + ["p3 == " + name])
            if i == 0 and key == "IsAcceptEvent" and ctx["lane"].startswith("ew-"):
                checks += [(base + " and p2 == OBJ_KIND_PC and p0:GetCurrentTerritoryType() == TERRITORYTYPE0", True),
                           (base + " and not (p2 == OBJ_KIND_PC)", True)]
            else:
                checks.append((base, key == "IsAcceptEvent" or i == 0 or ctx["id"] == 69893))
        calls = [c for c in hooks[key]["steps"] if f"{query}{seq} and " in (c.get("condition") or "")]
        _check(len(calls) == len(checks) and all(c["method"] == "return" and c["condition"] == cond
               and len(c["args"]) == 1 and c["args"][0] is result for c, (cond, result) in zip(calls, checks)))


def _listeners(ctx, step, group, n, counter):
    d, raw, seq = ctx["dispatch"], ctx["raw"], step["seq"]
    cross = d["e28"]["crossCheck"]
    names = [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq]
    actors = group["listeners"]
    _check(cross["readable"] and cross["orderConsistent"] and not cross.get("violations")
           and not cross.get("conflicts") and not d.get("override") and not d.get("previousBuildDisagreements")
           and names[0] == "BASE_ID_TERRITORY_TYPE" and len(set(names)) == len(names) == len(actors)
           and actors[0]["id"] == _LISTENER and actors[1]["todoIndex"] == seq-1
           and all(x["role"] == "present" and x["todoIndex"] == 255 for x in actors[2:]))
    _event_hooks(ctx, seq, names, counter)
    entries = [v for v in d["interactions"] if v["sequence"] == seq]
    ferry = ctx["id"] == 69893
    # The ferry dispatch dropped the territory row and assigned its film to
    # the NPC. Require the exact gap, both returns and the otherwise unused gate.
    if ferry:
        missing, = d["noScene"]
        _check(missing["sequence"] == seq and missing["actor"]["id"] == _LISTENER
               and missing["actor"]["listenerKind"] == "duty" and len(actors) == 2
               and d["unusedScenes"] == [dict(scene=4, role="cutscene"), dict(scene=n+1, role="fade-transition")])
    else:
        _check(not d["noScene"] and d["unusedScenes"] == ([dict(scene=n-1, role="cutscene")] if seq == 1 else []))
    offset = sum(len(g["listeners"]) for g in ctx["story"]["objectives"]["sequences"] if g["seq"] < seq)
    _check(len(entries) == len(step["interactions"]) == len(actors)-int(ferry))
    for j, (e, v) in enumerate(zip(entries, step["interactions"])):
        k = j + int(ferry)
        listener, a, number = actors[k], e["actor"], n+j
        row, = e["scenes"]
        confidence = "join" if k >= 2 else ("order-exact" if ctx["id"] == 69917 else "order-dp")
        _check(a["id"] == v["actorId"] == listener["id"] and a["listenerRow"] == offset+k
               and a["condition"] == [0, 0] and a["define"] == v["actorDefine"] == (names[k] if k else None)
               and a["listenerKind"] == v["listenerKind"] == ("npc" if k else "duty")
               and e["trigger"] == v["trigger"] == ("talk" if k else "duty-entry")
               and e["confidence"] == v["confidence"] == confidence and v["pinned"] is (confidence != "order-dp")
               and e["headScene"] == v["headScene"] == row["scene"] == number and v["scenes"] == [number]
               and e["playPlan"] == v["playPlan"] == [dict(scene=number, playAfter=None, when=None)]
               and row["role"] == ("cutscene" if ferry else "talk") and row["isCutscene"] is ferry
               and all(x["hasCutscene"] is ferry and x["needsFadeOrZoneMove"] is (ctx["id"] == 69917 and j == 1)
                       for x in (e, v))
               and not any(x.get(key) for x in (e, v, row) for key in ("isAcceptConflict", "completesStep",
                   "handsOverItems", "tradeItems", "startsQuestBattle", "offer", "accepted", "reward", "completed")))
        if k:
            _check(raw["defines"][names[k]]["value"] == a["id"] and a["name"] == listener["name"] == v["actorName"])
    owners = [(x["sequence"], x["actor"]["id"], v["scene"]) for x in d["interactions"]
              for v in x.get("playPlan", ()) if n-int(seq == 1) <= v["scene"] <= n+1]
    _check(owners == [(seq, x["actor"]["id"], n+j) for j, x in enumerate(entries[:2])]
           and owners == [(x["sequence"], x["actor"]["id"], v["scene"]) for x in d["interactions"]
                          for v in x["scenes"] if n-int(seq == 1) <= v["scene"] <= n+1])
    intro, = entries[0]["scenes"]
    _check(intro["returns"] == [dict(cond=None, args="[]")] and intro["hasFade"] is not ferry
           and not intro["fadeOutWithoutFadeIn"] and entries[0]["alignCost"] == 0)
    return entries


def _visit_scenes(ctx, n, entries, numbers, digest):
    """Return the ordered handlers and movie receipts, independent of the travel decision."""
    from msq_steps import _cosmetic_menu

    q, story, raw, d = ctx["id"], ctx["story"], ctx["raw"], ctx["dispatch"]
    stats = raw["decode"]["stats"]
    handlers = [x for x in raw["scenes"] if x["scene"] in numbers]
    _check(tuple(x["scene"] for x in handlers) == numbers and all(
           x["handler"] == f"OnScene{x['scene']:05d}" and x["params"] == ["quest", "player", "target"]
           for x in handlers) and stats["unknown_ops"] == stats["conds_complex"] == 0
           and stats["visited"] == stats["instructions"] and stats["args"] == stats["args_resolved"]
           and msq_landing._digest([x["steps"] for x in handlers]) == digest)
    calls = {x["scene"]: x["steps"] for x in handlers}
    arrival, gate = calls[n], calls[n+1]
    question, = (c for c in gate if c["method"] == "YesNo")
    prompt = question["textKey"].removeprefix("TEXT_" + raw["nativeId"].upper() + "_")
    _check([v["text"] for v in story["text"]["system"] if v["key"] == prompt] == [question["text"]]
           and [c["args"] for c in gate if c["method"] == "return"] == [[{"result": question["id"]}], []]
           and all(c.get("condition") == f"ret#{question['id']} == true" for c in gate if c["method"] == "FadeOut")
           and [c["args"] for c in arrival if c["method"] == "return"] == [[]])
    if q == 69893:
        # The scene with two movies takes no input. The adjacent, unowned
        # question alone returns the travel decision. Scene 4 belongs to the
        # earlier Tataru conversation and is checked separately by bind_movie_tail.
        films = [("CUTSCENE1", 2594), ("CUTSCENE2", 2595)]
        _check(entries[0]["scenes"][0]["cutscenes"] == [dict(define=k, id=v) for k, v in films]
               and [(op["args"], op["cutsceneIds"]) for op in arrival if op["method"] == "PlayCutScene"]
               == [([dict(define=k)], [v]) for k, v in films]
               and all([(v["instruction"], v["cutsceneId"]) for v in source["cutscenes"]]
                       == [("CUTSCENE0", 2593), *films] for source in (story, ctx["definition"]))
               and all(raw["defines"][k]["value"] == v for k, v in films)
               and [(v["sequence"], v["actor"]["id"], v["headScene"]) for v in d["interactions"]
                    if n-1 <= v["headScene"] <= n+2] == [(1, 1031818, 12), (2, 1038570, 13), (255, 1038578, 15)])
        return [n], [n], False

    gate_line, = entries[1]["scenes"]
    _check(gate_line["speakers"] == ["Q1", "ZANTHAEL"] and gate_line["hasFade"] is (q == 69917)
           and gate_line["fadeOutWithoutFadeIn"] is (q == 69917)
           and gate_line["returns"] == [dict(cond=None, args='[{"result": %d}]' % question["id"]),
                                       dict(cond=None, args="[]")]
           and [c["method"] for c in arrival if c["method"] in ("FadeIn", "FadeOut")] == ["FadeIn", "FadeOut"])
    for a in {a["define"] for c in arrival for a in c["args"] if isinstance(a, dict)
              and a.get("define", "").startswith(("LOC_", "INVIS_ACTOR"))}:
        _check([p["value"] for p in story["questParams"] if p["instruction"] == a] == [raw["defines"][a]["value"]])
    final, = (v["listeners"] for v in story["objectives"]["sequences"] if v["seq"] == 255)
    if q == 67135:
        # The only unowned film is between Tataru's repeated ambient line
        # and Merlwyb's conversation. Both are bounded by named speakers.
        clip, = (c for c in calls[n-1] if c["method"] == "PlayCutScene")
        key = "Ncut_" + raw["nativeId"].split("_")[0].lower() + "10"
        _check(clip["args"] == [dict(expr="p0." + key)] and clip["cutsceneIds"] == [799]
               and [p["value"] for p in story["questParams"] if p["instruction"] == key] == [799]
               and raw["defines"][key]["value"] == 799
               and [(v["sequence"], v["actor"]["id"], v["confidence"]) for v in d["interactions"]
                    if v["headScene"] in (2, 6, 7)] == [(0, 1013197, "join"), (1, 1014322, "join"), (1, 1013197, "join")]
               and [x["steps"] for x in raw["scenes"] if x["scene"] == 2] ==
                   [x["steps"] for x in raw["scenes"] if x["scene"] == 7])
        inside = {a["id"] for a in story["scriptActors"] if any(
                  p["territoryId"] == 198 and p["object"] == a["id"] for p in a["placementCandidates"])}
        _check(inside == {1013019, 1012192, 1002694} == {v["id"] for v in final if v["id"] in inside
               and v["role"] == "present"} and len(story["content"]["popRanges"]) == 1)
        return [n-1, n], [n-1], True

    # All three menu outcomes are local animations. The player walks out
    # before fade-out. The only new contact in port is the same gatekeeper.
    _cosmetic_menu(ctx, arrival)
    _check([c["method"] for c in arrival if c["method"] == "FadeOut" or
            c["method"] == "WalkOut" and c["actor"] == "player"] == ["WalkOut", "FadeOut"]
           and [(a["id"], a["role"]) for a in final if a["id"] == 1001029] == [(1001029, "present")]
           and [(v["headScene"], v["scenes"][0]["speakers"]) for v in d["interactions"]
                if v["sequence"] == 255 and v["actor"]["id"] == 1001029] == [(18, ["ZANTHAEL"])])
    return [n], [], True


def _visit(ctx, stages, i, step, group, detail):
    native, seq, actor, instance, zone, level, n, before, after, numbers, digest = _VISITS[ctx["id"]]
    story, definition, raw, d = ctx["story"], ctx["definition"], ctx["raw"], ctx["dispatch"]
    _check(ctx["id"] == story["id"] == definition["questId"] == raw["questId"] == d["questId"]
           and all(x["nativeId"] == native for x in (story, definition, raw, d))
           and i == seq == len(stages)-2 and [s["seq"] for s in stages] == [*range(seq+1), 255]
           and [s["seq"] for s in definition["steps"]] == [s["seq"] for s in stages]
           and [s["block"] for s in stages if s["block"]] == ["objective-unknown"]
           and stages[i] == dict(seq=seq, op="blocked", block="objective-unknown", sites=[])
           and stages[i-1]["op"] == ("accept" if seq == 1 else "talk") and stages[-1]["op"] == "complete"
           and step["counters"][0]["label"] == "client-lua-static" and step["todos"][0]["index"] == seq-1
           and [a["kind"] for a in group["listeners"][:2]] == ["special", "ENpcResident"]
           and detail["territoryId"] == zone and detail["mapId"] == (75 if zone == 198 else 693)
           and definition["zone"]["territoryParams"] == story["content"]["territoryParams"]
           and not any(step.get(k) for k in ("targetEobj", "eventRanges", "standingBy"))
           and not story["itemsUsed"] and not d["questBattleIds"] and not d["eventItemVars"]
           and not any(definition["items"][k] for k in ("eventItems", "eventItemVars", "trade"))
           and not any(v[k] for v in (definition["instances"], story["content"])
                       for k in ("instanceContent", "questBattles")))
    for index, station in ((i-1, before), (i+1, after)):
        site, = stages[index]["sites"]
        target, = (v for v in definition["steps"][index]["targetEnpc"] if v["enpcBaseId"] == station[0])
        _check((site["actor"], site["instance"], site["territory"]) == station ==
               (target["enpcBaseId"], target["levelRow"], target["territoryId"])
               and site["kind"] == "npc" and target["position"] == site["position"])
    source, = step["targetEnpc"]
    contact, = (a for a in story["scriptActors"] if a["id"] == actor)
    place, = contact["placementCandidates"]
    _check(source["enpcBaseId"] == place["object"] == actor and source["levelRow"] == place["levelId"] == instance
           and source["territoryId"] == place["territoryId"] == 129 and source["position"] == place["position"]
           and source["name"] == contact["name"] == group["listeners"][1]["name"] and place["levelType"] == 8
           and source["todoIndex"] == seq-1 and source["role"] == group["listeners"][1]["role"])
    entries = _listeners(ctx, step, group, n, step["counters"][0]["var"])
    scenes, clips, fade = _visit_scenes(ctx, n, entries, numbers, digest)
    gate = validate_site(ctx, "npc", actor, instance, 129, place["position"], [n+1])
    _check(gate["fade"] is (ctx["id"] != 67135) and not gate["clips"])
    gate["move"] = msq_landing.landing(ctx, zone, marker=detail)
    arrival = dict(kind="arrival", actor=_LISTENER, instance=level, territory=zone, position=detail["position"],
                   scenes=scenes, clips=clips, fade=fade)
    if ctx["id"] == 69917:
        arrival["move"] = msq_landing.exit_landing(ctx, 129)
    result = list(stages)
    result[i] = dict(seq=seq, op="arrival", block="", sites=[arrival], departure=gate)
    return result


def _route(ctx, stages, i):
    from msq_steps import _qualification

    visit = _VISITS.get(ctx["id"])
    if visit:
        _, expected_seq, actor, instance, _, level, *_ = visit
    else:
        expected_seq = 2
        actor, instance, level, movie, final_warp = _PASSAGES[ctx["id"]]
    counter = "UI8AH" if ctx["id"] in (67135, 69917) else "UI8AL"
    story, raw = ctx["story"], ctx["raw"]
    step = ctx["definition"]["steps"][i]
    seq = step["seq"]
    _qualification(ctx, seq)
    _check(seq == stages[i]["seq"] == expected_seq and step["type"] == "unknown" and
           step.get("kinds") == ["talk", "zone-arrival"] and step["alsoTypes"] == ["talk"] and
           not any(step.get(k) for k in ("kills","attunes","emotes","tradeItems","eventActionId","actionIds",
                       "emoteIds","eventItem","followAreas","questBattleId","dutyClearCfcId","special")))
    param, = story["content"]["territoryParams"]
    marker, = step["areaRows"]
    objective, = (t for t in story["objectives"]["todos"] if t["completesSeq"] == seq)
    # The ferry's ToDo links both the arrival marker and the actual pier NPC.
    if ctx["id"] == 69893:
        detail, pier = objective["levelDetails"]
        _check(pier["levelType"] == 8 and pier["levelId"] == instance and pier["object"] == actor
               and pier["territoryId"] == 129 and pier["position"] == step["targetEnpc"][0]["position"])
        levels, role = [level, instance], "target"
    else:
        detail, = objective["levelDetails"]
        levels, role = [level], "area-target"
    item, = step["todos"]
    count, = step["counters"]
    zone = param["territoryId"]
    _check(param["instruction"] == "TERRITORYTYPE0" and zone == raw["defines"]["TERRITORYTYPE0"]["value"]
           and [p["value"] for p in story["questParams"] if p["instruction"] == "TERRITORYTYPE0"] == [zone]
           and marker["territoryId"] == zone and marker["levelRow"] == detail["levelId"] == level
           and marker["levelType"] == 51 and detail["object"] == 0 and marker["evidence"] == "client-sheet"
           and all(marker[k] == detail[k] for k in ("territoryId","position","radius","levelType"))
           and item["qty"] == objective["qty"] == 1 and not objective["standingBy"] and objective["levels"] == levels
           and objective["index"] == count["todoIndex"] == marker["todoIndex"] == item["index"] and
           count["var"] == counter and count["max"] == 0 and objective["countableNum"] == 255)
    group, = (g for g in story["objectives"]["sequences"] if g["seq"] == seq)
    active = [a for a in group["listeners"] if a["role"] != "present"]
    _check([(a["id"],a["uint8A"],a["todoIndex"]) for a in active] ==
           [(_LISTENER,15,item["index"]), (actor,1,item["index"])] and
           [(a["id"],a["role"]) for a in objective["targets"]] ==
           [(_LISTENER,"content-result"),(actor,role)])
    if visit:
        return _visit(ctx, stages, i, step, group, detail)
    n = _pair(ctx, step, seq, actor, movie)
    contact, = (a for a in story["scriptActors"] if a["id"] == actor)
    place, = contact["placementCandidates"]
    following, = stages[i+1]["sites"]
    _check(place["object"] == actor and place["levelType"] == 8 and place["levelId"] == instance
           and place["territoryId"] != zone and place["territoryId"] == stages[i-1]["sites"][0]["territory"]
           and following["territory"] == zone)
    gate = validate_site(ctx,"npc",actor,instance,place["territoryId"],place["position"],[n+1])
    gate["move"] = msq_landing.landing(ctx,zone,target=following["position"],marker=detail)
    arrival = dict(kind="arrival",actor=_LISTENER,instance=level,territory=zone,position=marker["position"],
                   scenes=[n],clips=[n],fade=False)
    result = list(stages)
    result[i] = dict(seq=seq,op="arrival",block="",sites=[arrival],departure=gate)
    if final_warp is not None:
        # These two returns explicitly keep the BGM until a warp on reward
        # success. The second landing is by the subsequent quest issuer.
        last = result[-1]
        site, = last["sites"]
        handler, = (r for r in raw["scenes"] if r["scene"] == final_warp)
        reward, done, warp = [v for v in handler["steps"]
                              if v["method"] in ("QuestReward", "QuestCompleted", "ContinueEventBGMUntilWarp")]
        _check(last["op"] == "complete" and site["scenes"] == [final_warp] and site["territory"] == zone
               and [reward["method"],done["method"],warp["method"]] ==
               ["QuestReward","QuestCompleted","ContinueEventBGMUntilWarp"]
               and done["condition"] == warp["condition"] == f"ret#{reward['id']}")
        result[-1] = dict(last,sites=[dict(site,move=msq_landing.exit_landing(ctx,zone))])
    return result


def resolve(ctx, stages, i):
    if ctx["id"] not in _PASSAGES and ctx["id"] not in _VISITS:
        return None
    try:
        return _route(ctx, stages, i)
    except (ValueError, TypeError, KeyError, AttributeError, IndexError, OSError, OverflowError):
        return None
