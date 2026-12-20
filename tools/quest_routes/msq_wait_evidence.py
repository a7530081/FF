"""Compile reviewed, timed EObj waits only. A normal interact cannot grant one."""
import hashlib
import json
import math

# Reviewed TC quest/event parameters and OnScene bindings. No area credit or
# inference from the objective's translated wording. EventAction 11/12/13 are
# 2s/5s/10s in work/codex/lookups/05-event-actions.json (declared_parameter_ids).
# (quest, sequence): (next sequence, actor, layout instance, scene, action)
_WAITS = {
    (67694, 2): (255, 2006605, 6083008, 9, 13),
    (67888, 1): (2, 2007472, 6487080, 3, 11),
    (68507, 1): (2, 2009047, 7074716, 4, 12),
    (68867, 2): (255, 2009878, 7927467, 9, 12),
    (68878, 2): (3, 2009894, 7928439, 16, 12),
    (69904, 2): (3, 2011947, 8949692, 6, 12),
    (69953, 5): (255, 2012209, 8953434, 21, 12),
    (70210, 1): (2, 2013224, 9553476, 6, 12),
    (70212, 1): (2, 2013239, 9553522, 6, 12),
    (70436, 3): (255, 2013649, 10310227, 11, 12),
    (70482, 1): (2, 2013767, 10392620, 4, 12),
}

_MOVIES = {
    67694: (("CUT_SCENE_N_01", 1047),),
    69904: (("CUTSCENE0", 2605),),
    69953: (("CUT_SCENE_N_01", 2663),),
    70210: (),
    70212: (("CUT_SCENE_01", 2980), ("CUT_SCENE_02", 2981)),
    70436: (("NCUT_EVENT_KINGMC104_01", 3311),),
}


def _movies(ctx, scene):
    """Confirm every original clip in play order, including multiple clips per scene."""
    expected = _MOVIES[ctx["id"]]
    handler, = (h for h in ctx["raw"]["scenes"] if h["scene"] == scene)
    calls = [v for v in handler["steps"] if v["method"] == "PlayCutScene"]
    if len(calls) != len(expected):
        return False
    for call, (key, movie) in zip(calls, expected):
        if (call["args"][0] != {"define": key} or call["cutsceneIds"] != [movie]
                or call["cutsceneFiles"] != [f"data/story/cutscenes/{movie}.json"]
                or [v["value"] for v in ctx["story"]["questParams"] if v["instruction"] == key] != [movie]
                or any([v["cutsceneId"] for v in src["cutscenes"] if v["instruction"] == key] != [movie]
                       for src in (ctx["story"], ctx["definition"]))):
            return False
    return True


def resolve(ctx, step, following, reason):
    """Return a complete wait step only after cross-checking all four sources."""
    if str(reason) != "wait-at-location" or step.get("type") != "wait-at-location":
        return None
    try:
        return _wait(ctx, step, following)
    except (ValueError, KeyError, TypeError, AttributeError, IndexError, OverflowError, OSError):
        return None


def _hw_marker(ctx, step, actor, instance, scene, action):
    """A type-51 Level row is only a hint. Require the unique quest-layer EObj."""
    import msq_steps as st

    seq, raw, story, definition = step["seq"], ctx["raw"], ctx["story"], ctx["definition"]
    todo, = (t for t in story["objectives"]["todos"] if t["completesSeq"] == seq)
    local, = step["todos"]
    hint, = todo["levelDetails"]
    area, = step["areaRows"]
    obj, = step["targetEobj"]
    target, = todo["targets"]
    point, = obj["tableRows"]
    zone = hint["territoryId"]
    name = "EVENT_ACTION_WAITING3_LONG"
    if (ctx["lane"] != "hw-3" or ctx["dispatch"] or story["nativeId"] != "HeaVnb103_02158"
            or step.get("kinds") or step.get("alsoTypes") or step["targetEnpc"] or todo["standingBy"]
            or step["eventActions"] != {name: action} or obj["exactInstance"] is not None
            or not (todo["index"] == local["index"] == area["todoIndex"] == obj["todoIndex"] == 1
                    and local["qty"] == todo["qty"] == 1 and local["countableNum"] == todo["countableNum"] == 255
                    and obj["role"] == target["role"] == "area-target" and target["kind"] == "EObj"
                    and obj["eobjId"] == target["id"] == actor and hint["object"] == 0
                    and zone == area["territoryId"] == obj["territoryId"] == 478
                    and todo["levels"] == [hint["levelId"]] == [area["levelRow"]] == [obj["levelRow"]] == [6080673]
                    and area["levelType"] == obj["levelType"] == hint["levelType"] == 51
                    and area["position"] == hint["position"] == obj["levelPosition"]
                    and area["radius"] == hint["radius"] == obj["radius"] == 202
                    and point["instanceId"] == instance and math.dist(point["position"], hint["position"]) < hint["radius"])):
        return None
    table = json.loads(st._zone_file(ctx, zone)[0].read_bytes())
    placed, = (row for row in table["eobjs"] if row["eobjBaseId"] == actor)
    if (placed["layer"] != "QST_HeaVnb103" or placed["instanceId"] != instance
            or placed["position"] != point["position"] or placed["questUses"] or point["questUses"]):
        return None

    # The old sheet has no dispatch map. Bound the inferred slot by the
    # listener order, the two adjacent named speakers and the report.
    listeners, = (l["listeners"] for l in story["objectives"]["sequences"] if l["seq"] == seq)
    order = st._hw_order(raw)
    names = [key for n, key in order if n == seq]
    st._verify_hook(raw, seq, names)
    binding, = step["scenes"]
    mapping = definition["sceneDispatch"]
    by_id = {h["scene"]: h for h in raw["scenes"]}
    empty, = by_id[scene - 1]["steps"]
    if (names != ["EOBJECT0", "ACTOR5", "ACTOR6", "ACTOR7"] or len(listeners) != len(names)
            or listeners[0]["role"] != "area-target" or listeners[0]["todoIndex"] != todo["index"]
            or listeners[0]["uint8A"] != 1 or listeners[0]["id"] != actor
            or any(v["role"] != "present" or v["todoIndex"] != 255 for v in listeners[1:])
            or any(raw["defines"][k]["value"] != v["id"] or raw["defines"][k]["kind"] != v["kind"]
                   for k, v in zip(names, listeners))
            or not mapping["mapComplete"] or mapping["openSteps"] or mapping["warpScenes"]
            or mapping["textOrderViolations"] or mapping["inferredScenes"] != [scene]
            or binding["scene"] != scene or binding["actor"]["id"] != actor or binding["role"] != "step"
            or binding["todoIndex"] != todo["index"] or binding["confidence"] != "scene-map-inferred-order"
            or definition["turnIn"]["rewardScene"] != scene + len(listeners)
            or not any(v["method"] == "QuestReward" for v in by_id[scene + len(listeners)]["steps"])
            or empty["method"] != "return" or empty["args"] != [] or empty.get("condition")
            or not all(st._hw_speaks(raw, by_id[scene + i], listeners[i]["name"]) for i in (1, 2))
            or definition["scenes"][str(scene)]["cutsceneIds"] != [1047]
            or [v["method"] for v in by_id[scene]["steps"]] !=
                ["BeginCutScene", "PlayCutScene", "EndCutScene", "Skip", "return"]):
        return None
    st._script(ctx, [scene])
    return st.validate_site(ctx, "eobj", actor, instance, zone, point["position"], [scene])


def _transfer_pin(ctx, seq, entry, source):
    """70212 has no conditional actor dispatch at either single-listener stage."""
    import msq_steps as st

    raw, dispatch = ctx["raw"], ctx["dispatch"]
    why = "wait-at-location"
    stats = raw["decode"]["stats"]
    # Preserve the exact source hooks. Both IsAcceptEvent and IsAnnounce
    # branch only on 0, 3 and FINISH. IsTodoChecked and GetTodoArgs confirm
    # objective 0, UI8AL, max 0. An added qualification or hook needs review.
    hooks = json.dumps(raw["hooks"], sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf8")
    st._need(hashlib.sha256(hooks).hexdigest() ==
             "b3da6252a25cb8276ddd7c9d346a54f013538bcb221f105ee562f7b4ec52bb4a"
             and stats["instructions"] == stats["visited"] and stats["args"] == stats["args_resolved"]
             and stats["unknown_ops"] == stats["conds_complex"] == 0 and not dispatch["noScene"]
             and seq == 1 and not source["pinned"] and entry["alignCost"] == 0, why)
    ordered = sorted(dispatch["interactions"], key=lambda v: v["headScene"])
    sheet = [(v["seq"], a["id"]) for v in ctx["story"]["objectives"]["sequences"] for a in v["listeners"]]
    cross = dispatch["e28"]["crossCheck"]
    st._need(ordered[0]["actor"]["listenerKind"] == "offer" and ordered[4] is entry and
             [(v["sequence"], v["actor"]["id"]) for v in ordered[1:]] == sheet and
             all(v["actor"]["condition"] == [0, 0] and v["actor"]["listenerRow"] == i
                 and raw["defines"][v["actor"]["define"]]["value"] == v["actor"]["id"]
                 for i, v in enumerate(ordered[1:])) and
             [(v["sequence"], v["actor"]["define"]) for v in ordered if v["sequence"] not in (1, 2)]
             == [(v["sequence"], v["actorDefine"]) for v in cross["listenerOrder"]] and
             [(n, a) for n, a in sheet if n in (1, 2)] == [(1, 2013239), (2, 1044290)], why)
    following, = (s for s in ctx["definition"]["steps"] if s["seq"] == 2)
    neighbor = ordered[5]
    by_id = {s["scene"]: s for s in raw["scenes"]}
    st._need(st._target(ctx, following, "npc")[:3] == (1044290, 9553541, 957)
             and neighbor["confidence"] == "join" and st._hw_speaks(raw, by_id[7], neighbor["actor"]["name"])
             and [v["scene"] for i in ordered[:6] for v in i["scenes"]] == [0, 1, 2, 3, 4, 6, 7]
             and [v for v in dispatch["unusedScenes"] if v["scene"] <= 7] == [dict(scene=5, role="empty-handler")]
             and by_id[5]["steps"] == [dict(kind="return", method="return", args=[], i=0)], why)
    calls = by_id[6]["steps"]
    clips = [{"define": "CUT_SCENE_01", "id": 2980}, {"define": "CUT_SCENE_02", "id": 2981}]
    st._need(by_id[6]["handler"] == "OnScene00006" and entry["scenes"][0]["cutscenes"] == clips
             and [v["method"] for v in calls] == ["Skip", "ContinueEventBGMUntilWarp", "BeginCutScene",
                 "PlayCutScene", "PlayCutScene", "EndCutScene", "return"]
             and all(not v.get("condition") and v["kind"] in st._PRESENTATION for v in calls)
             and [v["args"] for v in calls] == [[{"define": "SKIP_FINALIZE_AUTO_FADEIN"}], [], [],
                 [{"define": "CUT_SCENE_01"}], [{"define": "CUT_SCENE_02"}], [], []]
             and [s["scene"] for s in raw["scenes"] for v in s["steps"]
                  if v["method"] == "ContinueEventBGMUntilWarp"] == [6], why)


def _island_arrival(ctx):
    """69904 SEQ_03 describes transport. Scene 11 belongs to the next objective."""
    from msq_steps import _need
    from msq_landing import landing

    step, = (s for s in ctx["definition"]["steps"] if s["seq"] == 3)
    hint, = step["areaRows"]
    todo, = (t for t in ctx["story"]["objectives"]["todos"] if t["completesSeq"] == 3)
    area, = (v for v in todo["levelDetails"] if v["levelType"] == 51)
    arrival, = (v for v in ctx["dispatch"]["interactions"] if v["sequence"] == 3 and v["actor"]["id"] == 5020000)
    clip, = arrival["scenes"]
    _need(step["kinds"] == ["talk", "zone-arrival"] and hint["levelType"] == 51
          and hint["levelRow"] == area["levelId"] == 8929467
          and hint["territoryId"] == area["territoryId"] == 957 and hint["position"] == area["position"]
          and clip["scene"] == arrival["headScene"] == 11
          and clip["cutscenes"] == [{"define": "CUTSCENE1", "id": 2606}], "wait-at-location")
    return landing(ctx, 957)


def _meal_pin(ctx, seq, entry, source):
    """70436 has a dialogue before the movie. Both use the same client-side test."""
    import msq_steps as st

    dispatch = ctx["dispatch"]
    why = "wait-at-location"
    edges = [(v["sequence"], v["actor"]["define"], v["actor"]["listenerRow"], v["confidence"], s["scene"])
             for v in dispatch["interactions"] for s in v["scenes"] if 8 <= s["scene"] <= 13]
    st._need(ctx["lane"] == "dt-1" and seq == 3 and entry["alignCost"] == 0 and not source["pinned"]
             and edges == [(2, "ACTOR7", 6, "join", 8), (3, "EOBJECT0", 7, "order-dp", 11),
                           (3, "ACTOR6", 8, "join", 12), (3, "ACTOR7", 9, "join", 13)]
             and not any(v["sequence"] == seq for v in dispatch["noScene"])
             and [(v["scene"], v["role"]) for v in dispatch["unusedScenes"]] ==
                 [(9, "empty-handler"), (10, "talk")], why)
    by_id = {h["scene"]: h for h in ctx["raw"]["scenes"]}
    for v in dispatch["interactions"]:
        if v["headScene"] in (8, 12, 13):
            actor = v["actor"]
            st._need(actor["id"] == ctx["raw"]["defines"][actor["define"]]["value"]
                     and st._hw_speaks(ctx["raw"], by_id[v["headScene"]], actor["name"]), why)
    empty, = by_id[9]["steps"]
    prefix = by_id[10]["steps"]
    guard = "50 <= p1:GetClassLevel(CLASS_JOB_CULINARIAN)"
    lines = [(v["textKey"], v["condition"]) for v in prefix if v["kind"] == "talk" and v.get("condition")]
    clip, = (v for v in by_id[11]["steps"] if v["method"] == "PlayCutScene")
    key = "NCUT_EVENT_KINGMC104_01"
    st._need(empty["method"] == "return" and empty["args"] == [] and not empty.get("condition")
             and lines == [("TEXT_KINGMC104_04900_KRILE_100_064", guard),
                           ("TEXT_KINGMC104_04900_KRILE_200_064", f"not ({guard})")]
             and [v["method"] for v in prefix if v["kind"] == "fade"] == ["FadeIn", "FadeOut"] * 2
             and not any(v["kind"] == "cutscene" for v in prefix)
             and clip["args"] == [{"define": key}, None, {"select": {"if": guard, "then": 1, "else": 0}}]
             and entry["scenes"][0]["cutscenes"] == [{"define": key, "id": 3311}], why)


def _wait(ctx, step, following):
    # Imported here because this adapter runs from msq_steps._compile.
    import msq_steps as st

    seq, raw, story = step["seq"], ctx["raw"], ctx["story"]
    nxt, actor, instance, scene, action = _WAITS[ctx["id"], seq]
    if (type(seq) is not int or type(following) is not int or following != nxt
            or any(step.get(k) for k in ("kills", "followAreas", "attunes", "emotes",
                   "eventActionId", "actionIds", "emoteIds", "tradeItems", "questBattleId",
                   "eventItem", "dutyClearCfcId", "standingBy", "special"))):
        return None
    st._qualification(ctx, seq)
    if ctx["id"] in _MOVIES and not _movies(ctx, scene):
        return None
    hw = ctx["id"] == 67694
    obj, = story["scriptEventObjects"]
    if (obj["instruction"], obj["id"]) != ("EOBJECT0", actor):
        return None
    for prefix, name, expected in (("EOBJECT", "EOBJECT0", actor),
            (("EVENTACTION", "EVENT_ACTION_WAITING"), "EVENT_ACTION_WAITING3_LONG" if hw else "EVENTACTION0", action)):
        key, = (k for k in raw["defines"] if k.startswith(prefix))
        param, = (p for p in story["questParams"] if p["instruction"].startswith(prefix))
        if (key != name or raw["defines"][key]["define"] != name or param["instruction"] != name
                or type(param["value"]) is not int or type(raw["defines"][key]["value"]) is not int
                or raw["defines"][key]["value"] != expected or param["value"] != expected):
            return None

    if hw:
        site = _hw_marker(ctx, step, actor, instance, scene, action)
        if not site or site["clips"] != [scene] or site["fade"]:
            return None
        site["eventAction"] = action
        return dict(seq=seq, op="wait", sites=[site], block="")
    if step["kinds"] != ["interact-eobj"] or step["alsoTypes"] or step.get("areaRows") or step.get("eventActions"):
        return None
    ident, row, zone, pos = st._target(ctx, step, "eobj")
    todo, = (t for t in story["objectives"]["todos"] if t["completesSeq"] == seq)
    macro, = step["todos"][0]["textMacros"]
    counter, = step["counters"]
    if ((ident, row) != (actor, instance) or todo["standingBy"] or todo["countableNum"] != 255
            or (macro["sheet"], macro["id"]) != ("EObj", actor) or counter["max"] != 0):
        return None
    dispatch = ctx["dispatch"]
    entries = [e for e in dispatch["interactions"] if e["sequence"] == seq]
    entry, = (v for v in entries if v["actor"]["id"] == actor)
    source, = (v for v in step["interactions"] if v["actorId"] == actor)
    cross = dispatch["e28"]["crossCheck"]
    names = [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq]
    listeners = st._objective_listeners(ctx, seq, entry)
    transfer = ctx["id"] == 70212
    if transfer:
        if names or len(listeners) != 1 or source["pinned"] or zone != 963:
            return None
        names = [entry["actor"]["define"]]
    if (not cross["readable"] or not cross["orderConsistent"] or cross["violations"]
            or cross.get("conflicts") or dispatch.get("override") or dispatch.get("previousBuildDisagreements")
            or len(names) != len(set(names)) or len(names) != len(listeners) or names[0] != "EOBJECT0"
            or any(raw["defines"][k]["value"] != l["id"] or raw["defines"][k]["kind"] != l["kind"]
                   for k, l in zip(names, listeners))
            or entry["actor"]["define"] != names[0] or source["actorDefine"] != names[0]
            or any(v["completesStep"] is not False for v in entries + step["interactions"])
            or any(v["needsFadeOrZoneMove"] or v["nextSequenceOnComplete"] is not None
                   for v in (entry, source))
            or not (source["pinned"] is True and entry["confidence"] == "order-exact"
                    or source["pinned"] is False and entry["confidence"] == "order-dp")
            or any(v.get(k) for v in entry["scenes"] for k in ("offer", "accepted", "reward", "completed"))):
        return None
    if not transfer:
        st._verify_hook(raw, seq, names)
    # Match by actor because XDEF does not mark timed actions completesStep.
    # 68878 omits only three present NPCs. Its adjacent scene boundaries,
    # target listener and empty handlers must pass the stricter local check.
    pin = {68878: st._local_pin, 70212: _transfer_pin, 70436: _meal_pin}.get(ctx["id"], st._listener_pin)
    scenes = st._witness(ctx, step, "eobj", actor, following, area=True, pin_check=pin)
    if scenes != [scene]:
        return None
    if ctx["id"] == 70436:
        if source["pinned"] or zone != 1189:
            return None
        scenes = [10, 11]
    if not transfer:
        st._script(ctx, scenes)
    site = st.validate_site(ctx, "eobj", actor, instance, zone, pos, scenes)
    if site["scenes"] != scenes or ctx["id"] == 70436 and site["clips"] != [11]:
        return None
    if transfer:
        from msq_landing import landing
        if site["clips"] != [6] or site["fade"]:
            return None
        site["move"] = landing(ctx, 957)
    elif ctx["id"] == 69904:
        if zone != 962 or site["clips"] != [6] or site["fade"]:
            return None
        site["move"] = _island_arrival(ctx)
    site["eventAction"] = action
    return dict(seq=seq, op="wait", sites=[site], block="")
