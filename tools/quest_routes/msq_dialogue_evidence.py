"""Verify a split dialogue and movie against the existing, unmodified TC tables."""
from msq_sites import _CINEMATIC, make_offer, validate_site

# Reviewed local keys. These limit the scope of the rule. Neither an adjacent
# movie nor an order-dp result by itself establishes that a scene belongs here.
# (quest, sequence) -> NPC, dialogue, first speaker key, ordered clip IDs.
_PAIRS = {
    (67167, 1): (1001821, 3, "BARTHOLOMEW", [833, 834, 835]),
    (67892, 1): (1000460, 3, "SILENTCONJURER", [1306]),
    (68002, 2): (1020432, 7, "LYSE", [1397]),
    (68039, 2): (1019382, 7, "TEMULUN", [1438]),
    (69297, 1): (1032495, 2, "MAXIMA", [2232]),
    (69594, 1): (1036324, 3, "URIANGER", [2477]),
    (70492, 2): (1047976, 11, "WINDSPATHGARDENSGUARD", [3399]),
}


def _bounds(ctx, seq, entry, source):
    """Require one hook branch for each listener, bounded by identified neighbors."""
    from msq_steps import _hw_speaks, _need, _objective_listeners, _one, _verify_hook

    why = "scene-unbound"
    d, raw = ctx["dispatch"], ctx["raw"]
    _, start, _, clips = _PAIRS[ctx["id"], seq]
    head = entry["headScene"]
    old = ctx["id"] == 67167
    group = sorted((v for v in d["interactions"] if v["sequence"] == seq),
                   key=lambda v: v["headScene"])
    names = [v["actor"]["define"] for v in group]
    _need(group[0] is entry and len(names) == len(set(names)) >= 2 and
          not any(v["sequence"] == seq for v in d["noScene"]) and
          not d.get("override") and not d.get("previousBuildDisagreements") and
          not any(v.get("isAcceptConflict") or v["actor"]["condition"] != [0, 0] for v in group)
          and entry["confidence"] == "order-dp" and source.get("pinned") is not True
          and source["actorDefine"] == names[0] and source["actorName"] == entry["actor"]["name"]
          and not any(x.get("needsFadeOrZoneMove") for x in (entry, source)), why)
    _verify_hook(raw, seq, names)
    if old:
        # The older table stores the counter on the objective, without e28.
        step = ctx["definition"]["steps"][seq]
        todo = _one(step["todos"], why)
        listeners = _one((v["listeners"] for v in ctx["story"]["objectives"]["sequences"]
                          if v["seq"] == seq), why)
        _need(ctx["lane"] == "hw-2" and entry["alignCost"] == 1 and not d["unassignedBranches"]
              and todo["counter"] == "UI8AL" and todo["counterMax"] == 0
              and listeners[0]["role"] == "target" and listeners[0]["uint8A"] == 1
              and listeners[0]["todoIndex"] == todo["index"]
              and all(v["role"] == "present" and v["todoIndex"] == 255 for v in listeners[1:])
              and d["unusedScenes"] == [start + 1] and
              [(v["scene"], v["cutscenes"]) for v in d["unusedSceneSummary"]] == [(start + 1, clips)], why)
    else:
        listeners = _objective_listeners(ctx, seq, entry)
        cross = d["e28"]["crossCheck"]
        _need(cross["readable"] is True and not cross.get("conflicts") and
              cross["orderConsistent"] is True and cross["violations"] == [] and
              [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq] == names
              and source["pinned"] is False and entry["alignCost"] <= 0 and
              all(v["actor"]["listenerRow"] == entry["actor"]["listenerRow"] + j
                  for j, v in enumerate(group)), why)
        unused = [(v["scene"], v["role"]) for v in d["unusedScenes"] if start <= v["scene"] <= start+1]
        _need(unused == ([(start, "talk")] if head == start+1 else [(start+1, "cutscene")]), why)

    _need(len(group) == len(listeners) == len({v["id"] for v in listeners}), why)
    for item, listener in zip(group, listeners):
        a = item["actor"]
        define = raw["defines"][a["define"]]
        _need(a["id"] == listener["id"] == define["value"] and
              a["name"] == listener["name"] == define["name"] and
              listener["kind"] == define["kind"] == "ENpcResident", why)

    assigned = [(s["scene"], v) for v in d["interactions"] for s in v["scenes"]]
    _need([(n, v) for n, v in assigned if n in (start, start+1)] == [(head, entry)] and
          all(v["sequence"] < seq for n, v in assigned if n < start) and
          all(v["sequence"] >= seq for n, v in assigned if n > start+1) and
          not any(n["scene"] in (start, start+1) for st in ctx["definition"]["steps"]
                  if st["seq"] != seq for n in st.get("scenes", [])), why)
    scenes = {s["scene"]: s for s in raw["scenes"]}
    if seq == 1 and group[0]["actor"]["listenerRow"] == 0:
        offer = _one(make_offer(ctx)["sites"], why)
        _need(offer["scenes"] == list(range(start)), why)
    else:
        left = _one((v for n, v in assigned if n == start-1), why)
        _need(left["sequence"] == seq-1 and left["confidence"] in ("join", "order-exact")
              and _hw_speaks(raw, scenes[start-1], left["actor"]["name"]), why)
    right = _one((v for n, v in assigned if n == start+2), why)
    _need(right is group[1] and right["headScene"] == start+2, why)
    if ctx["id"] == 68002:
        # Both guards have unjoined speaker keys. The objective itself is
        # independently named, preceding a fade and an unconditional movie.
        _need(_hw_speaks(raw, scenes[start], entry["actor"]["name"]) and
              [(v["headScene"], v["scenes"][0]["speakers"]) for v in group[1:]] ==
              [(9, ["SERPENTOFFICER"]), (10, ["STORMOFFICER"])], why)
        for item in group[1:]:
            lines = [v for v in scenes[item["headScene"]]["steps"] if v["kind"] == "talk"]
            _need([(v["actor"], v["speakerKey"]) for v in lines] ==
                  [("target", item["scenes"][0]["speakers"][0])], why)
    else:
        _need(right["confidence"] in ("join", "order-exact") and
              _hw_speaks(raw, scenes[start+2], right["actor"]["name"]), why)


def _pair(ctx, step, following, reason):
    from msq_steps import _need, _one, _qualification, _script, _target, _witness

    seq = step["seq"]
    actor, n, key, clips = _PAIRS[ctx["id"], seq]
    indexed_movie = reason == "scene-gap"
    _need(reason in ("scene-gap", "scene-unbound") and indexed_movie == (ctx["id"] in
          (67892, 68039, 69297, 70492)) and step["type"] == "talk" and
          step["kinds"] == ["talk"] and not any(step.get(k) for k in
          ("standingBy", "areaRows", "kills", "alsoTypes", "followAreas", "attunes", "emotes",
           "eventActionId", "actionIds", "emoteIds", "tradeItems", "questBattleId", "eventItem",
           "dutyClearCfcId", "special")) and
          ctx["definition"]["steps"][seq] is step and
          ctx["definition"]["steps"][seq+1]["seq"] == following, reason)
    _qualification(ctx, seq)
    target = _target(ctx, step, "npc")
    _need(target[0] == actor, reason)
    entry = _one((v for v in ctx["dispatch"]["interactions"] if v["sequence"] == seq
                  and v["completesStep"] is True), reason)
    source = _one((v for v in step["interactions"] if v.get("completesStep") is True), reason)
    _need(entry["confidence"] == "order-dp" and source.get("pinned") is not True and
          entry["hasCutscene"] is indexed_movie and source["hasCutscene"] is indexed_movie
          and not any(v.get(k) for v in entry["scenes"]
                      for k in ("offer", "accepted", "reward", "completed")), reason)
    _need(all(not any(p["scene"] in (n, n+1) for p in it.get("playPlan", []))
              for st in ctx["definition"]["steps"] for it in st.get("interactions", [])
              if it is not source), reason)
    _need(_witness(ctx, step, "npc", actor, following, pin_check=_bounds) ==
          [n+1 if indexed_movie else n], reason)
    raw = ctx["raw"]
    _script(ctx, [n, n+1])
    talk, film = (_one((h["steps"] for h in raw["scenes"] if h["scene"] == i), reason)
                  for i in (n, n+1))
    lines = [v for v in talk if v["kind"] == "talk"]
    name = entry["actor"]["name"]
    first = lines[0]
    speaker = raw["speakers"][key]
    _need(first["speakerKey"] == key and first["method"] == "Talk" and
          first["textKey"].startswith(f"TEXT_{raw['nativeId'].upper()}_{key}_") and
          first["args"][2] == {"define": first["textKey"]} and name in speaker["candidates"]
          and first.get("speaker") == speaker.get("name") in (name, None) and
          all(v["speakerKey"] == key and v.get("speaker") in (None, name)
              for v in lines if v.get("actor") == "target") and
          not any(v["kind"].startswith("cutscene") for v in talk), reason)
    camera = "p1:GetRace() == RACE_LALAFELL"
    _need([(v["method"], v["condition"]) for v in talk if v.get("condition")] ==
          ([("PlayTargetRelationCamera", camera), ("PlayTargetRelationCamera", f"not ({camera})")]
           if ctx["id"] == 68002 else []), reason)
    if ctx["id"] == 69594:
        _need(first["actor"] == "$19 (LCUT_ACTOR5)" and first["speaker"] == name and
              [v["args"][0] for v in talk if v["method"] == "CreateCharacter" and v["id"] == 19]
              == [{"define": "LCUT_ACTOR5"}], reason)
    else:
        _need(first["actor"] == "target", reason)
    methods = [v["method"] for v in film]
    plays = [v for v in film if v["method"] == "PlayCutScene"]
    _need(all(v["method"] in _CINEMATIC and not v.get("condition") for v in film) and
          methods.count("BeginCutScene") == methods.count("EndCutScene") == 1 and
          all(methods.index("BeginCutScene") < j < methods.index("EndCutScene")
              for j, method in enumerate(methods) if method == "PlayCutScene") and
          [v["cutsceneIds"] for v in plays] == [[i] for i in clips] and
          [v["cutsceneFiles"] for v in plays] == [[f"data/story/cutscenes/{i}.json"] for i in clips],
          reason)
    _need(all([v["cutsceneId"] for v in ctx["story"]["cutscenes"]
               if v["instruction"] == call["args"][0]["define"]] == call["cutsceneIds"]
              for call in plays), reason)
    if indexed_movie:
        _need(entry["scenes"][0]["cutscenes"] ==
              [{"define": v["args"][0]["define"], "id": v["cutsceneIds"][0]} for v in plays], reason)
    site = validate_site(ctx, "npc", *target, [n, n+1])
    _need(site["scenes"] == [n, n+1] and site["clips"] == [n+1] and
          site["fade"] is (ctx["id"] in (68002, 69594)), reason)
    return dict(seq=seq, op="talk", sites=[site], block="")


def _recurring_pin(ctx, seq, entry, source):
    """An empty EObj acknowledgement closes the preceding group in 69916."""
    from msq_steps import _hw_speaks, _need, _objective_listeners, _one, _verify_hook

    why = "scene-unbound"
    d, raw = ctx["dispatch"], ctx["raw"]
    cross = d["e28"]["crossCheck"]
    _need(cross["readable"] is True and cross["orderConsistent"] is True and
          cross["violations"] == [] and not cross.get("conflicts") and not d.get("override")
          and not d.get("previousBuildDisagreements") and entry["alignCost"] <= 0 and
          entry["actor"]["define"] == source["actorDefine"] == "ACTOR7" and
          not any(v.get("needsFadeOrZoneMove") or v.get("isAcceptConflict") for v in (entry, source)),
          why)
    for j in (seq-1, seq):
        group = sorted((v for v in d["interactions"] if v["sequence"] == j),
                       key=lambda v: v["headScene"])
        listeners = _objective_listeners(ctx, j, group[0])
        names = [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == j]
        _verify_hook(raw, j, names)
        assigned = [v["actor"] for v in group]
        actors = assigned + [v["actor"] for v in d["noScene"] if v["sequence"] == j]
        _need(len(actors) == len(set(names)) == len(listeners)
              and [a["define"] for a in actors] == names and
              all(a["id"] == v["id"] == raw["defines"][a["define"]]["value"] and
                  v["kind"] == raw["defines"][a["define"]]["kind"]
                  for a, v in zip(actors, listeners)) and
              all(a["listenerRow"] == assigned[0]["listenerRow"] + k for k, a in enumerate(assigned))
              and [v["headScene"] for v in group] == (list(range(7, 12)) if j == 2 else list(range(12, 16))),
              why)

    scenes = {v["scene"]: v for v in raw["scenes"]}
    def owner(n):
        return _one((v for v in d["interactions"] for s in v["scenes"] if s["scene"] == n), why)
    _need(owner(12) is entry and not any(h.get(k) for h in entry["scenes"]
          for k in ("offer", "accepted", "reward", "completed", "isCutscene")) and
          not any(v.get("condition") for v in scenes[12]["steps"]) and
          not any(v["scene"] in (10, 11, 12, 13) for v in d["unusedScenes"]), why)
    for n in (10, 13):
        neighbor = owner(n)
        _need(neighbor["confidence"] == "join" and
              _hw_speaks(raw, scenes[n], neighbor["actor"]["name"]), why)
    empty = owner(11)
    sheet = _one((v for v in ctx["definition"]["steps"][2]["interactions"]
                  if v["headScene"] == 11), why)
    _need(empty["actor"]["id"] == sheet["actorId"] == 2012074 and
          empty["actor"]["define"] == sheet["actorDefine"] == "EOBJECT0" and
          not empty["completesStep"] and not sheet["completesStep"] and
          sheet["sceneRoles"] == [empty["scenes"][0]["role"]] == ["empty-handler"] and
          scenes[11]["handler"] == "OnScene00011" and
          scenes[11]["steps"] == [dict(kind="return", method="return", args=[], i=0)], why)

    # The same text key belongs to this listener at the three later stages,
    # always ambient there. Only the target branch at sequence 3 may progress.
    key = "STUDENTD04380"
    _need([n for n, h in scenes.items() if any(v.get("speakerKey") == key for v in h["steps"])]
          == [12, 23, 34, 45], why)
    for j, n in ((3, 12), (4, 23), (5, 34), (255, 45)):
        item = owner(n)
        listener = _one((a for v in ctx["story"]["objectives"]["sequences"] if v["seq"] == j
                         for a in v["listeners"] if a["id"] == 1038776), why)
        _need(item["sequence"] == j and item["actor"]["define"] == "ACTOR7" and
              item["actor"]["id"] == 1038776 and item["completesStep"] is (j == 3)
              and listener["role"] == ("target" if j == 3 else "present") and
              all(v["actor"] == "target" and v["speakerKey"] == key and
                  v.get("speaker") in (None, listener["name"]) and
                  v["textKey"].startswith(f"TEXT_{raw['nativeId'].upper()}_{key}_")
                  for v in scenes[n]["steps"] if v["kind"] == "talk"), why)


def _recurring(ctx, step, following, reason):
    from msq_steps import _need, _qualification, _script, _target, _witness

    _need(reason == "scene-unbound" and following == 4 and ctx["definition"]["steps"][3] is step
          and step["type"] == "talk" and step["kinds"] == ["talk"] and not step.get("alsoTypes")
          and not any(step.get(k) for k in ("standingBy", "areaRows", "kills", "followAreas",
              "attunes", "emotes", "eventActionId", "actionIds", "emoteIds", "tradeItems",
              "questBattleId", "eventItem", "dutyClearCfcId", "special"))
          and [v.get("pinned") for v in step["interactions"] if v.get("completesStep")] == [False]
          and [v["confidence"] for v in ctx["dispatch"]["interactions"]
               if v["sequence"] == 3 and v["completesStep"]] == ["order-dp"], reason)
    _qualification(ctx, 3)
    target = _target(ctx, step, "npc")
    _need(target[:3] == (1038776, 8948932, 962) and
          _witness(ctx, step, "npc", target[0], following, pin_check=_recurring_pin) == [12], reason)
    _script(ctx, [12])
    site = validate_site(ctx, "npc", *target, [12])
    _need(site["scenes"] == [12] and not site["clips"] and not site["fade"], reason)
    return dict(seq=3, op="talk", sites=[site], block="")


def resolve(ctx, step, following, reason):
    """Return a complete objective only after the ordinary scene resolver has declined."""
    try:
        if (ctx["id"], step["seq"]) == (69916, 3):
            return _recurring(ctx, step, following, reason)
        if (ctx["id"], step["seq"]) in _PAIRS:
            return _pair(ctx, step, following, reason)
    except (ValueError, TypeError, KeyError, AttributeError, OSError, IndexError, OverflowError):
        pass
    return None
