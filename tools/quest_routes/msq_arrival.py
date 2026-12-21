"""A territory-change hook plus a verified scene is an arrival, never a duty clear."""
import math
import re

LISTENER = 5020000
TERRITORY = "TERRITORYTYPE0"
_MOVIE = frozenset("""
    BeginCutScene PlayCutScene EndCutScene EnableSceneSkip DisableSceneSkip ResetSkip Skip
    PlayBGM StopEventBGM ContinueEventBGM ChangeBGMVolume Dismount Wait Zoom return
""".split())

# Reviewed territory events with a staged conversation. The actors after the
# territory listener are incidental NPCs who also appear in the previous step.
# native, sequence, source territory, destination, map, marker, scene, incidental actors
_TALKS = {
    67882: ("HeaVne106_02346", 4, 180, 212, 107, 6446152, 15, (1006325,)),
    68062: ("StmBda508_02526", 1, 628, 639, 377, 6994561, 6, (1020265, 1020266)),
}
_TALK_METHODS = frozenset("""
    AutoShake CancelActionTimeline ChangeBGMVolume CreateCharacter Direction DisableSceneSkip
    EnableSceneSkip FadeIn FadeOut FootStep Idle LookAt Orbit PlayActionTimeline PlayBGM PlayCamera
    PlaySE PlayTargetRelationCamera Position SideDolly Skip Talk TurnTo UpdownDolly UpdownPan
    Visible Wait WaitForActionTimeline WaitForFade WaitForMove WaitForTurn WaitForZoom WalkIn
    WalkOut Zoom return
""".split())


def resolve(ctx, step, following, reason):
    if not ((reason == "objective-unknown" and step.get("type") == "unknown" and step.get("kinds") == ["zone-arrival"])
            or (reason == step.get("type") == "content-result" and step.get("kinds") == ["content-result"]
                and step.get("contentKind") == "zone-arrival-or-event-end")):
        return None
    try:
        return _arrival(ctx, step, following)
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, OverflowError):
        return None


def _arrival(ctx, step, following, *, paired=False):
    from msq_steps import _need, _one, _qualification

    why = "arrival"
    seq = step["seq"]
    story, raw, dispatch = ctx["story"], ctx["raw"], ctx["dispatch"]
    _qualification(ctx, seq)
    territory_event = step["type"] == "content-result"
    _need(following > seq and not any(step.get(k) for k in (
        "alsoTypes", "kills", "attunes", "emotes", "tradeItems", "eventActionId", "actionIds",
        "emoteIds", "eventItem", "followAreas", "questBattleId", "dutyClearCfcId", "special")), why)

    # The special listener is also used for duties. Require the actual TC territory
    # hook and a single level marker. Its radius is a map hint, not a range trigger.
    todo = _one(step["todos"], why)
    marker = _one(step["areaRows"], why)
    target = _one((t for t in story["objectives"]["todos"] if t["completesSeq"] == seq), why)
    detail = _one(target["levelDetails"], why)
    zone = marker["territoryId"]
    if territory_event:
        # The hw-2 export labels all pseudo listeners as content results. A zone
        # listener must also match the native hook, scene ownership and marker.
        _need(ctx["definition"]["schema"] == "e28-xdef-hw-2-quest/1" and
              not any(step.get(k) for k in ("targetEnpc", "targetEobj", "eventRanges", "counters")) and
              not any(story["content"].get(k) for k in ("instanceContent", "questBattles")) and
              not dispatch["questBattleIds"] and not dispatch["unassignedBranches"] and
              todo["levels"] == [marker] and todo["counter"] == "UI8AL" and todo["counterMax"] == 0 and
              target["countableNum"] == 255 and marker["evidence"] == "client-sheet (Level)" and
              marker["object"] == 0 and _one(target["targets"], why)["role"] == "content-result", why)
        level = marker["levelId"]
    else:
        _need(todo["index"] == marker["todoIndex"] and marker["evidence"] == "client-sheet"
              and not _one(step["counters"], why)["max"], why)
        level = marker["levelRow"]
    _need(all(type(v) is int and v > 0 for v in (zone, level)) and len(marker["position"]) == 3
          and all(math.isfinite(v) for v in marker["position"]), why)
    param = _one(story["content"]["territoryParams"], why)
    _need(param["instruction"] == TERRITORY and param["territoryId"] == zone == raw["defines"][TERRITORY]["value"]
          and [p["value"] for p in story["questParams"] if p["instruction"] == TERRITORY] == [zone]
          and todo["index"] == target["index"] and target["qty"] == todo["qty"] == 1
          and target["levels"] == [level] and detail["levelId"] == level and not detail["object"]
          and marker["levelType"] == 51
          and all(marker[k] == detail[k] for k in ("territoryId", "position", "levelType", "radius"))
          and _one(target["targets"], why)["id"] == LISTENER and not target["standingBy"], why)
    actors = _one((v["listeners"] for v in story["objectives"]["sequences"] if v["seq"] == seq), why)
    listener = _one((a for a in actors if a["role"] != "present"), why)
    _need(listener["id"] == LISTENER and listener["kind"] == "special" and listener["uint8A"] == 15
          and listener["todoIndex"] == todo["index"], why)
    branch = _one((a for a in raw["hooks"]["IsAcceptEvent"]["steps"] if
                   re.fullmatch(r"(?:not \(p1:GetQuestSequence\(p0:GetQuestId\(\)\) == SEQ_\d+\) and )*"
                                rf"p1:GetQuestSequence\(p0:GetQuestId\(\)\) == SEQ_{seq} and p3 == BASE_ID_TERRITORY_TYPE",
                                a.get("condition") or "")), why)
    _need(branch["method"] == "return" and branch["args"] == [True], why)

    if territory_event:
        src = _one(step["interactions"], why)
        hit = _one((v for v in dispatch["interactions"] if v["sequence"] == seq), why)
        _need(actors == [listener] and listener["role"] == "content-result"
              and src["trigger"] == hit["trigger"] == "territory-event" and src["actorId"] is None
              and hit["actor"]["id"] is None and src["actorKind"] == hit["actor"]["listenerKind"] == "territory"
              and hit["completesStep"] is None and src["confidence"] == hit["confidence"] == "order-dp"
              and src["hasCutscene"] and hit["hasCutscene"], why)
    else:
        src = _one((v for v in step["interactions"] if v["actorId"] == LISTENER), why)
        hit = _one((v for v in dispatch["interactions"] if v["sequence"] == seq and v["actor"]["id"] == LISTENER), why)
        cross = dispatch["e28"]["crossCheck"]
        _need(cross["readable"] is True and cross["orderConsistent"] is True and not cross.get("conflicts")
              and not cross.get("violations") and hit["actor"]["listenerKind"] == "duty"
              and src["trigger"] == hit["trigger"] == "duty-entry", why)
    _need(not dispatch.get("override") and not dispatch.get("previousBuildDisagreements")
          and hit["actor"]["condition"] == [0, 0] and not any(v.get("completesStep") for v in step["interactions"]), why)
    scene = _one(hit["scenes"], why)
    n = scene["scene"]
    _need(src["headScene"] == hit["headScene"] == n and (territory_event or src["scenes"] == [n]) and n > 0
          and not scene["fadeOutWithoutFadeIn"] and scene["returns"] == [{"cond": None, "args": "[]"}]
          and all(v["playPlan"] == [{"scene": n, "playAfter": None, "when": None}]
                  and not (v.get("handsOverItems") or v.get("startsQuestBattle") or v.get("needsFadeOrZoneMove")
                           or v.get("isAcceptConflict")) for v in (src, hit)), why)
    if paired:
        from msq_arrival_followups import _story_listener
        staged = _story_listener(ctx, step, src, hit, scene)
        return dict(seq=seq, op="arrival", block="", sites=[dict(kind="arrival", actor=LISTENER,
                    instance=level, territory=zone, position=marker["position"], scenes=[n],
                    clips=[] if staged else [n], fade=staged)])
    if ctx["id"] in _TALKS:
        _talk(ctx, step, following, actors, target, src, hit, scene)
        return dict(seq=seq, op="arrival", block="", sites=[dict(kind="arrival", actor=LISTENER,
                    instance=level, territory=zone, position=marker["position"], scenes=[n], clips=[], fade=True)])
    _need(scene["role"] == ("scene" if territory_event else "cutscene")
          and scene["isCutscene"] and not scene["hasFade"], why)
    # A derived slot needs independent, adjacent lower and upper sequence owners.
    owners = [(c["scene"], v["sequence"]) for v in dispatch["interactions"] for c in v["scenes"]]
    _need([j for num, j in owners if num == n] == [seq]
          and (src["confidence"] == hit["confidence"] == "order-exact" and src["pinned"] is True or
               src["confidence"] == hit["confidence"] == "order-dp" and
               (n - 1, seq - 1) in owners and (n + 1, following) in owners), why)
    script = _one((s for s in raw["scenes"] if s["scene"] == n), why)
    calls = script["steps"]
    methods = [c["method"] for c in calls]
    _need(script["handler"] == f"OnScene{n:05d}" and set(methods) <= _MOVIE
          and not any(c.get("condition") for c in calls) and methods.count("return") == 1
          and methods[-1] == "return" and calls[-1]["args"] == []
          and methods.count("BeginCutScene") == methods.count("EndCutScene") == 1
          and methods.index("BeginCutScene") < methods.index("PlayCutScene")
          and max(i for i, m in enumerate(methods) if m == "PlayCutScene") < methods.index("EndCutScene")
          and not any(c["args"] for c in calls if c["method"] == "Dismount"), why)
    movies = [c["args"][0]["define"] for c in calls if c["method"] == "PlayCutScene"]
    clips = [raw["defines"][v]["value"] for v in movies]
    if territory_event:
        paired = list(zip(movies, clips))
        _need(movies and scene["cutscenes"] == clips and
              [(v["instruction"], v["cutsceneId"]) for v in story["cutscenes"]] == paired and
              [(v["define"], v["cutsceneId"]) for v in ctx["definition"]["cutscenes"]] == paired and
              [c["cutsceneIds"] for c in calls if c["method"] == "PlayCutScene"] == [[k] for k in clips], why)
    else:
        _need(movies and scene["cutscenes"] == [{"define": v, "id": raw["defines"][v]["value"]} for v in movies], why)
    return dict(seq=seq, op="arrival", block="", sites=[dict(kind="arrival", actor=LISTENER,
                instance=level, territory=zone, position=marker["position"], scenes=[n], clips=[n], fade=False)])


def _talk_script(ctx, scene):
    """Require a self-contained conversation, with no target NPC or gameplay response."""
    from msq_steps import _need, _one, _script

    raw, n, why = ctx["raw"], scene["scene"], "arrival-talk"
    _script(ctx, [n])
    handler = _one((v for v in raw["scenes"] if v["scene"] == n), why)
    stats = raw["decode"]["stats"]
    calls = handler["steps"]
    _need(stats["instructions"] == stats["visited"] and stats["args"] == stats["args_resolved"]
          and stats["unknown_ops"] == stats["conds_complex"] == 0
          and handler["params"] == ["quest", "player", "target"]
          and all(c["i"] == i and c["method"] in _TALK_METHODS and c.get("actor") != "target"
                  and {"param": 2} not in c["args"] for i, c in enumerate(calls)), why)
    # The only conditional calls choose a camera angle for a player's race.
    angles = [(c["i"], c["method"], c["condition"]) for c in calls if c.get("condition")]
    race = "p1:GetRace() == RACE_LALAFELL"
    _need(angles == [(i+j, "PlayTargetRelationCamera", condition)
                     for i in ([76, 191] if ctx["id"] == 67882 else [])
                     for j, condition in enumerate((race, f"not ({race})"))], why)
    # The stage uses local layout markers. They do not replace the ToDo's
    # territory marker and must not be emitted as server-side destinations.
    positions = [c["args"][0]["define"] for c in calls if c["method"] == "Position"
                 and c["actor"] == "player" and "define" in c["args"][0]]
    expected = ([("LOC_MARKER1", 6449273), ("LOC_MARKER2", 6449274)] if ctx["id"] == 67882
                else [("LOC_MARKER_01", 6994634)])
    _need([(key, raw["defines"][key]["value"]) for key in positions] == expected
          and [(p["instruction"], p["value"]) for p in ctx["story"]["questParams"]
               if p["instruction"] in positions] == expected, why)
    fades = [c["method"] for c in calls if c["method"] in ("FadeIn", "FadeOut")]
    lines = [c for c in calls if c["method"] == "Talk"]
    speakers = {}
    for call in calls:
        if call["method"] == "CreateCharacter":
            token = call["args"][0]["define"]
            actor = raw["defines"][token]["value"]
            _need(re.fullmatch(r"LOC_ACTOR\d+", token) and 1_000_000 <= actor < 2_000_000
                  and [p["value"] for p in ctx["story"]["questParams"] if p["instruction"] == token] == [actor], why)
            speakers[f"${call['id']} ({token})"] = call["i"]
    _need(fades == ["FadeIn", "FadeOut"] * (2 if ctx["id"] == 67882 else 1)
          and len(lines) == scene["talkLines"] == (38 if ctx["id"] == 67882 else 13)
          and sorted({c["speakerKey"] for c in lines}) == scene["speakers"]
          and all(speakers[c["actor"]] < c["i"] and c["text"] and c["args"][2] == {"define": c["textKey"]}
                  and c["textKey"].startswith(f"TEXT_{raw['nativeId'].upper()}_{c['speakerKey']}_")
                  for c in lines), why)


def _talk(ctx, step, following, actors, target, src, hit, scene):
    from msq_steps import _need, _one

    why = "arrival-talk"
    native, seq, previous, zone, map_id, level, n, incidental = _TALKS[ctx["id"]]
    raw, d, story, definition = ctx["raw"], ctx["dispatch"], ctx["story"], ctx["definition"]
    steps, detail = definition["steps"], _one(target["levelDetails"], why)
    _need(ctx["id"] == story["id"] == raw["questId"] == d["questId"] == definition["questId"]
          and native == story["nativeId"] == raw["nativeId"] == d["nativeId"] == definition["nativeId"]
          and step["seq"] == seq and steps[seq] == step and steps[seq+1]["seq"] == following == seq+1
          and steps[seq-1]["seq"] == seq-1 and _one(steps[seq-1]["targetEnpc"], why)["territoryId"] == previous != zone
          and scene["scene"] == n and (detail["territoryId"], detail["mapId"], detail["levelId"]) == (zone, map_id, level)
          and definition["zone"]["territoryParams"] == story["content"]["territoryParams"]
          and not any(step.get(k) for k in ("targetEnpc", "targetEobj", "eventRanges", "standingBy"))
          and not any(definition["items"][k] for k in ("eventItems", "eventItemVars", "trade"))
          and not story["itemsUsed"] and not d["questBattleIds"] and not d["eventItemVars"] and not d["noScene"]
          and not any(data[k] for data in (story["content"], definition["instances"])
                      for k in ("questBattles", "instanceContent")), why)
    _need(target["countableNum"] == 255 and target["index"] == seq - 1 and actors[0]["id"] == LISTENER
          and actors[0]["role"] == target["targets"][0]["role"] == "content-result"
          and target["targets"][0]["kind"] == "special"
          and step["counters"] == [dict(todoIndex=seq-1, var="UI8AL", max=0, label="client-lua-static")], why)
    test = " and ".join([f"not (p2 == {i})" for i in range(seq-1)] + [f"p2 == {seq-1}"])
    for hook, args in (("GetTodoArgs", [{"expr": "p1:GetQuestUI8AL(p0:GetQuestId())"}, 0]), ("IsTodoChecked", [True])):
        op = _one((v for v in raw["hooks"][hook]["steps"] if v.get("condition") == test), why)
        _need(op["method"] == "return" and op["args"] == args, why)

    # Reconcile the complete, unpinned run with both native event hooks. The
    # previous step has the same incidental NPCs in the same order, and the
    # next step starts with an independently identified speaking NPC.
    names = ["BASE_ID_TERRITORY_TYPE", *(f"ACTOR{i+3}" for i in range(len(incidental)))]
    group = [x for x in d["interactions"] if x["sequence"] == seq]
    cross = d["e28"]["crossCheck"]
    offset = sum(len(a["listeners"]) for a in story["objectives"]["sequences"] if a["seq"] < seq)
    _need([v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq] == names
          and [a["id"] for a in actors] == [LISTENER, *incidental]
          and len(group) == len(step["interactions"]) == len(names)
          and src["pinned"] is False and hit["alignCost"] == 0 and hit["stepType"] == "unknown"
          and src["sceneRoles"] == ["talk"] and src["listenerKind"] == "duty"
          and scene["role"] == "talk" and scene["isCutscene"] is False and scene["cutscenes"] == []
          and scene["hasFade"] is True and not any(scene.get(k) for k in ("offer", "accepted", "reward",
              "completed", "empty", "handsOverItems", "startsQuestBattle")), why)
    for i, (a, entry, binding) in enumerate(zip(actors, group, step["interactions"], strict=True)):
        actor = entry["actor"]
        _need(actor["id"] == a["id"] == binding["actorId"] and actor["listenerRow"] == offset+i
              and actor["define"] == binding["actorDefine"] == (names[i] if i else None)
              and actor["condition"] == [0, 0] and entry["confidence"] == binding["confidence"] == "order-dp"
              and entry["headScene"] == binding["headScene"] == _one(entry["scenes"], why)["scene"] == n+i
              and binding["scenes"] == [n+i] and binding["trigger"] == entry["trigger"] == ("talk" if i else "duty-entry")
              and not any(v.get(k) for v in (entry, binding) for k in ("hasCutscene", "completesStep",
                  "isAcceptConflict", "tradeItems", "nextSequenceOnComplete", "needsFadeOrZoneMove")), why)
        if i:
            _need(actor["listenerKind"] == "npc" and a["role"] == "present" and a["todoIndex"] == 255
                  and raw["defines"][names[i]]["value"] == actor["id"], why)
    units = [(c["scene"], v) for v in d["interactions"] for c in v["scenes"]]
    for i, actor_id in enumerate(incidental):
        before = _one((v for number, v in units if number == n-len(incidental)+i), why)
        _need(before["sequence"] == seq-1 and before["actor"]["id"] == actor_id
              and before["scenes"][0]["speakers"] == group[i+1]["scenes"][0]["speakers"], why)
    right = _one((v for number, v in units if number == n+len(names)), why)
    _need(right["sequence"] == following and right["confidence"] == "join" and right["trigger"] == "talk"
          and [v for number, v in units if n <= number < n+len(names)] == group
          and not any(n <= v["scene"] < n+len(names) for v in d["unusedScenes"]), why)
    prefix = "p1:GetQuestSequence(p0:GetQuestId()) == SEQ_"
    tests = [f"not ({prefix}{j})" for j in range(seq)] + [f"{prefix}{seq}"]
    for hook in ("IsAcceptEvent", "IsAnnounce"):
        calls = [v for v in raw["hooks"][hook]["steps"] if f"{prefix}{seq} and " in (v.get("condition") or "")]
        _need(len(calls) == len(names), why)
        for i, (name, call) in enumerate(zip(names, calls)):
            guard = tests + [f"not (p3 == {x})" for x in names[:i]] + [f"p3 == {name}"]
            _need(call["condition"] == " and ".join(guard) and call["method"] == "return"
                  and _one(call["args"], why) is (i == 0 or hook == "IsAcceptEvent"), why)
    _talk_script(ctx, scene)
