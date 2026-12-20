"""Prove scene-local choices and their adjacent interactions without evaluating Lua."""
import hashlib
import json
import math
import re

from msq_sites import validate_site


# Only reviewed call streams are eligible. The jump destination and the menu
# loop are especially sensitive to edits outside of the conditional lines.
# (quest, sequence): refusal, next, scene, digest of the handler's steps
_REVIEW = {
    (70425, 3): ("scene-choice", 4, 15, "c116d2610ad68823b4fbcca356f1c72fa1efb354ef35911833a233901794ee8c"),
    (70477, 2): ("scene-choice", 3, 6, "68cfd950bc97313ad8be6a6647e66b5063ee05303cad47b3d5e290bd548815d1"),
    (69994, 1): ("scene-branch", 2, 6, "61b1544fa484948ce7b20f1321b399747bc67b4ad29c1c47af2a3398d97e24dc"),
    (70841, 2): ("scene-action", 3, 10, "0c90479ce4a2a677c168bfcd68c4275e9f25b1ecc8d3d692631df8df4b061409"),
}
_ERRORS = (ValueError, TypeError, KeyError, IndexError, OSError, AttributeError, OverflowError)

# First conversation and next objective (actor, instance, territory, scene),
# optional movement and digest of the native handlers, listener hooks and
# Quest parameters. The latter also fixes the adjacent and unassigned scenes.
_FIRST = {
    70413: ("scene-branch", (1047502, 10272021, 1187, 8), (1046946, 10829559, 1187, 10),
            10273297, "e7752c0168fff2ac9f550052cedbea18ff286ebfb9a971520c412e845a08f0e3"),
    68504: ("scene-choice", (1024040, 7074616, 130, 2), (1024041, 7074617, 130, 3),
            None, "f58a70235d8459782a1cbb7189913fd69c3dfedc8de72c7b4321cdc87979c200"),
    68835: ("scene-choice", (1029013, 7926169, 815, 3), (1029014, 7926209, 819, 12),
            7926816, "ad9f9ef239775d816cb79c766b1376e9a5c5331205d5a84b5e9ae54e2bc80f7b"),
}

# Same evidence as _FIRST. A search contact can have no event hook at all,
# while a ferry must retain both its first prompt and repeatable boarding.
_TRIPS = {
    (69902, 2): ("special-objective", (1038744, 8912071, 956, 7), (1038747, 8912334, 962, 8),
                 8912364, "e549bfc879d751fe23af74cc348d0626a95025912970a082645eb2765014fcaf"),
    (70070, 1): ("scene-choice", (1039627, 9160609, 957, 5), (1039632, 9160642, 1056, 10),
                 9159691, "f471e957b66f4c27b26772e02fac73afd10ecdd99e5832cc292ebce4e268c0d0"),
}


def guard_line(ctx, scene_number, op, *, prefix="BIND_ACTOR_"):
    """A bare $N speaker must bind a unique present NPC at this objective."""
    try:
        raw, story = ctx["raw"], ctx["story"]
        handler, = (h for h in raw["scenes"] if h["scene"] == scene_number)
        match = re.fullmatch(r"\$(\d+)", op["actor"])
        if (not match or op["kind"] != "talk" or op["method"] != "Talk"
                or handler["steps"][op["i"]] != op or op.get("condition")):
            return False
        bind, = (v for v in handler["steps"] if v.get("id") == int(match[1]))
        if not (bind["i"] < op["i"] and bind["method"] == "BindCharacter" and
                bind["kind"] == "bind" and bind["actor"] == "quest" and not bind.get("condition")):
            return False
        arg, = bind["args"]
        key = arg["define"]
        level = raw["defines"][key]["value"]
        if not key.startswith(prefix) or [v["value"] for v in story["questParams"]
                                                if v["instruction"] == key] != [level]:
            return False
        step, = (s for s in ctx["definition"]["steps"] for v in s["interactions"]
                 if v["completesStep"] and v["headScene"] == scene_number)
        lead, = step["targetEnpc"]
        (actor, point), = ((v, p) for v in story["scriptActors"] for p in v.get("placementCandidates", [])
                           if p["levelId"] == level)
        resident = actor["id"]
        listener, = (v for s in story["objectives"]["sequences"] if s["seq"] == step["seq"]
                     for v in s["listeners"] if v["id"] == resident)
        ambient, = (v for v in ctx["dispatch"]["interactions"] if v["sequence"] == step["seq"]
                    and v["actor"]["id"] == resident)
        ref = raw["defines"][ambient["actor"]["define"]]
        if not (point["object"] == resident and point["levelType"] == 8 and
                point["territoryId"] == lead["territoryId"] and listener["role"] == "present"
                and listener["kind"] == "ENpcResident" and listener["todoIndex"] == 255
                and ref["kind"] == listener["kind"] and ref["value"] == resident
                and ambient["completesStep"] is False and ambient["actor"]["condition"] == [0, 0]
                and actor["name"] == listener["name"] == ref["name"] == ambient["actor"]["name"]
                and actor["name"] and op.get("speaker", actor["name"]) == actor["name"]):
            return False
        return validate_site(ctx, "npc", resident, level, point["territoryId"],
                             point["position"], [scene_number])["instance"] == level
    except _ERRORS:
        return False


def _contacts(calls, menu, prefix):
    """Each remaining contact selects one distinct branch and removes just itself."""
    inserts = [v for v in calls if v["method"] == "table.insert"]
    removes = [v for v in calls if v["method"] == "table.remove"]
    if not (len(inserts) == len(removes) == 4 and menu["condition"] == "for loop"
            and menu["args"] == [{"define": menu["textKey"]}, {"expr": "unpack({})"}]
            and menu["textKey"].startswith(prefix + "Q1_") and menu["text"].strip()
            and [v["method"] for v in calls if v["kind"] == "script_function"] ==
            ["table.insert"] * 4 + ["unpack"] + ["table.remove"] * 4):
        return False
    reject, start = [], menu["i"] + 1
    for index, (added, removed) in enumerate(zip(inserts, removes), 1):
        key = prefix + f"A1_000_{index:03d}"
        test = "{}[ret#" + str(menu["id"]) + "] == " + key
        condition = " and ".join(["for loop", *reject, test])
        branch = calls[start:removed["i"]]
        lines = [v for v in branch if v["kind"] == "talk"]
        if not (added["i"] < menu["i"] and not added.get("condition")
                and added["args"] == [{"expr": "{}"}, {"define": key}]
                and added["textKey"] == key and added["text"].strip()
                and removed["args"] == [{"expr": "{}"}, {"result": menu["id"]}]
                and removed["condition"] == condition and lines
                and all(v["condition"] == condition and v["text"].strip()
                        and v["speaker"] == added["text"] for v in lines)
                and all(v["condition"] in ("for loop", condition) for v in branch)):
            return False
        reject.append("not (" + test + ")")
        start = removed["i"] + 1
    return all(not v.get("condition") for v in calls[start:])


def _menu(ctx, handler, reason):
    import msq_steps as st

    calls = handler["steps"]
    menu, = (v for v in calls if v["kind"] == "menu")
    m = menu["id"]
    if not (menu["method"] == "Menu" and menu["actor"] == "quest" and type(m) is int and
            [v["i"] for v in calls] == list(range(len(calls))) and
            [v for v in calls if v["method"] == "return"] == [calls[-1]]
            and calls[-1]["args"] == [] and not calls[-1].get("condition")):
        return False
    prefix = "TEXT_" + ctx["raw"]["nativeId"].upper() + "_"
    local = {"menu"}
    if reason == "scene-action":
        if not _contacts(calls, menu, prefix):
            return False
        local.add("script_function")
    elif reason == "scene-branch":
        jump, = (v for v in calls if v["kind"] == "jmp")
        # Only a forward race/camera branch in the prologue. The menu is
        # later even by the lower bound of one instruction per decoded call.
        if not (handler["structureFlags"] == ["jmp"] and jump["raw"]["dir"] == "forward"
                and jump["i"] < jump["raw"]["target"] < menu["i"]
                and jump["condition"] == "not (not p1:GetRace() == RACE_ROEGADYN)"):
            return False
        st._cosmetic_menu(ctx, calls)
        local.add("jmp")
    else:
        keys = menu["textKeys"]
        guard = menu.get("condition")
        question = 2 if guard else 1
        if not (len(keys) == len(set(keys)) == len(menu["texts"]) in (3, 4)
                and all(t.strip() for t in menu["texts"])
                and menu["args"] == [{"define": key} for key in keys]
                and keys[0].startswith(prefix + f"Q{question}_")
                and all(key.startswith(prefix + f"A{question}_") for key in keys[1:])):
            return False
        uses = [v for v in calls if "ret#" in v.get("condition", "")]
        conditions = {v["condition"] for v in uses}
        if guard:
            # A completed earlier quest adds a question and one optional reply.
            if not (len(keys) == 3 and guard == "p1:IsQuestCompleted(QST_CHK_00) == true"
                    and conditions == {guard + f" and ret#{m} == 1"}):
                return False
        else:
            # A three-answer menu can share the same reaction for answers 1 and 2.
            arms = ([f"not ret#{m} == 1 and ret#{m} == 2 or ret#{m} == 1"] if len(keys) == 4
                    else [f"ret#{m} == 2", f"not ret#{m} == 1"])
            if not any(conditions == {arm, f"not ({arm})"} for arm in arms):
                return False
        if not all(v["i"] > menu["i"] and v["kind"] in
                   {"turn", "wait", "animation", "talk", "camera"} for v in uses):
            return False
    return all(v["kind"] in st._PRESENTATION | local and
               v["method"] not in ("LoadMovePosition", "ContinueEventBGMUntilWarp") and
               (not st._uses_result(v.get("args"), m) or v["method"] == "table.remove")
               for v in calls)


def _review_route(ctx, digest):
    """Keep all native branches, including adjacent actors and the report."""
    q, raw, d = ctx["id"], ctx["raw"], ctx["dispatch"]
    params = ctx["story"]["questParams"]
    evidence = [raw["scenes"], raw["hooks"]["IsAcceptEvent"]["steps"],
                raw["hooks"]["IsAnnounce"]["steps"], params]
    data = json.dumps(evidence, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    if (hashlib.sha256(data.encode("utf-8")).hexdigest() != digest
            or any(raw["defines"][p["instruction"]]["value"] != p["value"] for p in params)):
        return False
    # No spare handler may be silently skipped or assigned to two listeners.
    steps = ctx["definition"]["steps"]
    index = ctx["definition"]["sceneDispatch"]
    unused = {70413: [(9, "cutscene")], 68504: [(7, "talk")], 69902: [], 70070: [(15, "empty-handler")],
              68835: [(n, "empty-handler") for n in range(5, 11)]}[q]
    omitted = {n for n, _ in unused}
    assigned = [h["scene"] for h in raw["scenes"] if h["scene"] not in omitted]
    links = [(v["seq"], a) for v in steps for a in v["interactions"]]
    for (seq, a), item in zip(links, d["interactions"], strict=True):
        actor = item["actor"]
        if (seq != item["sequence"] or a["actorId"] != actor["id"] or a["actorName"] != actor["name"]
                or a["actorDefine"] != actor["define"] or a["headScene"] != item["headScene"]
                or a["completesStep"] is not item["completesStep"] or a["playPlan"] != item["playPlan"]
                or a["scenes"] != [s["scene"] for s in item["scenes"]]):
            return False
    return ([(s["scene"], s["role"]) for s in d["unusedScenes"]] == unused
            and index["unusedScenes"] == d["unusedScenes"] and index["crossCheck"] == d["e28"]["crossCheck"]
            and index["noScene"] == [{k: v for k, v in item.items() if k != "reason"} for item in d["noScene"]]
            and [s["scene"] for v in d["interactions"] for s in v["scenes"]] == assigned
            and [s["scene"] for v in d["interactions"] for s in v["playPlan"]] == assigned
            and all([s["scene"] for s in v["scenes"]] in (
                [p["scene"] for a in v["interactions"] for p in a["playPlan"]],
                [p["scene"] for a in v["interactions"] if a["pinned"] for p in a["playPlan"]])
                    for v in steps))


def _first_site(ctx, step, target, entry, link, names, listeners):
    """Two verified contacts bracket either a local fade or a reviewed landing."""
    import msq_steps as st
    from msq_area_evidence import _npc
    from msq_landing import landing

    q, raw, d = ctx["id"], ctx["raw"], ctx["dispatch"]
    reason, source, dest, pop, digest = _FIRST[q]
    steps = ctx["definition"]["steps"]
    next_step = steps[2]
    other = st._target(ctx, next_step, "npc")
    n, after = source[-1], dest[-1]
    following, = (v for v in d["interactions"] if v["sequence"] == 2 and v["completesStep"])
    if (not _review_route(ctx, digest) or not link["pinned"] or step["type"] != "talk"
            or next_step["type"] != "talk" or target[:3] != source[:3] or other[:3] != dest[:3]
            or st._witness(ctx, next_step, "npc", other[0], steps[3]["seq"]) != [after]
            or any(v["needsFadeOrZoneMove"] is not (reason == "scene-choice") for v in (entry, link))
            or entry["scenes"][0]["fadeOutWithoutFadeIn"] is not (reason == "scene-choice")):
        return None
    # A display name is not a placement. Each end has a distinct, quest-gated
    # Level row, NPC handler, objective listener and speaking target.
    for pos, binding, objective in ((target, entry, step), (other, following, next_step)):
        actor, instance, zone, _ = pos
        table = json.loads(st._zone_file(ctx, zone)[0].read_bytes())
        row, = (v for v in table["npcs"] if v["enpcBaseId"] == actor)
        npc, = objective["targetEnpc"]
        _npc(ctx, npc, row, "QST_" + raw["nativeId"].split("_")[0], zone)
        lead = st._objective_listeners(ctx, objective["seq"], binding)[0]
        if (row["instanceId"] != instance or lead["name"] != npc["name"]
                or binding["actor"]["name"] != npc["name"]
                or not st._hw_speaks(raw, raw["scenes"][binding["headScene"]], npc["name"])):
            return None
    cross = d["e28"]["crossCheck"]
    following_names = [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == 2]
    if not following_names or following_names[0] != following["actor"]["define"]:
        return None
    st._verify_hook(raw, 2, following_names)
    if names:
        st._verify_hook(raw, 1, names)
        st.msq_single_contact._announce(raw, 1, names)
        mapped = {v["actorId"] for v in step["interactions"]}
        missing = [v["id"] for v in listeners if v["id"] not in mapped]
        if (names[0] != entry["actor"]["define"] or
                [raw["defines"][k]["value"] for k in names] != [v["id"] for v in listeners]
                or not entry["isAcceptPin"] or entry["e28IsAcceptPin"] != link["isAcceptPin"]
                or link["isAcceptPin"]["scenes"] != [n]
                or [v["actor"]["id"] for v in d["noScene"] if v["sequence"] == 1] != missing):
            return None
    else:
        # With exactly one sheet listener these scripts omit SEQ_1 entirely.
        # A rejected or conditional branch must never be treated as absent.
        if (len(listeners) != 1 or d["noScene"] or entry["confidence"] != "join"
                or any(v["basis"] != ["join:speaker-name"] for v in (entry, link))
                or any(re.search(r"\bSEQ_1\b", v.get("condition", ""))
                       for v in raw["hooks"]["IsAcceptEvent"]["steps"])):
            return None
    h, scenes = raw["scenes"][n], [n]
    if reason == "scene-branch":
        # 8 ends with Mablu making tea. The quest journal records the trial
        # before 10. The only intervening film has a parameter, never a choice
        # of clip or return value. Its acknowledgement precedes the landing.
        scenes.append(n + 1)
        st._script(ctx, scenes)
        film, = (v for v in raw["scenes"][n + 1]["steps"] if v["kind"] == "cutscene")
        journal, = (v for v in ctx["story"]["text"]["journal"] if v["key"] == "SEQ_02")
        if (after != n + 2 or film["cutsceneIds"] != [3284] or film.get("condition")
                or raw["defines"]["QST_KINGMA111"]["value"] != 70406
                or journal["text"] != next_step["journalText"] or not journal["text"]
                or any([(v["instruction"], v["cutsceneId"]) for v in src["cutscenes"]]
                       != [("CUT_SCENE_01", 3284)] for src in (ctx["story"], ctx["definition"]))):
            return None
    else:
        # The second speaker, when present, must be a bound ambient listener.
        if not _menu(ctx, h, reason) or any(not guard_line(ctx, n, op, prefix="LOC_BIND_ACTOR")
                for op in h["steps"] if op["kind"] == "talk" and op["actor"] != "target"):
            return None
    site = validate_site(ctx, "npc", *target, scenes)
    if site["clips"] != scenes[1:] or site["fade"] is not (len(scenes) == 1):
        return None
    if pop:
        # The flight conversation has an unconditional closing fade. In both
        # journeys the next physical interaction stays on its own sequence.
        move = landing(ctx, other[2])
        if (move["pop"] != pop or math.dist(move["position"], other[3]) > 6
                or (target[2] == other[2] and math.dist(move["position"], target[3]) <= 6)):
            return None
        site["move"] = move
    elif (target[2] != other[2] or any(v[key] for v in (ctx["definition"]["zone"], ctx["story"]["content"])
                                     for key in ("territoryParams", "popRanges"))):
        return None
    return site


def bind_report_intro(ctx, stages):
    """Keep the meeting on 7 and the original reward decision on 8 together."""
    import msq_steps as st
    from msq_sites import make_offer, make_report

    try:
        if ctx["id"] != 68504:
            return None
        steps = ctx["definition"]["steps"]
        report = make_report(ctx)
        expected = [make_offer(ctx), resolve(ctx, steps[1], 2, "scene-choice"),
                    st._compile(ctx, steps[2], 3), st._compile(ctx, steps[3], 255), report]
        if (not all(s and not s["block"] for s in expected) or stages != expected
                or [s["sites"][0]["scenes"] for s in stages] != [[0, 1], [2], [3], [5], [8]]):
            return None
        raw, d = ctx["raw"], ctx["dispatch"]
        entry, = (v for v in d["interactions"] if v["sequence"] == 255)
        listener, = st._objective_listeners(ctx, 255, entry)
        target = st._target(ctx, steps[-1], "npc")
        st._script(ctx, [7])
        # The standing position loaded by 8 is the exact receiver instance.
        # Its other local positions stage the seated conversation in 144.
        if (target[:3] != (1024043, 7074652, 144)
                or raw["defines"]["LOC_LEVEL_STAND_NANA"]["value"] != target[1]
                or entry["headScene"] != 8 or entry["confidence"] != "structure"
                or entry["actor"]["id"] != target[0] or not entry["completesStep"]
                or not all(st._hw_speaks(raw, raw["scenes"][n], listener["name"]) for n in (7, 8))
                or report["sites"] != [validate_site(ctx, "npc", *target, [8])]):
            return None
        site = validate_site(ctx, "npc", *target, [7, 8])
        return [*stages[:-1], dict(report, sites=[dict(site, rewardScene=8)])]
    except _ERRORS:
        return None


def _search_movie(ctx, step, entry, target, n):
    """A type-51 journal hint locates a real NPC. Entering it grants no credit."""
    import msq_steps as st
    from msq_area_evidence import _check
    from msq_search_contact import _unconditional

    raw = ctx["raw"]
    todo, = (v for v in ctx["story"]["objectives"]["todos"] if v["completesSeq"] == step["seq"])
    area, = step["areaRows"]
    local, = step["todos"]
    hint, = todo["levelDetails"]
    lead, = todo["targets"]
    npc, = step["targetEnpc"]
    listener, = st._objective_listeners(ctx, step["seq"], entry, area=True)
    counter, = step["counters"]
    _unconditional(ctx, step, entry)
    for name, args in (("GetTodoArgs", [{"expr": "p1:GetQuestUI8AL(p0:GetQuestId())"}, 0]),
                       ("IsTodoChecked", [True])):
        call, = (a for a in raw["hooks"][name]["steps"] if a.get("condition") == "not (p2 == 0) and p2 == 1")
        _check(call["method"] == "return" and call["args"] == args)
    _check(lead["id"] == listener["id"] == target[0] and lead["kind"] == listener["kind"] == "ENpcResident"
           and lead["role"] == npc["role"] == "area-target" and not todo["standingBy"]
           and lead["name"] == listener["name"] == npc["name"] == entry["actor"]["name"]
           and local["index"] == todo["index"] == area["todoIndex"] == npc["todoIndex"] == 1
           and type(local["qty"]) is type(todo["qty"]) is int and local["qty"] == todo["qty"] == 1
           and todo["countableNum"] == 255 and counter["max"] == 0
           and todo["levels"] == [8912372] and hint["levelId"] == area["levelRow"] == 8912372
           and hint["levelType"] == area["levelType"] == 51 and hint["object"] == 0
           and hint["territoryId"] == area["territoryId"] == target[2]
           and hint["position"] == area["position"] and hint["radius"] == area["radius"] == 507
           and math.dist(target[3], hint["position"]) <= hint["radius"])
    calls = raw["scenes"][n]["steps"]
    # Both films are in one native scene. Only its final reply acknowledges
    # the complete pair. The music continues until the transfer to the report.
    films = [(a["args"][0]["define"], a["cutsceneIds"][0]) for a in calls if a["kind"] == "cutscene"]
    _check(films == [("CUT_SCENE_N_01", 2602), ("CUT_SCENE_N_02", 2603)]
           and not any(v.get("condition") for v in calls)
           and [v["method"] for v in calls if v["method"] in ("PlayCutScene", "ContinueEventBGMUntilWarp")]
           == ["PlayCutScene", "PlayCutScene", "ContinueEventBGMUntilWarp"]
           and entry["scenes"][0]["cutscenes"] == [dict(define=k, id=i) for k, i in films]
           and all([(v["instruction"], v["cutsceneId"]) for v in s["cutscenes"]] == films
                   for s in (ctx["story"], ctx["definition"])))


def _boarding(ctx, step, n, *, initial):
    """No cancels the first interaction. Reboarding returns a Boolean instead."""
    from msq_area_evidence import _check

    calls = ctx["raw"]["scenes"][n]["steps"]
    question, = (a for a in calls if a["method"] == "YesNo")
    result = question["id"]
    yes = f"ret#{result} == true"
    _check(not question.get("condition") and question["text"].strip()
           and [(a["method"], a["condition"]) for a in calls if a.get("condition")] ==
           [(m, yes) for m in ("FadeOut", "WaitForFade", "Skip")] +
           ([("CancelEventScene", f"not ({yes})")] if initial else [])
           and [a["args"] for a in calls if a["method"] == "return"] ==
           ([[]] if initial else [[{"result": result}], []]))
    if initial:
        # Four participants turn, but only two of them have spoken lines.
        present = [a for a in step["interactions"] if not a["completesStep"]]
        binds = [a for a in calls if a["method"] == "BindCharacter"]
        _check(len(binds) == len(present) == 4)
        for bind, actor in zip(binds, present):
            point, = (p for v in ctx["story"]["scriptActors"] if v["id"] == actor["actorId"]
                      for p in v["placementCandidates"])
            _check(point["levelType"] == 8 and point["territoryId"] == 957 and point["object"] == actor["actorId"]
                   and point["levelId"] == ctx["raw"]["defines"][bind["args"][0]["define"]]["value"])
            validate_site(ctx, "npc", actor["actorId"], point["levelId"], 957, point["position"], [n])
        _check(all(guard_line(ctx, n, op, prefix="BIND_ACTOR") for op in calls
                   if op["kind"] == "talk" and op["actor"] != "target"))


def _trip(ctx, step, following, spec):
    import msq_steps as st
    from msq_area_evidence import _check, _one
    from msq_landing import landing
    from msq_multi import _npc_location
    from msq_sites import make_report

    reason, source, dest, pop, digest = spec
    seq, raw, d = step["seq"], ctx["raw"], ctx["dispatch"]
    area = reason == "special-objective"
    other = ctx["definition"]["steps"][seq+1]
    n, after = source[-1], dest[-1]
    entry = _one(a for a in d["interactions"] if a["sequence"] == seq and a["actor"]["id"] == source[0])
    link = _one(a for a in step["interactions"] if a["actorId"] == source[0])
    cross = d["e28"]["crossCheck"]
    scene, = entry["scenes"]
    _check(_review_route(ctx, digest) and cross["readable"] and cross["orderConsistent"]
           and not cross["violations"] and not cross.get("conflicts") and not d["noScene"]
           and not d.get("override") and not d.get("previousBuildDisagreements")
           and step["type"] == "talk" and not step["targetEobj"] and bool(step["areaRows"]) == area
           and entry["confidence"] == "order-exact" and link["pinned"] and entry["alignCost"] == 0
           and scene["role"] == ("cutscene" if area else "talk") and scene["isCutscene"] is area
           and not any(scene[k] for k in ("offer", "accepted", "reward", "completed"))
           and all(v["completesStep"] is (not area) and v["hasCutscene"] is area
                   and v["needsFadeOrZoneMove"] is (not area)
                   and v["nextSequenceOnComplete"] == (None if area else following) for v in (entry, link))
           and st._witness(ctx, step, "npc", source[0], following, area=area) == [n])
    current, = step["targetEnpc"]
    target = ((current["enpcBaseId"], current["levelRow"], current["territoryId"], current["position"])
              if area else st._target(ctx, step, "npc"))
    nxt = st._target(ctx, other, "npc")
    _check(target[:3] == source[:3] and nxt[:3] == dest[:3] and target[2] != nxt[2])
    for contact, place in ((step, target), (other, nxt)):
        actor, _, zone, _ = place
        npc, = contact["targetEnpc"]
        table = json.loads(st._zone_file(ctx, zone)[0].read_bytes())
        row = _one(v for v in table["npcs"] if v["enpcBaseId"] == actor)
        _check(table["territory"] == zone and row["layer"].lower() == "qst_" + raw["nativeId"].split("_")[0].lower()
               and contact["journalText"] and [v["text"] for v in ctx["story"]["text"]["journal"]
                   if v["key"] == contact["journalKey"]] == [contact["journalText"]])
        _npc_location(ctx, npc, row, zone, row["layer"])
    if area:
        _search_movie(ctx, step, entry, target, n)
        _check(other["type"] == "report" and after == n + 1
               and make_report(ctx)["sites"] == [validate_site(ctx, "npc", *nxt, [after])])
    else:
        listeners = st._objective_listeners(ctx, seq, entry)
        names = [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq]
        st._verify_hook(raw, seq, names)
        st.msq_single_contact._announce(raw, seq, names)
        _check(names == [v["actorDefine"] for v in step["interactions"]]
               and [raw["defines"][k]["value"] for k in names] == [v["id"] for v in listeners]
               and st._witness(ctx, other, "npc", nxt[0], 255) == [after])
        _boarding(ctx, step, n, initial=True)
    site = validate_site(ctx, "npc", *target, [n])
    site["move"] = landing(ctx, nxt[2])
    _check(site["clips"] == ([n] if area else []) and site["fade"] is (not area)
           and site["move"]["pop"] == pop and site["move"]["territory"] == nxt[2])
    if not area:
        site["prompt"] = "normal"
    return dict(seq=seq, op="talk", sites=[site], block="")


def bind_return(ctx, stages):
    """Reboarding at the original quay never spends a later objective or its reward."""
    import msq_steps as st
    from msq_sites import make_offer, make_report

    try:
        if ctx["id"] != 70070 or len(stages) != 4:
            return None
        steps, raw, d = ctx["definition"]["steps"], ctx["raw"], ctx["dispatch"]
        start = resolve(ctx, steps[1], 2, "scene-choice")
        if (not start or any(v["block"] for v in stages)
                or stages != [make_offer(ctx), start, st._compile(ctx, steps[2], 255), make_report(ctx)]
                or [v["sites"][0]["scenes"] for v in stages] != [[0, 1], [5], [10], [16]]
                or raw["scenes"][14]["steps"] != raw["scenes"][21]["steps"]):
            return None
        target = st._target(ctx, steps[1], "npc")
        source = start["sites"][0]
        result = stages[:2]
        for step, stage, scene in zip(steps[2:], stages[2:], (14, 21), strict=True):
            seq = step["seq"]
            site, = stage["sites"]
            todo, = (v for v in ctx["story"]["objectives"]["todos"] if v["completesSeq"] == seq)
            helper, = todo["standingBy"]
            group, = (v for v in ctx["story"]["objectives"]["sequences"] if v["seq"] == seq)
            present, = (v for v in group["listeners"] if v["role"] == "present-indexed")
            entry, = (v for v in d["interactions"] if v["sequence"] == seq and v["headScene"] == scene)
            link, = (v for v in step["interactions"] if v["headScene"] == scene)
            actor = entry["actor"]
            returned, = entry["scenes"]
            if (not (helper["id"] == present["id"] == actor["id"] == target[0])
                    or present["todoIndex"] != todo["index"] or helper["role"] != "present-indexed"
                    or actor["condition"] != [0, 0] or actor["define"] != "ACTOR4"
                    or not link["pinned"] or site["territory"] != source["move"]["territory"]
                    or returned["role"] != "talk" or returned["returns"] != [
                        {"cond": None, "args": '[{"result": 5}]'}, {"cond": None, "args": "[]"}]
                    or site["clips"] != site["scenes"] or entry["confidence"] != "order-exact"
                    or any(v["trigger"] != "talk" or v["completesStep"] or not v["needsFadeOrZoneMove"]
                           or v["nextSequenceOnComplete"] is not None or v["hasCutscene"]
                           or v["tradeItems"] or v["handsOverItems"] or v["startsQuestBattle"]
                           or v["playPlan"] != [dict(scene=scene, playAfter=None, when=None)]
                           for v in (link, entry))):
                return None
            _boarding(ctx, step, scene, initial=False)
            contact = validate_site(ctx, "npc", *target, [scene])
            result.append(dict(stage, departure=dict(contact, move=source["move"])))
        return result
    except _ERRORS:
        return None


def resolve(ctx, step, following, reason):
    """Recover a whole original scene only at a verified single interior gap."""
    import msq_steps as st

    try:
        seq, raw, dispatch = step["seq"], ctx["raw"], ctx["dispatch"]
        first = ctx["id"] in _FIRST and seq == 1
        trip = _TRIPS.get((ctx["id"], seq))
        if trip:
            why, source, _, _, _ = trip
            nxt, n = (255 if why == "special-objective" else 2), source[-1]
        elif first:
            why, source, _, _, _ = _FIRST[ctx["id"]]
            nxt, n = 2, source[-1]
        else:
            why, nxt, n, digest = _REVIEW[ctx["id"], seq]
        steps = ctx["definition"]["steps"]
        typ = step["type"]
        if (why != reason or type(seq) is not int or type(following) is not int
                or not (ctx["id"] == ctx["story"]["id"] == ctx["definition"]["questId"]
                        == raw["questId"] == dispatch["questId"])
                or not (ctx["story"]["nativeId"] == ctx["definition"]["nativeId"]
                        == raw["nativeId"] == dispatch["nativeId"])
                or nxt != following or steps[seq] is not step or
                steps[seq + 1]["seq"] != nxt or typ not in ("talk", "interact-eobj")
                or step["kinds"] != [typ] or step["alsoTypes"] or any(step.get(k) for k in (
                    "kills", "followAreas", "attunes", "emotes", "eventActionId",
                    "eventActions", "actionIds", "emoteIds", "tradeItems", "questBattleId",
                    "eventItem", "dutyClearCfcId", "standingBy", "special"))):
            return None
        st._qualification(ctx, seq)
        if trip:
            return _trip(ctx, step, following, trip)
        if step.get("areaRows"):
            return None
        kind = "npc" if typ == "talk" else "eobj"
        target = st._target(ctx, step, kind)
        if st._witness(ctx, step, kind, target[0], following) != [n]:
            return None
        entry, = (v for v in dispatch["interactions"] if v["sequence"] == seq and v["completesStep"])
        link, = (v for v in step["interactions"] if v["completesStep"])
        cross = dispatch["e28"]["crossCheck"]
        listeners = st._objective_listeners(ctx, seq, entry)
        names = [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq]
        if (not (listeners[0]["name"] == link["actorName"] == entry["actor"]["name"]
                     == raw["defines"][entry["actor"]["define"]]["name"])
                or not cross["readable"] or not cross["orderConsistent"] or cross["violations"]
                or cross.get("conflicts") or dispatch.get("override") or dispatch.get("previousBuildDisagreements")
                or any(v["hasCutscene"] for v in (entry, link))
                or any(entry["scenes"][0][k] for k in ("offer", "accepted", "reward", "completed"))):
            return None
        if first:
            site = _first_site(ctx, step, target, entry, link, names, listeners)
            return dict(seq=seq, op="talk", sites=[site], block="") if site else None
        if (not names or names[0] != entry["actor"]["define"]
                or [raw["defines"][k]["value"] for k in names] != [v["id"] for v in listeners]
                or any(v["needsFadeOrZoneMove"] for v in (entry, link))):
            return None
        st._verify_hook(raw, seq, names)
        handler, = (v for v in raw["scenes"] if v["scene"] == n)
        data = json.dumps(handler["steps"], sort_keys=True, ensure_ascii=False,
                          separators=(",", ":"), allow_nan=False)
        if (handler["handler"] != f"OnScene{n:05d}" or
                hashlib.sha256(data.encode("utf-8")).hexdigest() != digest or
                not _menu(ctx, handler, reason)):
            return None
        site = validate_site(ctx, kind, *target, [n])
        if site["clips"] or not site["fade"]:
            return None
        return dict(seq=seq, op="talk" if kind == "npc" else "interact", sites=[site], block="")
    except _ERRORS:
        return None
