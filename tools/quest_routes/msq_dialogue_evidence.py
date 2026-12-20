"""Verify a split dialogue and movie against the existing, unmodified TC tables."""
import re

import msq_gap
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


def _indexed_bounds(ctx, group, scenes):
    """A single missing talk sits between a named offer listener and a movie.

    A repeated anonymous speaker is only supporting evidence. The far end
    of the contiguous listener run must still have a named speaker.
    """
    from msq_steps import _hw_speaks, _need, _one, _script, _verify_hook

    why = "scene-gap"
    d, raw = ctx["dispatch"], ctx["raw"]
    head = group[0]["headScene"]
    assigned = [s["scene"] for v in d["interactions"] for s in v["scenes"]]
    offers = [v for v in d["interactions"] if v["sequence"] == 0]
    names = [v["actor"]["define"] for v in offers]
    prior = _one((v["listeners"] for v in ctx["story"]["objectives"]["sequences"]
                  if v["seq"] == 0), why)
    _need(not d["noScene"] and group[0]["actor"]["listenerRow"] == len(prior) > 0 and
          len(offers) == len(prior)+1 and len(set(names)) == len(names) and
          names == [v["actorDefine"] for v in d["e28"]["crossCheck"]["listenerOrder"]
                    if v["sequence"] == 0] and
          d["unusedScenes"] == [{"scene": head-1, "role": "talk"}] and
          len(scenes) == len(raw["scenes"]) and sorted(scenes) == list(range(len(scenes))) and
          assigned == [n for n in sorted(scenes) if n != head-1] and
          group[-1]["confidence"] == "join", why)
    _verify_hook(raw, 0, names)
    for j, (item, listener) in enumerate(zip(offers[1:], prior)):
        a = item["actor"]
        define = raw["defines"][a["define"]]
        _need(a["listenerRow"] == j and listener["role"] == "present"
              and listener["kind"] == define["kind"] == "ENpcResident"
              and a["name"] == listener["name"] == define["name"]
              and a["id"] == listener["id"] == define["value"], why)

    def ambient(item):
        actor, n = item["actor"], item["headScene"]
        row = _one(item["scenes"], why)
        key = _one(row["speakers"], why)
        lines = [op for op in scenes[n]["steps"] if op["kind"] == "talk"]
        _need(row["scene"] == n and row["role"] == "talk" and not item["completesStep"]
              and item["trigger"] == "talk" and actor["condition"] == [0, 0]
              and item["playPlan"] == [{"scene": n, "playAfter": None, "when": None}]
              and len(lines) == row["talkLines"] > 0 and all(
                  op["actor"] == "target" and op["speakerKey"] == key and
                  op.get("speaker") in (None, actor["name"]) and not op.get("condition") and
                  op["textKey"].startswith(f"TEXT_{raw['nativeId'].upper()}_{key}_") and
                  op["args"][2] == {"define": op["textKey"]} for op in lines), why)
        _script(ctx, [n])
        return key

    ambient(offers[-1])
    for j, item in enumerate(group[1:], 1):
        actor = item["actor"]
        _need(item["headScene"] == head+j, why)
        key = ambient(item)
        if item["confidence"] == "join":
            _need(_hw_speaks(raw, scenes[head+j], actor["name"]), why)
            continue
        previous = _one((v for v in offers if v["actor"]["define"] == actor["define"]), why)
        _need(previous["confidence"] == item["confidence"] == "order-dp"
              and previous["actor"]["id"] == actor["id"]
              and previous["actor"]["name"] == actor["name"] and ambient(previous) == key
              and actor["name"] in raw["speakers"][key]["candidates"]
              and [v for v in d["interactions"] if any(s["speakers"] == [key]
                   for s in v["scenes"])] == [previous, item], why)


def _bounds(ctx, seq, entry, source):
    """Require one hook branch for each listener, bounded by identified neighbors."""
    from msq_steps import _hw_speaks, _need, _objective_listeners, _one, _verify_hook

    why = "scene-unbound"
    d, raw = ctx["dispatch"], ctx["raw"]
    head = entry["headScene"]
    reviewed = _PAIRS.get((ctx["id"], seq))
    start = reviewed[1] if reviewed else head-1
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
              [(v["scene"], v["cutscenes"]) for v in d["unusedSceneSummary"]] == [(start + 1, reviewed[3])], why)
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
    if not reviewed:
        _indexed_bounds(ctx, group, scenes)
    elif ctx["id"] == 68002:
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


def _indexed_script(ctx, n, talk, film, entry, first):
    """Validate both complete handlers, including client-only menu or walk-out cleanup."""
    from msq_steps import _PRESENTATION, _need, _one, _script

    why = "scene-gap"
    raw = ctx["raw"]
    _script(ctx, [n+1])
    dialogue = _one((v for v in raw["scenes"] if v["scene"] == n), why)
    _need(dialogue["handler"] == f"OnScene{n:05d}" and
          all(v["params"] == ["quest", "player", "target"] for v in raw["scenes"]
              if v["scene"] in (n, n+1)) and
          [v["method"] for v in talk if v["kind"] == "fade"] == ["FadeIn", "FadeOut"] and
          not any(v["method"] in ("LoadMovePosition", "ContinueEventBGMUntilWarp",
                                  "YesNo", "CancelEventScene") for v in talk), why)
    key = first["speakerKey"]
    # A speaker key derived from this very scene cannot establish its owner.
    # Require every other occurrence to agree with the same listener.
    owners = {s["scene"]: v["actor"]["id"] for v in ctx["dispatch"]["interactions"]
              for s in v["scenes"]}
    lines = [(scene["scene"], op) for scene in raw["scenes"] for op in scene["steps"]
             if op.get("speakerKey") == key and op["kind"] == "talk"]
    _need(len(lines) == raw["speakers"][key]["lines"] and not first.get("condition") and
          all((i == n or owners.get(i) == entry["actor"]["id"]) and op["actor"] == "target"
              and op["textKey"].startswith(f"TEXT_{raw['nativeId'].upper()}_{key}_")
              and op["args"][2] == {"define": op["textKey"]} for i, op in lines), why)
    if any(v["kind"] == "menu" for v in talk):
        # _cosmetic_menu checks local use of the result and rejects a returned choice.
        _script(ctx, [n], local=True)
        menu = _one((v for v in talk if v["kind"] == "menu"), why)
        choice = f"ret#{menu['id']} == 1"
        camera = "p1:GetRace() == RACE_LALAFELL"
        _need([(v["method"], v["condition"]) for v in talk if v.get("condition")
               and v["condition"] not in (choice, f"not ({choice})")] ==
              [("PlayTargetRelationCamera", camera), ("PlayTargetRelationCamera", f"not ({camera})")]
              and {v.get("condition") for v in talk if v["kind"] == "talk" and v.get("condition")}
              == {choice, f"not ({choice})"}, why)
        return key, _CINEMATIC

    # CancelMove is allowed only as the last quest-level cleanup after fading
    # out the complete group of local actors. It never supplies a destination.
    _need([v["method"] for v in talk[-6:]] ==
          ["FadeOut", "WaitForFade", "CancelMove", "Skip", "CleanupLCutActors", "return"]
          and all(v.get("actor") == "quest" for v in talk[-6:-1])
          and talk[-4]["kind"] == "move" and talk[-4]["args"] == talk[-5]["args"] == []
          and talk[-3]["args"] == [{"define": "SKIP_FINALIZE_AUTO_FADEIN"}]
          and not any(v.get("condition") for v in talk)
          and all(v["kind"] in _PRESENTATION and v["method"] != "CancelMove"
                  for v in talk if v is not talk[-4])
          and [v["args"] for v in talk if v["method"] == "return"] == [[]], why)
    actors = talk[-2]["args"]
    _need(actors[:2] == [{"param": 1}, {"param": 2}] and len(actors) > 2, why)
    walkers = {"target", "player"}
    for arg in actors[2:]:
        spawn = _one((v for v in talk if v.get("id") == arg["result"]
                      and v["method"] == "CreateCharacter"), why)
        walkers.add(f"${spawn['id']} ({spawn['args'][0]['define']})")
    exits = [v for v in talk if v["kind"] == "walk_out"]
    _need(len(walkers) == len(actors) == len(exits) and {v["actor"] for v in exits} == walkers
          and all(v["method"] == "PathWalkOut" and v["args"] ==
                  [0, 10, {"define": "MOVE_WALK"}, {"define": "GROUND_CALC_FREQUENCY_2"}]
                  for v in exits), why)
    mute = {"define": "BGMVOLUME_TYPE_NO_MUSIC"}
    _need([(v["method"], v["args"]) for v in film if v["kind"] == "bgm"] ==
          [("StopEventBGM", []), ("ChangeBGMVolume", [mute]),
           ("PlayBGMWithVolume", [{"define": "BGM_MUSIC_NO_MUSIC"}, mute])], why)
    return key, _CINEMATIC | {"ChangeBGMVolume", "PlayBGMWithVolume"}


def _pair(ctx, step, following, reason):
    from msq_steps import _need, _one, _qualification, _script, _target, _witness

    seq = step["seq"]
    reviewed = _PAIRS.get((ctx["id"], seq))
    indexed_movie = reason == "scene-gap"
    _need(reason in ("scene-gap", "scene-unbound") and step["type"] == "talk" and
          step["kinds"] == ["talk"] and not any(step.get(k) for k in
          ("standingBy", "areaRows", "kills", "alsoTypes", "followAreas", "attunes", "emotes",
           "eventActionId", "actionIds", "emoteIds", "tradeItems", "questBattleId", "eventItem",
           "dutyClearCfcId", "special")) and
          ctx["definition"]["steps"][seq] is step and
          ctx["definition"]["steps"][seq+1]["seq"] == following, reason)
    _qualification(ctx, seq)
    target = _target(ctx, step, "npc")
    entry = _one((v for v in ctx["dispatch"]["interactions"] if v["sequence"] == seq
                  and v["completesStep"] is True), reason)
    if reviewed:
        actor, n, key, clips = reviewed
        _need(target[0] == actor and indexed_movie == (ctx["id"] in
              (67892, 68039, 69297, 70492)), reason)
    else:
        _need(indexed_movie and seq == 1 and following == 255 and
              [v["seq"] for v in ctx["definition"]["steps"]] == [0, 1, 255], reason)
        actor, n = target[0], entry["headScene"]-1
        movie = _one(entry["scenes"], reason)
        clip = _one(ctx["story"]["cutscenes"], reason)
        _need(movie["role"] == "cutscene" and movie["isCutscene"] is True and
              [(v["instruction"], v["cutsceneId"]) for v in ctx["definition"]["cutscenes"]] ==
              [(clip["instruction"], clip["cutsceneId"])], reason)
        clips = [clip["cutsceneId"]]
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
    talk, film = (_one((h["steps"] for h in raw["scenes"] if h["scene"] == i), reason)
                  for i in (n, n+1))
    lines = [v for v in talk if v["kind"] == "talk"]
    _need(lines, reason)
    if reviewed:
        _script(ctx, [n, n+1])
        cinematic = _CINEMATIC
    else:
        key, cinematic = _indexed_script(ctx, n, talk, film, entry, lines[0])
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
    _need(not reviewed or [(v["method"], v["condition"]) for v in talk if v.get("condition")] ==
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
    _need(all(v["method"] in cinematic and not v.get("condition") for v in film) and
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
          site["fade"] is (not reviewed or ctx["id"] in (68002, 69594)), reason)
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


def _joined_talk(ctx, item, source, listener, scene, completes):
    """Check the identified NPC and actual lines on one side of a missing movie."""
    from msq_steps import _hw_speaks, _need, _one

    why, raw = "unbound-clip", ctx["raw"]
    a, n = item["actor"], scene["scene"]
    define = raw["defines"][a["define"]]
    row = _one(item["scenes"], why)
    _need(a["id"] == listener["id"] == source["actorId"] == define["value"]
          and a["name"] == listener["name"] == source["actorName"] == define["name"]
          and a["define"] == source["actorDefine"] and a["condition"] == [0, 0]
          and a["listenerKind"] == source["listenerKind"] == "npc"
          and listener["kind"] == define["kind"] == "ENpcResident"
          and item["headScene"] == source["headScene"] == row["scene"] == n
          and item["playPlan"] == source["playPlan"] == [{"scene": n, "playAfter": None, "when": None}]
          and row["role"] == "talk" and row["returns"] == [{"cond": None, "args": "[]"}]
          and source["pinned"] is True and source["scenes"] == [n]
          and all(v["confidence"] == "join" and v["basis"] == ["join:speaker-name"]
                  and v["trigger"] == "talk" and v["completesStep"] is completes
                  and not any(v.get(k) for k in ("isAcceptConflict", "hasCutscene", "needsFadeOrZoneMove",
                              "handsOverItems", "tradeItems", "startsQuestBattle")) for v in (item, source))
          and _hw_speaks(raw, scene, a["name"]), why)
    calls = scene["steps"]
    lines = [op for op in calls if op["kind"] == "talk"]
    _need(len(lines) == row["talkLines"] and lines[0]["actor"] == lines[-1]["actor"] == "target"
          and sorted({op["speakerKey"] for op in lines}) == row["speakers"], why)
    for op in lines:
        _need(op["method"] == "Talk" and op["text"].strip() and
              op["textKey"].startswith(f"TEXT_{raw['nativeId'].upper()}_{op['speakerKey']}_") and
              op["args"][2] == {"define": op["textKey"]}, why)
        if op["actor"] != "target":
            from msq_branch_dialogue import guard_line
            if completes and guard_line(ctx, n, op):
                continue
            _need(completes and any(v["method"] == "CreateCharacter" and v["i"] < op["i"]
                  and op["actor"] == f"${v['id']} ({v['args'][0]['define']})" for v in calls), why)
    # Existing dialogue can stage relative walks around local actors. Do not
    # infer a destination or accept any motion in the movie or ambient talk.
    local = {v["id"] for v in calls if v["method"] in ("BindCharacter", "CreateCharacter")}
    for op in calls:
        if op["kind"] not in ("position", "walk_in", "walk_out"):
            continue
        args = op["args"]
        _need(completes and local and row["hasFade"] and len(args) == 3
              and not op.get("condition") and op["method"] in ("Position", "WalkIn", "WalkOut"), why)
        if op["method"] == "Position":
            _need((args[0].get("result") in local or args[0].get("param") in (1, 2))
                  and args[1]["define"].startswith("ARRANGE_TYPE_")
                  and type(args[2]) in (int, float), why)
        else:
            _need(all(type(v) in (int, float) for v in args[:2])
                  and args[2]["define"] in ("MOVE_WALK", "MOVE_RUN"), why)
    # Only model-dependent camera and gaze adjustments may be conditional.
    for op in calls:
        cond = op.get("condition")
        if cond:
            _need(completes and op["method"] in ("LookAt", "PlayTargetRelationCamera")
                  and re.fullmatch(r"(?:p1:Get(?:Race|Tribe|Sex)\(\)|(?:RACE|TRIBE|SEX)_[A-Z]+|"
                                   r"not|and|[0-9() =?:])+", cond), why)


def _movie_tail(ctx, stages):
    from msq_steps import (_need, _objective_listeners, _one, _script, _target,
                           _verify_hook, _witness)

    why = "unbound-clip"
    raw, d, steps = ctx["raw"], ctx["dispatch"], ctx["definition"]["steps"]
    _need([v["seq"] for v in stages] == [v["seq"] for v in steps] and
          all(not v["block"] and v["sites"] for v in stages)
          and stages[0]["op"] == "accept" and stages[-1]["op"] == "complete", why)
    movies = {s["scene"] for s in raw["scenes"] if any(
              op["method"] == "PlayCutScene" for op in s["steps"])}
    sites = [site for stage in stages for site in stage["sites"]]
    n = _one(movies - {k for site in sites for k in site["clips"]}, why)
    _need([v["role"] for v in d["unusedScenes"] if v["scene"] == n] == ["cutscene"]
          and not any(n in v["scenes"] or n+1 in v["scenes"] for v in sites)
          and not any(n == p["scene"] for v in d["interactions"] for p in v.get("playPlan", [])), why)
    i = _one((j for j, s in enumerate(stages) if any(n-1 in v["scenes"] for v in s["sites"])), why)
    step, stage = steps[i], stages[i]
    seq = step["seq"]
    _need(0 < i < len(stages)-1 and step["type"] == stage["op"] == "talk"
          and step["kinds"] == ["talk"] and not step.get("areaRows")
          and [(s["seq"], v["scene"]) for s in steps for v in s.get("scenes", [])
               if n-1 <= v["scene"] <= n+1] == [(seq, n-1), (seq, n+1)]
          and [(s["seq"], p["scene"]) for s in steps for v in s.get("interactions", [])
               for p in v.get("playPlan", []) if n-1 <= p["scene"] <= n+1] ==
              [(seq, n-1), (seq, n+1)], why)
    group = [v for v in d["interactions"] if v["sequence"] == seq]
    left, right = group[:2]
    cross = d["e28"]["crossCheck"]
    names = [v["actor"]["define"] for v in group]
    listeners = _objective_listeners(ctx, seq, left)
    _need(cross["readable"] and cross["orderConsistent"] and not cross["violations"]
          and not cross.get("conflicts") and not d.get("override") and not d.get("previousBuildDisagreements")
          and not any(v["sequence"] == seq for v in d["noScene"])
          and names == [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq]
          and len(set(names)) == len(listeners) == len(names)
          and [v["actor"]["id"] for v in group] == [v["id"] for v in listeners]
          and right["actor"]["listenerRow"] == left["actor"]["listenerRow"]+1
          and [(v, s["scene"]) for v in d["interactions"] for s in v["scenes"]
               if n-1 <= s["scene"] <= n+1] == [(left, n-1), (right, n+1)], why)
    _verify_hook(raw, seq, names)
    target = _target(ctx, step, "npc")
    _need(_witness(ctx, step, "npc", target[0], steps[i+1]["seq"]) == [n-1]
          and stage["sites"] == [validate_site(ctx, "npc", *target, [n-1])], why)
    _script(ctx, [n-1, n, n+1])
    scenes = {s["scene"]: s for s in raw["scenes"]}
    for j, k in enumerate((n-1, n+1)):
        _joined_talk(ctx, group[j], step["interactions"][j], listeners[j], scenes[k], j == 0)
    film = scenes[n]["steps"]
    methods = [v["method"] for v in film]
    # Both reviewed clips of 68062 share one handler and one acknowledgement.
    # Other gaps still admit precisely one PlayCutScene between their brackets.
    plays = [v for v in film if v["method"] == "PlayCutScene"]
    if ctx["id"] == 68062:
        pair = [("NCUT_EVENT_05110", 1459), ("NCUT_EVENT_05120", 1460)]
        _need((seq, n, target[:3]) == (2, 10, (1020270, 6851575, 628))
              and names == ["ACTOR5", "ACTOR6", "ACTOR7"] and right["actor"]["id"] == 1020465
              and [v["scenes"][0]["speakers"] for v in group[:2]] == [["TATARU"], ["ALPHINAUD"]]
              and d["unusedScenes"] == [{"scene": n, "role": "cutscene"}]
              and scenes[n]["params"] == ["quest", "player", "target"]
              and [(v["args"], v["cutsceneIds"]) for v in plays] ==
                  [([{"define": key}], [clip]) for key, clip in pair]
              and all([(v["instruction"], v["cutsceneId"]) for v in src["cutscenes"]] == pair
                      for src in (ctx["story"], ctx["definition"])), why)
    else:
        _one(plays, why)
    carry_bgm = (ctx["id"], seq, n, target[0]) == (69893, 1, 4, 1038570) and methods == [
        "BeginCutScene", "PlayCutScene", "DisableSceneSkip", "LastingBGM", "PlayBGM",
        "EnableSceneSkip", "EndCutScene", "Skip", "return"] and plays[0]["cutsceneIds"] == [2593] and (
        plays[0]["args"] == [{"define": "CUTSCENE0"}] and film[4]["args"] == [{"define": "BGM_MUSIC_NO_MUSIC"}])
    _need(all((v["method"] in _CINEMATIC or carry_bgm and v["method"] == "LastingBGM" and not v["args"]
               or v["method"] == "PlayBGMWithVolume" and
               v["args"] == [{"define": "BGM_MUSIC_NO_MUSIC"}, {"define": "BGMVOLUME_TYPE_NO_MUSIC"}, False])
              and not v.get("condition") for v in film)
          and methods.count("BeginCutScene") == methods.count("EndCutScene") == 1
          and all(methods.index("BeginCutScene") < j < methods.index("EndCutScene")
                  for j, method in enumerate(methods) if method == "PlayCutScene"), why)
    for play in plays:
        clip = _one(play["cutsceneIds"], why)
        instruction = _one(play["args"], why)["define"]
        _need(play["actor"] == "quest" and play["cutsceneFiles"] == [f"data/story/cutscenes/{clip}.json"]
              and all([v["cutsceneId"] for v in source["cutscenes"] if v["instruction"] == instruction] == [clip]
                      for source in (ctx["story"], ctx["definition"])), why)
    site = validate_site(ctx, "npc", *target, [n-1, n])
    _need(site["scenes"] == [n-1, n] and site["clips"] == [n], why)
    return [*stages[:i], dict(stage, sites=[site]), *stages[i+1:]]


# An unassigned movie between a confirmed objective and the next NPC's
# independently named dialogue. Each tuple ties the receipt to the source
# handler, the two actors and ordered sheet movies, never just adjacency.
_FOLLOWUPS = {
    # phase, operation, receiver, next speaker, movie scene, end voice, next voice, films
    69154: (2, "deliver", 1029761, 1029647, 8, "URIANGER", "THANCRED", [2027, 2028]),
    69310: (2, "deliver", 1033819, 1033818, 7, "MYSTERYVOICE", "TATARU", [2319]),
    70432: (4, "talk", 1046930, 1046931, 22, "WUKLAMAT", "PESHIWA", [3307, 3518]),
}


def _followup(ctx, stages):
    from msq_steps import _need, _one

    seq, op, actor, other, n, before, after, ids = _FOLLOWUPS[ctx["id"]]
    why = "unbound-clip"
    d, raw = ctx["dispatch"], ctx["raw"]
    stage = stages[seq]
    site, = stage["sites"]
    _need(stage["seq"] == seq and stage["op"] == op and site["actor"] == actor
          and site["scenes"] == ([n-2,n-1] if op == "deliver" else [n-1]) and not site["clips"]
          and all(not st["block"] for st in stages) and not stage.get("counter")
          and not d.get("override") and not d.get("previousBuildDisagreements")
          and [r["role"] for r in d["unusedScenes"] if r["scene"] == n] == ["cutscene"], why)
    seqs = ctx["story"]["objectives"]["sequences"]
    actors = _one((r["listeners"] for r in seqs if r["seq"] == seq), why)
    left, right = [e for e in d["interactions"] if e["sequence"] == seq][:2]
    cross = d["e28"]["crossCheck"]
    names = [r["actorDefine"] for r in cross["listenerOrder"] if r["sequence"] == seq]
    _need(cross["readable"] and cross["orderConsistent"] and not cross["violations"]
          and not cross.get("conflicts") and [(a["id"],a["role"]) for a in actors[:2]]
          == [(actor,"target"),(other,"present")] and left["completesStep"] and not right["completesStep"]
          and left["confidence"] == "join" and right["confidence"] in ("join","order-dp")
          and left["actor"]["listenerRow"]+1 == right["actor"]["listenerRow"]
          and [v["actor"]["define"] for v in (left,right)] == names[:2]
          and [raw["defines"][k]["value"] for k in names[:2]] == [actor,other], why)
    owners = [(v["sequence"], v["actor"]["id"], p["scene"]) for v in d["interactions"]
              for p in v.get("playPlan",()) if n-1 <= p["scene"] <= n+1]
    _need(owners == [(seq, actor, n-1), (seq, other, n+1)], why)

    def calls(k):
        row = _one((r for r in raw["scenes"] if r["scene"] == k), why)
        _need(row["handler"] == f"OnScene{k:05d}", why)
        return row["steps"]

    for k, voice in ((n-1,before),(n+1,after)):
        lines = calls(k)
        _need([c["args"] for c in lines if c["method"] == "return"] == [[]]
              and not any(c["method"] in ("YesNo","Menu","CancelEventScene","PlayCutScene",
                          "ContinueEventBGMUntilWarp","QuestReward","QuestCompleted") for c in lines), why)
        from msq_branch_dialogue import guard_line
        talk = [c for c in lines if c["method"] == "Talk"]
        row = _one((r for r in (left if k == n-1 else right)["scenes"] if r["scene"] == k), why)
        _need(len(talk) == row["talkLines"] and talk[-1]["actor"] == "target" and
              sorted({c["speakerKey"] for c in talk}) == row["speakers"], why)
        for line in talk:
            key = line["speakerKey"]
            _need(line["text"].strip() and line["textKey"].startswith(f"TEXT_{raw['nativeId'].upper()}_{key}_")
                  and line["args"][2] == {"define":line["textKey"]} and
                  (key == voice if line["actor"] == "target" else
                   k == n-1 and key == after and guard_line(ctx,k,line)), why)
    film = calls(n)
    allowed = {"BeginCutScene", "PlayCutScene", "EndCutScene", "Skip", "DisableSceneSkip",
               "EnableSceneSkip", "StopEventBGM", "ContinueEventBGM", "PlayBGM", "PlayBGMWithVolume", "return"}
    _need(all(c["method"] in allowed and not c.get("condition") for c in film) and film[-1]["args"] == []
          and [c["method"] for c in film if c["method"] in ("BeginCutScene","PlayCutScene","EndCutScene","return")]
          == ["BeginCutScene", *(["PlayCutScene"]*len(ids)), "EndCutScene", "return"], why)
    for c, clip in zip((c for c in film if c["method"] == "PlayCutScene"), ids, strict=True):
        key = c["args"][0]["define"]
        _need(c["cutsceneIds"] == [clip] and c["cutsceneFiles"] == [f"data/story/cutscenes/{clip}.json"]
              and raw["defines"][key]["value"] == clip and all(
                  [r["cutsceneId"] for r in src["cutscenes"] if r["instruction"] == key] == [clip]
                  for src in (ctx["story"],ctx["definition"])), why)
    bound = validate_site(ctx, "npc", actor, site["instance"], site["territory"], site["position"], [*site["scenes"],n])
    if op == "deliver":
        _need(not bound["fade"], why)
        bound["eventItem"] = site["eventItem"]
    return [*stages[:seq], dict(stage, sites=[bound]), *stages[seq+1:]]


def bind_movie_tail(ctx, stages):
    """Attach one unclaimed film to a witnessed talk without mutating the route."""
    try:
        return _followup(ctx, stages) if ctx["id"] in _FOLLOWUPS else _movie_tail(ctx, stages)
    except (ValueError, TypeError, KeyError, AttributeError, OSError, IndexError, OverflowError):
        return None


def bind_report_intro(ctx, stages):
    """Require the complete reviewed scene plan before enabling either reward intro."""
    try:
        return msq_gap.bind_report_intro(ctx, stages)
    except (ValueError, TypeError, KeyError, AttributeError, OSError, IndexError, OverflowError):
        return None


def resolve(ctx, step, following, reason):
    """Return a complete objective only after the ordinary scene resolver has declined."""
    try:
        if ctx["id"] in (68606, 69209):
            return msq_gap.resolve(ctx, step, following, reason)
        if (ctx["id"], step["seq"]) == (69916, 3):
            return _recurring(ctx, step, following, reason)
        if (ctx["id"], step["seq"]) in _PAIRS or (reason == "scene-gap" and step["seq"] == 1):
            return _pair(ctx, step, following, reason)
    except (ValueError, TypeError, KeyError, AttributeError, OSError, IndexError, OverflowError):
        pass
    return None
