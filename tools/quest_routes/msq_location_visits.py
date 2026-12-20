"""Reviewed TC waits followed by a territory visit or local conversations.

Retain all native presentation choices. No interaction at the departure
point can stand in for the destination event or its movie acknowledgement.
"""
import json
import math

import msq_batch as batch
import msq_choice_visits as visits
import msq_landing as landing
import msq_multi as multi
import msq_sites as sites
from msq_area_evidence import _check, _one
from msq_delivery import _reply, _SEQ
from msq_hw_entry import _interaction


# Pin the complete raw handlers, Quest, definition, scene dispatch and the
# untouched input projection. Alternate branches are part of this evidence.
_SOURCE = {
    69145: ("shb-2", "e30c2eba54e6a07be10b9de7210d020e632519ecfaff80bea3cac17f1f5b29e2"),
    69984: ("ew-3", "a97652aa25e49ae66d1a2754a8fb869e2923e3aa6a37f0116f0b299c57c74423"),
    70396: ("dt-1", "27e1f245d10c9ff1c67e21330216af09a5b811381789974e1300fe109bc73e25"),
    70426: ("dt-1", "d89bad5cb2289e4deb4e34794fe6ee1c2d91254cc0192aa68f35b02ad889f7fe"),
}
_ERRORS = (ValueError, TypeError, KeyError, IndexError, AttributeError, OSError, OverflowError)


def _wait_target(ctx, seq, target, n, action):
    """One timed object. Reject ambiguous actors, counters or action rows."""
    from msq_steps import _objective_listeners, _qualification, _target, _verify_hook, _witness

    _qualification(ctx, seq)
    story, raw = ctx["story"], ctx["raw"]
    step = ctx["definition"]["steps"][seq]
    actor, instance, zone, point = _target(ctx, step, "eobj")
    todo = _one(step["todos"])
    macro = _one(todo["textMacros"])
    counter = _one(step["counters"])
    _check(step["type"] == "wait-at-location" and step["kinds"] == ["interact-eobj"]
           and not step["alsoTypes"] and (actor, instance, zone) == target
           and (macro["sheet"], macro["id"]) == ("EObj", actor)
           and counter["var"] == "UI8AL" and counter["max"] == 0
           and _one(story["scriptEventObjects"])["id"] == actor)
    for prefix, expected in (("EOBJECT", actor), ("EVENTACTION", action)):
        symbol = prefix + "0"
        _check([k for k in raw["defines"] if k.startswith(prefix)] == [symbol]
               and raw["defines"][symbol]["value"] == expected
               and [(p["instruction"], p["value"]) for p in story["questParams"]
                    if p["instruction"].startswith(prefix)] == [(symbol, expected)])
    entry = _interaction(ctx, seq, actor, n, "interact-eobj")
    listeners = _objective_listeners(ctx, seq, entry)
    cross = ctx["dispatch"]["e28"]["crossCheck"]
    names = [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq]
    _check(cross["readable"] and cross["orderConsistent"] and not cross["violations"]
           and names[0] == "EOBJECT0" and len(set(names)) == len(names) == len(listeners)
           and [raw["defines"][name]["value"] for name in names] == [v["id"] for v in listeners])
    _verify_hook(raw, seq, names)
    if ctx["id"] in (69984, 70396):
        # These order-dp bindings each miss one adjacent handler. Verify
        # the assigned half here, then check the complete pair in its route.
        source = _one(v for v in step["interactions"] if v["actorId"] == actor)
        _check(entry["confidence"] == source["confidence"] == "order-dp" and not source["pinned"]
               and source["headScene"] == n and entry["actor"]["condition"] == [0, 0]
               and source["scenes"] == [n] and not source["completesStep"])
        return actor, instance, zone, point
    _check(_witness(ctx, step, "eobj", actor, seq + 1, area=True) == [n])
    return actor, instance, zone, point


def _wait(ctx, seq, target, n):
    placement = _wait_target(ctx, seq, target, n, 12)
    site = sites.validate_site(ctx, "eobj", *placement, [n])
    _check(site["scenes"] == [n] and site["fade"] and not site["clips"])
    return dict(seq=seq, op="wait", sites=[dict(site, eventAction=12)], block="")


def _presentation(calls, n):
    """Reviewed exceptions to the common dialogue allowlist, with no state change."""
    from msq_steps import _PRESENTATION, _uses_result

    actions = calls[n]
    _reply(_one(op for op in actions if op["method"] == "return"), [])
    _check(actions[-1]["method"] == "return" and not any(
        op["method"] in ("LoadMovePosition", "ContinueEventBGMUntilWarp") for op in actions))
    special = [v for v in actions if v["kind"] not in _PRESENTATION]
    if n == 3:
        # The voyage answer affects only gestures and text. The player
        # returns no selection to the server. Two camera groups bracket it.
        ask = _one(op for op in special if op["method"] == "Menu")
        _check(ask["id"] == 380 and ask["actor"] == "quest" and len(ask["textKeys"]) == 4
               and ask["args"] == [{"define": key} for key in ask["textKeys"]]
               and not ask.get("condition") and not any(_uses_result(v.get("args"), 380) for v in actions))
        arms = [v for v in actions if "ret#" in v.get("condition", "")]
        _check(all(v["kind"] in ("animation", "talk", "wait") for v in arms)
               and {v["condition"] for v in arms} == {"ret#380 == 1", "not (ret#380 == 1) and ret#380 == 2",
                                                       "not (ret#380 == 1) and not (ret#380 == 2)"})
        special.remove(ask)
    if n == 13:
        # Minfilia's two dialogue answers converge. The scene returns no
        # result and the next objective is Thancred on the stone bridge.
        ask = _one(special)
        _check(ask["method"] == "Menu" and ask["actor"] == "quest" and ask["id"] == 62
               and not ask.get("condition") and len(ask["textKeys"]) == 3
               and ask["args"] == [{"define": k} for k in ask["textKeys"]]
               and all("ret#62" not in v.get("condition", "") and not _uses_result(v["args"], 62)
                       for v in actions))
        return
    # Race-specific camera angles converge before the next conversation.
    # CancelMove after FadeOut is not an instruction to relocate the player.
    for end in {3: (1709, 1979), 18: (599,), 32: (334,)}.get(n, ()):
        for jump, race in zip(special[:2], ("MICOTTAE", "JJM"), strict=True):
            i = jump["i"]
            _check(jump["kind"] == "jmp" and jump["raw"] == {"target": end, "dir": "forward"}
                   and jump["condition"] == "not (p1:GetRace() == RACE_LALAFELL) and "
                   f"not (not p1:GetRace() == RACE_{race})"
                   and actions[i-1]["method"] == actions[i+1]["method"] == "PlayTargetRelationCamera")
        special = special[2:]
    if n in (32, 38):
        cancel = _one(special)
        _check(cancel["method"] == "CancelMove" and cancel["actor"] == "quest"
               and not cancel["args"] and not cancel.get("condition")
               and any(v["method"] == "FadeOut" for v in actions[:cancel["i"]]))
    else:
        _check(not special)


def _gate(ctx, calls, route):
    from msq_steps import _qualification

    _qualification(ctx, 6)
    step = ctx["definition"]["steps"][6]
    story, raw = ctx["story"], ctx["raw"]
    marker = _one(step["areaRows"])
    todo = _one(t for t in story["objectives"]["todos"] if t["completesSeq"] == 6)
    detail = _one(todo["levelDetails"])
    _check(step["type"] == "unknown" and step["kinds"] == ["talk", "zone-arrival"]
           and marker["levelRow"] == detail["levelId"] == 7931497
           and marker["evidence"] == "client-sheet" and marker["levelType"] == 51
           and marker["territoryId"] == raw["defines"]["TERRITORYTYPE0"]["value"] == 815
           and _one(story["content"]["territoryParams"])["territoryId"] == 815
           and all(marker[k] == detail[k] for k in ("territoryId", "position", "radius", "levelType"))
           and [(t["id"], t["role"]) for t in todo["targets"]] ==
           [(5020000, "content-result"), (1028305, "area-target")])
    _interaction(ctx, 6, 5020000, 29, "duty-entry")
    _interaction(ctx, 6, 1028305, 30, "talk")
    prefix = " and ".join([f"not ({_SEQ} == SEQ_{i})" for i in (0, 2, 3, 4, 5)] + [f"{_SEQ} == SEQ_6"])
    for suffix in ("p3 == BASE_ID_TERRITORY_TYPE", "not (p3 == BASE_ID_TERRITORY_TYPE) and p3 == ACTOR12"):
        guard = prefix + " and " + suffix
        _reply(_one(v for v in raw["hooks"]["IsAcceptEvent"]["steps"] if v.get("condition") == guard),
               [True], guard)
    _check(raw["defines"]["ACTOR12"]["value"] == 1028305)
    prompt, answer, done = calls[30][-3:]
    _check(prompt["method"] == "YesNo" and prompt["id"] == 5 and not prompt.get("condition"))
    _reply(answer, [{"result": 5}])
    _reply(done, [])
    before = _one(route[5]["sites"])
    _check((before["actor"], before["instance"], before["territory"]) == (1028305, 7944371, 813)
           and _one(route[-1]["sites"])["territory"] == 815)
    gate = sites.validate_site(ctx, "npc", 1028305, 7944371, 813, before["position"], [30])
    _check(not gate["fade"] and not gate["clips"])
    # The level-51 arrival marker is not the warp destination.
    pin = _one(landing.review_pops(ctx).values())["pin"]
    _check(pin == (815, 7931496, "QST_LucKmd104_004", (-561.315, 38.125, -666.994), 1.96333498)
           and raw["defines"]["POPRANGE0"]["value"] == pin[1])
    gate["move"] = dict(territory=pin[0], pop=pin[1], position=list(pin[3]), yaw=pin[4])
    site = dict(kind="arrival", actor=5020000, instance=marker["levelRow"], territory=815,
                position=list(marker["position"]), scenes=[29], clips=[29], fade=False)
    return dict(seq=6, op="arrival", block="", sites=[site], departure=gate)


def _bridge(ctx, calls, result):
    from msq_steps import _script

    # The meeting takes place after the Exarch's reply and before the next
    # journal objective, which already describes that meeting in the past.
    _check(_one(result[1]["sites"])["scenes"] == [3] and _one(result[2]["sites"])["scenes"] == [5]
           and "和水晶公等人商討了接下來的目標" in ctx["definition"]["steps"][2]["journalText"])
    _script(ctx, [3], local=True)
    for scene, film in ((4, 2023), (29, 2024)):
        _script(ctx, [scene])
        clip = _one(op for op in calls[scene] if op["method"] == "PlayCutScene")
        sites._check_clip(ctx, scene, clip)
        _check(clip["cutsceneIds"] == [film])
    result[1] = visits._contact(ctx, 1, (1028923, 7919070, 844), [3, 4], 3)
    _check(_one(result[1]["sites"])["clips"] == [4])
    _presentation(calls, 13)
    result[3] = _wait(ctx, 3, (2009903, 7931485, 819), 13)
    result[6] = _gate(ctx, calls, result)


def _trial(ctx, calls, result):
    for scene in (18, 32, 38):
        _presentation(calls, scene)
    result[2] = _wait(ctx, 2, (2013635, 10279291, 1187), 18)
    for seq, actor, instance, scene in ((5, 1046839, 10279302, 32), (6, 1046844, 10279360, 38)):
        result[seq] = visits._contact(ctx, seq, (actor, instance, 1187), [scene], scene)
        site = _one(result[seq]["sites"])
        _check(site["fade"] and not site["clips"])


# POPRANGE order is checked against the Quest parameters and independent
# terrain markers. Keep the deck re-entry point separate from first boarding.
_PINS = {
    70396: ((962, 10340549, "QST_KinGma101", (-106.11, 3.899, 8.095), .97542894),
            (1206, 10339996, "QST_KinGma101", (-2.869, 16.347, 19.768), 2.89357317),
            (1206, 10833701, "QST_KinGma101", (-.009, 14.847, -6.871), 3.13524093),
            (1185, 10312565, "QST_KinGma101", (113.962, -16.561, 145.253), -2.12620941)),
    69984: ((962, 8957115, "QST_AktKmf110_002", (36.685, -16.247, 126.635), -.0553663),
            (956, 8957094, "QST_AktKmf110_001", (-606.682, -191.119, 301.693), 1.57010567),
            (956, 9063822, "QST_AktKmf110_001", (-408.624, -220.182, 302.105), .62194288)),
}


def _moves(ctx):
    rows = landing.review_pops(ctx)
    pins = _PINS[ctx["id"]]
    _check(tuple(v["pin"] for v in rows.values()) == pins)
    for index, pin in enumerate(pins):
        _check(ctx["raw"]["defines"][f"POPRANGE{index}"]["value"] == pin[1])
    return [dict(territory=z, pop=pop, position=list(point), yaw=yaw) for z, pop, _, point, yaw in pins]


def _sail(ctx, calls, seq, departure, scene, films, marker_id, move):
    """Separate arrival with movies from a gate that only grants transport."""
    from msq_steps import _qualification, _script

    _qualification(ctx, seq)
    raw, story = ctx["raw"], ctx["story"]
    step = ctx["definition"]["steps"][seq]
    actor, instance, origin = departure
    name, number, key = ("ACTOR1", 7, "TERRITORYTYPE0") if seq == 3 else ("ACTOR10", 37, "TERRITORYTYPE1")
    dest = move["territory"]
    marker = _one(step["areaRows"])
    todo = _one(v for v in story["objectives"]["todos"] if v["completesSeq"] == seq)
    detail = _one(todo["levelDetails"])
    extra = [1046492] if seq == 6 else []
    _check(step["type"] == "unknown" and step["kinds"] == ["talk", "zone-arrival"]
           and marker["levelRow"] == detail["levelId"] == marker_id and marker["levelType"] == 51
           and marker["territoryId"] == dest == raw["defines"][key]["value"]
           and marker["evidence"] == "client-sheet" and detail["object"] == 0
           and all(marker[k] == detail[k] for k in ("territoryId", "position", "radius", "levelType"))
           and [(v["id"], v["role"]) for v in todo["targets"]] ==
           [(5020000, "content-result")] + [(a, "area-target") for a in [*extra, actor]])
    # Reconstruct the positive PC entry guard and the separately ordered
    # NPC branch. Only the player already on deck takes ACTOR10 at seq 6.
    order = [v for v in ctx["dispatch"]["e28"]["crossCheck"]["listenerOrder"] if v["sequence"] == seq]
    _check([v["actorDefine"] for v in order[:2 + len(extra)]] ==
           ["BASE_ID_TERRITORY_TYPE", *(["ACTOR12"] if extra else []), name])
    prior = (1,) if seq == 3 else (1, 3, 4, 5)
    prefix = " and ".join([f"not ({_SEQ} == SEQ_{i})" for i in prior] + [f"{_SEQ} == SEQ_{seq}"])
    entry = f"p3 == BASE_ID_TERRITORY_TYPE and p2 == OBJ_KIND_PC and p0:GetCurrentTerritoryType() == {key}"
    branch = "not (p3 == BASE_ID_TERRITORY_TYPE) and " + ("not (p3 == ACTOR12) and " if extra else "")
    for suffix in (entry, branch + "p3 == " + name):
        guard = prefix + " and " + suffix
        _reply(_one(v for v in raw["hooks"]["IsAcceptEvent"]["steps"] if v.get("condition") == guard),
               [True], guard)
    _check(raw["defines"][name]["value"] == actor)
    binding = _one(t for t in step["interactions"] if t["actorId"] == actor)
    _check(binding["confidence"] == "order-dp" and not binding["pinned"])
    # The dispatch estimate assigns two repeat lines to the first crossing.
    # Native movie and fade pairs precede the ten deck conversations. At
    # the second crossing, 36 and 37 are identical gates. ACTOR10 owns 37.
    if seq == 3:
        _check(binding["headScene"] == 12 and [v["scene"] for v in ctx["dispatch"]["unusedScenes"]
                                                   if v["scene"] in (6, 7)] == [6, 7])
    else:
        _check(binding["headScene"] == 37 and calls[36] == calls[37] and calls[23] == calls[34])
    _check(calls[number] == calls[7] and [op["method"] for op in calls[number]] ==
           ["FadeOut", "WaitForFade", "Skip", "return", "return"])
    _reply(calls[number][-2], [True])
    _reply(calls[number][-1], [])
    _script(ctx, [scene])
    movies = [v for v in calls[scene] if v["method"] == "PlayCutScene"]
    _check([v["cutsceneIds"] for v in movies] == [[x] for x in films])
    for clip in movies:
        sites._check_clip(ctx, scene, clip)
    actor_row = _one(v for v in story["scriptActors"] if v["id"] == actor)
    place = _one(actor_row["placementCandidates"])
    _check((place["object"], place["levelId"], place["territoryId"]) == departure)
    gate = sites.validate_site(ctx, "npc", *departure, place["position"], [number])
    _check(gate["fade"] and not gate["clips"])
    arrival = dict(kind="arrival", actor=5020000, instance=marker_id, territory=dest,
                   position=list(marker["position"]), scenes=[scene], clips=[scene], fade=False)
    return dict(seq=seq, op="arrival", sites=[arrival], departure=dict(gate, move=move), block="")


def _deck(ctx, calls):
    from msq_steps import _qualification, _script

    _qualification(ctx, 4)
    step = ctx["definition"]["steps"][4]
    todo = _one(t for t in ctx["story"]["objectives"]["todos"] if t["completesSeq"] == 4)
    # ACTOR12 is on the shore. It offers re-boarding and must never count
    # as a sixth interview. The five targets all have placements on deck.
    shore = _one(todo["standingBy"])
    _check(shore["role"] == "present-indexed" and shore["id"] == 1046492
           and ctx["raw"]["defines"]["ACTOR12"]["value"] == shore["id"]
           and todo["qty"] == 5 and todo["levels"] == [10841797, 10339904, 10339905, 10339906, 10339908])
    counter = multi._counter(ctx, step, dict(todo, standingBy=[]))
    order = [v["actorDefine"] for v in ctx["dispatch"]["e28"]["crossCheck"]["listenerOrder"]
             if v["sequence"] == 4]
    _check(counter == "UI8AL" and order == [f"ACTOR{i}" for i in range(2, 13)]
           and multi._branches(ctx["raw"], 4, order, 5, counter) == 0)
    # Each first speech has a distinct follow-up. The identical text of
    # each follow-up appears as the same actor's ambient contact at seq 5.
    heads = [8, 10, 12, 14, 16]
    speakers = ("SAILORSUNBURNED", "FONJEANTAINE", "ADVENTURER04860", "GIGIMOLU", "HOOBIGOMERCENARY04860")
    for i, (head, name, repeat) in enumerate(zip(heads, speakers, (33, 26, 27, 28, 29), strict=True)):
        actor = todo["targets"][i]["id"]
        _check(ctx["raw"]["defines"][order[i]]["value"] == actor)
        entry = _interaction(ctx, 5, actor, repeat, "talk")
        _check(entry["completesStep"] is False and not entry.get("handsOverItems"))
        _script(ctx, [head, head+1, repeat])
        who, lines, _ = multi._speech(calls[head])
        speaker, later, _ = multi._speech(calls[head+1])
        _check(who == speaker == name and lines != later and multi._speech(calls[repeat])[:2] == (name, later))
    targets = multi._sites(ctx, step, todo, heads)
    _check({v["territory"] for v in targets} == {1206})
    return dict(seq=4, op="talk", block="", sites=targets, counter=counter)


def _shore(ctx, calls):
    """Review the optional re-entry evidence without granting quest progress."""
    # ACTOR12 appears in the same ToDo as the passengers but stands in
    # Sharlayan. In the fifth sequence dispatch assigns it to 35; the
    # unassigned 34 is an exact repeat of its explicit prompt at 23. The
    # next handler is the only remaining film for arrival in Tuliyollal.
    _interaction(ctx, 4, 1046492, 23, "talk")
    _interaction(ctx, 5, 1046492, 35, "talk")
    _check(calls[23] == calls[34] and calls[23][1]["method"] == "YesNo"
           and "航船甲板" in calls[23][1]["text"] and calls[23][2]["method"] == "CancelEventScene"
           and calls[23][2]["condition"] == "ret#1 == false")
    _reply(calls[23][-2], [True])
    _reply(calls[23][-1], [])
    crew = _one(v for v in ctx["story"]["scriptActors"] if v["id"] == 1046492)
    place = _one(crew["placementCandidates"])
    _check((place["territoryId"], place["levelId"], place["position"]) ==
           (962, 10312219, [138.444, -16.147, 221.393]))
    params = [v["instruction"] for v in ctx["story"]["questParams"]]
    _check(params.index("ACTOR12") < params.index("POPRANGE2") < params.index("POPRANGE3")
           < params.index("TERRITORYTYPE1"))
    # POPRANGE2 is inferred for re-entry. The normal crossing uses
    # POPRANGE1. Never use a shore repeat as a fifth conversation.
    return sites.validate_site(ctx, "npc", 1046492, 10312219, 962, place["position"], [23])


def _voyage(ctx, calls, result):
    departure, boarding, reentry, landing_point = _moves(ctx)
    placement = _wait_target(ctx, 1, (2013592, 10312637, 987), 2, 12)
    _check([v["method"] for v in calls[2]] == ["LookAt", "return"]
           and "決心" in _one(v for v in reversed(calls[3]) if v.get("textKey", "").endswith("_ERENVILLE_000_049"))["text"])
    _presentation(calls, 3)
    marker = sites.validate_site(ctx, "eobj", *placement, [2, 3])
    _check(marker["fade"] and not marker["clips"] and departure["territory"] == 962)
    result[1] = dict(seq=1, op="wait", block="", sites=[dict(marker, eventAction=12, move=departure)])
    result[3] = _sail(ctx, calls, 3, (1046493, 10312218, 962), 6, (3265, 3266), 10339984, boarding)
    result[4] = _deck(ctx, calls)
    result[6] = _sail(ctx, calls, 6, (1046502, 10339912, 1206), 35, (3267, 3268, 3269), 10312696, landing_point)
    shore = _shore(ctx, calls)
    _check(shore["fade"] and not shore["clips"] and shore["territory"] != boarding["territory"]
           and reentry["territory"] == boarding["territory"] and reentry != boarding
           and _one(result[-1]["sites"])["territory"] == landing_point["territory"])


def _confirm(calls, number):
    ask = _one(v for v in calls if v["method"] == "YesNo")
    cancel = _one(v for v in calls if v["method"] == "CancelEventScene")
    _check(ask["actor"] == "quest" and ask["id"] == number and not ask.get("condition")
           and cancel["i"] == ask["i"] + 1 and cancel["condition"] == f"ret#{number} == false"
           and not cancel["args"] and calls[-1]["method"] == "return")
    _reply(_one(v for v in calls if v["method"] == "return"), [])


def _harbor(ctx, calls, move):
    # The wait prompt is the sole unused live handler adjacent to the
    # movie. The second clip passes opaque, native presentation arguments.
    placement = _wait_target(ctx, 1, (2012226, 8957090, 956), 4, 13)
    _check([v["scene"] for v in ctx["dispatch"]["unusedScenes"] if v["role"] != "empty-handler"] == [3]
           and "等待夥伴們" in calls[3][2]["text"] and calls[4][0]["method"] == "ContinueEventBGMUntilWarp")
    _confirm(calls[3], 2)
    _reply(calls[4][-1], [])
    site = sites.validate_site(ctx, "eobj", *placement, [3])
    _check(not site["fade"] and not site["clips"])
    first, second = [v for v in calls[4] if v["method"] == "PlayCutScene"]
    sites._check_clip(ctx, 4, first)
    _check(second["args"] == [{"define": "CUT_SCENE_N_02"}, None, {"expr": "p0:GetCutSceneArgs()"},
                              *({"expr": f"p0:GetCutSceneArgs()[{i}]"} for i in (1, 2, 3))]
           and not second.get("condition") and second["cutsceneLines"] == [128])
    for i, op in enumerate((first, second), start=1):
        name, film = f"CUT_SCENE_N_0{i}", 2698 + i
        _check(op["args"][0] == {"define": name} and op["cutsceneIds"] == [film]
               and ctx["raw"]["defines"][name]["value"] == film
               and [p["value"] for p in ctx["story"]["questParams"] if p["instruction"] == name] == [film]
               and all([p["cutsceneId"] for p in table["cutscenes"] if p["instruction"] == name] == [film]
                       for table in (ctx["story"], ctx["definition"])))
    # Leave the native GetCutSceneArgs calls intact. Neither clip chooses
    # another scene, returns a value nor changes the destination.
    site.update(scenes=[3, 4], clips=[4], eventAction=13, prompt="normal", move=move)
    return dict(seq=1, op="wait", block="", sites=[site])


def _facility_trigger(ctx, calls, move):
    """Use the quest-enabled cylinder, not the much smaller ToDo marker."""
    from msq_steps import _PRESENTATION, _qualification

    _qualification(ctx, 6)
    step, raw = ctx["definition"]["steps"][6], ctx["raw"]
    hooks = raw["hooks"]
    guard = "== SEQ_6 and p4 == EVENTRANGE0"
    blocked, allow = [v for v in hooks["IsAcceptEvent"]["steps"] if guard in v.get("condition", "")]
    mode = hooks["GetConditionId"]["steps"][0]
    _check([v for v in hooks["IsAnnounce"]["steps"] if guard in v.get("condition", "")] == [blocked, allow]
           and blocked["args"] == [False] and allow["args"] == [True]
           and blocked["condition"] == allow["condition"] + " and 1 <= p1:GetQuestUI8AL(p0:GetQuestId())"
           and mode["condition"].endswith(guard) and mode["args"] == [{"define": "EVENT_STATE_MOUNT_LIGHT"}]
           and step["type"] == "talk" and step["kinds"] == ["kill", "talk"] and not step["kills"]
           and _one(step["areaRows"])["levelRow"] == 8957096)
    key = raw["defines"]["EVENTRANGE0"]["value"]
    _check(key == 8957095 and [p["value"] for p in ctx["story"]["questParams"]
                               if p["instruction"] == "EVENTRANGE0"] == [key])
    # The area is bound by script. Order-DP puts its long scene on an
    # unnamed extra. Both adjacent choices are the same elevator dialogue.
    guess = _one(v for v in step["interactions"] if v["headScene"] == 20)
    _check(guess["confidence"] == "order-dp" and not guess["pinned"] and guess["actorId"] == 1040474
           and calls[19] == calls[30] == calls[40] and "驚愕所" in next(v["text"] for v in calls[20]
                                                                  if v["kind"] == "talk"))
    dismount, walk = [v for v in calls[20] if v["kind"] not in _PRESENTATION]
    anchor = _one(v for v in calls[20] if v["method"] == "LoadMovePosition")
    _check(dismount["method"] == "Dismount" and dismount["condition"] == "p1:IsMount() == true"
           and anchor["args"] == [{"define": "PLANDEF_LOC_POS_ACTOR0"}] and anchor["i"] < walk["i"]
           and walk["method"] == "Move" and walk["actor"] == "player"
           and walk["args"] == [*anchor["args"], {"define": "MOVE_WALK"}]
           and any(v["method"] == "FadeOut" for v in calls[20][walk["i"]+1:]))
    _reply(calls[20][-1], [])
    # The terrain and its digest were checked by review_pops. Bind the
    # exact event layer independently of the range displayed in the log.
    path = ctx["root"] / "work/codex/cache/territories/k5f1/scene/markers.json"
    event = _one(row for row in json.loads(path.read_bytes())["markers"]["eventRanges"]
                 if row["InstanceId"] == key)
    transform = event["transform"]
    _check(event["layer"] == "QST_AktKmf110_001" and event["trigger"]["shape"] == "TriggerBoxShapeCylinder"
           and event["trigger"]["enabled"] is False and transform["rotation"] == [0, 0, 0]
           and event["position"] == transform["translation"] == [-277.927, -201.6335, 301.7741]
           and transform["scale"] == [145, 25, 145])
    radius, height, _ = transform["scale"]
    site = dict(kind="arrival", actor=5000000, territory=956, instance=key, position=event["position"],
                radius=radius, halfHeight=height, scenes=[20], clips=[], fade=True, move=move)
    return dict(seq=6, op="arrival", sites=[site], block="")


def _facility(ctx, calls, result):
    from msq_steps import _qualification, _script, _target, _verify_hook, _witness

    harbor, lift, exit_point = _moves(ctx)
    result[1] = _harbor(ctx, calls, harbor)
    for seq in (4, 5):
        _qualification(ctx, seq)
    step = ctx["definition"]["steps"][4]
    target = _target(ctx, step, "npc")
    _check(target[:3] == (1040467, 8957092, 956) and
           _interaction(ctx, 4, target[0], 17, "talk")["confidence"] == "order-dp")
    _confirm(calls[17], 5)
    _check(calls[17][3]["speakerKey"] == "CLARILAINE" and "升降機" in calls[17][3]["text"])
    gate = sites.validate_site(ctx, "npc", *target, [17])
    _check(gate["fade"] and not gate["clips"])
    result[4] = dict(seq=4, op="talk", sites=[dict(gate, prompt="normal", move=lift)], block="")
    # Although both actors have ToDo rows, the lift operator has no
    # progression interaction. Only Fourchenault's scene leads to seq 6.
    step = ctx["definition"]["steps"][5]
    _verify_hook(ctx["raw"], 5, ["ACTOR13", "ACTOR12"])
    _check([t["enpcBaseId"] for t in step["targetEnpc"]] == [1040468, 1040467]
           and _witness(ctx, step, "npc", 1040468, 6) == [18])
    npc = step["targetEnpc"][0]
    _script(ctx, [18])
    _check(npc["levelRow"] == 8957093 and npc["territoryId"] == 956
           and multi._speech(calls[18])[0] == "FOURCHENAULT"
           and "驚愕所" in multi._speech(calls[18])[1][-1])
    contact = sites.validate_site(ctx, "npc", 1040468, 8957093, 956, npc["position"], [18])
    result[5] = dict(seq=5, op="talk", block="", sites=[contact])
    result[6] = _facility_trigger(ctx, calls, exit_point)
    for move, next_step, limit in ((harbor, 2, 4), (lift, 5, 10), (exit_point, -1, 4)):
        site = _one(result[next_step]["sites"])
        _check(move["territory"] == site["territory"] and math.dist(move["position"], site["position"]) < limit)


def bind(ctx, route):
    """Return only a complete, unmodified-source route. Reject partial bindings."""
    try:
        q = ctx["id"]
        if type(q) is not int or q not in _SOURCE or type(route) is not list:
            return None
        lane, digest = _SOURCE[q]
        docs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
        _check(ctx["root"] == batch.ROOT and ctx["lane"] == lane
               and landing._digest(docs + [route]) == digest)
        result = list(route)
        {69145: _bridge, 69984: _facility, 70396: _voyage, 70426: _trial}[q](ctx, sites._script(ctx), result)
        _check(not any(stage["block"] for stage in result) and not batch.unbound_content(ctx, result))
        return result
    except _ERRORS:
        return None


def matches(ctx, stage):
    from msq_steps import make_steps

    try:
        q, seq = ctx["id"], stage["seq"]
        if type(q) is int and q in _SOURCE and type(seq) is int and 0 < seq < 255:
            base = [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)]
            result = bind(ctx, base)
            return (result is not None and result[seq] != base[seq] and stage == result[seq]
                    and landing._digest(stage) == landing._digest(result[seq]))
    except _ERRORS:
        pass
    return False
