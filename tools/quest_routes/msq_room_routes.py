"""Reviewed MSQ handoffs in rooms and at their entrances.

The generated speaker alignment can attach a prompt to a present-only actor.
Check the exact TC sources, adjacent lines, scene outcomes and both landing
markers together. No single part of either repair is useful on its own.
"""
import math

import msq_batch as batch
import msq_landing as land
import msq_sites as sites
from msq_area_evidence import _check, _one


# Digest of raw script, Quest/text, XDEF and generated dispatch, in that order.
_SOURCES = {
    67177: ("hw-2", "site-report-plan", "f05334d532c7b25c55b9fd83420ce27cbb4812b5e31f89083b7f5b5d41b8985b"),
    67777: ("hw-4", "wait-at-location", "617ea1055023691ae4a5578463c57b07046484889f7c1d55e22ca153cecf5fe3"),
    67887: ("hw-4", "wait-at-location", "2a12e6e1107a3c236e13e931432050aebe5a7b17d0dcc5122f51ceb8b9e07d8d"),
    70134: ("ew-4", "scene-movement", "29050d0627b13bbf941356f1216940889518f6651f24ce77f69205b59f2bdd10"),
}
# First point belongs to the objective. Second is the exit to the next issuer.
_POINTS = {
    67177: ((428, 5821838, "QST_WARP_01", (-0.007, 0.014, 7.578), 3.14159265),
            (418, 5861401, "QST_HeaVna601", (111.5, 24.386, -9.5), -0.15707964)),
    67887: ((351, 6526732, "QST_HeaVnf101", (-0.001, 0.0, 4.611), 0.0),
            (418, 6728836, "QST_HeaVnf101", (125.51, 24.459, -2.692), 2.69095946)),
    70134: ((963, 9441908, "QST_AktKmi107", (-353.936, 55.0, -58.626), 2.3645318),
            (1078, 9332328, "QST_AktKmi107", (-0.111, 0.004, 2.662), -3.11684963)),
}
_NEXT = {
    67177: (67178, "HeaVna501_01642", 1013384, 5877112, [112.307, 24.39, -4.455]),
    67887: (67888, "HeaVnf102_02352", 1016008, 6080790, [125.933, 24.43, -5.539]),
    70134: (70135, "AktKmi108_04599", 1043848, 9332415, [-1.549, 0.008, -1.818]),
}


def _moves(ctx):
    q = ctx["id"]
    points = land.review_pops(ctx)  # Level, XDEF and the actual planevent markers.
    _check(tuple(r["pin"] for r in points.values()) == _POINTS[q])
    moves = [dict(territory=z, pop=p, position=list(pos), yaw=yaw)
             for z, p, _, pos, yaw in _POINTS[q]]
    following, native, actor, layout, pos = _NEXT[q]
    filename = f"{following}.json"
    story = batch.read(ctx["root"], batch.STORY / "msq/quests" / filename)
    definition = batch.read(ctx["root"], batch.QUESTS / ("e28-xdef-" + ctx["lane"]) / filename)
    issuer, place = definition["issuer"], story["issuer"]["placement"]
    _check(story["id"] == definition["questId"] == following
           and story["nativeId"] == definition["nativeId"] == native
           and [p["id"] for p in story["requirements"]["previousQuests"]]
           == definition["requirements"]["previous"] == [q]
           and story["issuer"]["kind"] == "ENpcResident" and place["levelType"] == 8
           and story["issuer"]["id"] == place["object"] == issuer["enpcBaseId"] == actor
           and place["levelId"] == issuer["levelRow"] == layout
           and place["territoryId"] == issuer["territoryId"] == moves[1]["territory"]
           and place["position"] == issuer["position"] == pos
           and math.dist(moves[1]["position"], pos) <= 6)
    return moves


def _line(ctx, calls, key, phrase, method="Talk"):
    column = "system" if method == "YesNo" else "dialogue"
    line = _one(v for v in ctx["story"]["text"][column] if v["key"] == key)
    ref = "TEXT_" + ctx["story"]["nativeId"].upper() + "_" + key
    _check(phrase in line["text"] and
           sum(c["method"] == method and {"define": ref} in c["args"] for c in calls) == 1)


def _prompt(ctx, calls, key, phrase):
    # Yes falls through with zero Lua arguments. No cancels the event locally.
    _line(ctx, calls, key, phrase, "YesNo")
    ask = _one(c for c in calls if c["method"] == "YesNo")
    cancel = _one(c for c in calls if c["method"] == "CancelEventScene")
    yes = f"ret#{ask['id']} == true"
    _check(not ask.get("condition") and cancel["condition"] == f"not ({yes})"
           and [c["method"] for c in calls if c.get("condition") == yes] ==
           ["FadeOut", "WaitForFade", "Skip"]
           and [c["args"] for c in calls if c["method"] == "return"] == [[]])


def _movie(ctx, calls, clip):
    play = _one(c for c in calls if c["method"] == "PlayCutScene")
    key = play["args"][0]["define"]
    ref = ctx["raw"]["defines"][key]
    _check(ref["kind"] == "Cutscene" and ref["value"] == clip and play["cutsceneIds"] == [clip]
           and play["cutsceneFiles"] == [f"data/story/cutscenes/{clip}.json"]
           and all([(v["cutsceneId"], v["path"]) for v in src["cutscenes"] if v["instruction"] == key]
                   == [(clip, "cut/" + ref["cutscene"] + ".cutb")]
                   for src in (ctx["story"], ctx["definition"])))


def _wait(ctx, calls, target, report, entry, exit_move):
    # Yda takes the player to the Rising Stones. The 255 listeners there are
    # Yda and Papalymo. Lucia's conversation starts later in the Foundation.
    story = ctx["story"]
    _check(target[:3] == (2007563, 6584852, 156)
           and ctx["raw"]["defines"]["EVENTACTION0"]["value"] == 12
           and [p["value"] for p in story["questParams"] if p["instruction"] == "EVENTACTION0"] == [12]
           and story["scriptEventObjects"][0]["id"] == target[0]
           and (report["actor"], report["instance"], report["territory"], report["scenes"])
           == (1013167, 5860710, 418, [7]))
    _line(ctx, calls[3], "YDA_000_016", "石之家")
    _movie(ctx, calls[4], 1297)
    _line(ctx, calls[6], "LUCIA_000_021", "艾默里克")
    _line(ctx, calls[7], "AYMERIC_000_022", "好久不見")
    report_group = _one(v for v in story["objectives"]["sequences"] if v["seq"] == 255)
    for actor, layout in ((1018037, 6526730), (1018038, 6526731)):
        npc = _one(v for v in story["scriptActors"] if v["id"] == actor)
        place = _one(npc["placementCandidates"])
        _check(place["territoryId"] == entry["territory"] and place["levelId"] == layout
               and _one(v for v in report_group["listeners"] if v["id"] == actor)["role"] == "present")
    wait = sites.validate_site(ctx, "eobj", *target, [3, 4])
    finish = sites.validate_site(ctx, "npc", report["actor"], report["instance"],
                                 report["territory"], report["position"], [6, 7])
    _check(wait["fade"] and wait["clips"] == [4] and finish["fade"] and not finish["clips"])
    return ("wait", dict(wait, eventAction=12, move=entry),
            dict(finish, rewardScene=7, move=exit_move))


def _return(ctx, calls, target, report, entry, exit_move):
    # 1043845 is the present-only Varshahn near the voidsent (line 110).
    # The departure exchange 220/221/222 belongs to the next talk target.
    # The second question is asked by the Meghaduta attendant, never by
    # the two incidental actors to which the alignment assigned 17 and 18.
    _check(target[:3] == (1043846, 9331758, 1077)
           and (report["actor"], report["instance"], report["territory"], report["scenes"])
           == (1043847, 9332113, 963, [19]) and entry["territory"] == report["territory"])
    _line(ctx, calls[9], "VARSHAHN_000_110", "妖異")
    _line(ctx, calls[10], "VARSHAHN_000_220", "返回原初世界")
    _prompt(ctx, calls[10], "SYSTEM_000_221", "返回原初世界")
    _line(ctx, calls[11], "VARSHAHN_000_222", "返回原初世界")
    _movie(ctx, calls[12], 2900)
    _line(ctx, calls[17], "MEGHADUTAEMPLOYEE_000_400", "請隨我來")
    _prompt(ctx, calls[17], "SYSTEM_000_401", "雲使宮客房")
    _movie(ctx, calls[18], 2901)
    talk = sites.validate_site(ctx, "npc", *target, [10, 11, 12])
    finish = sites.validate_site(ctx, "npc", report["actor"], report["instance"],
                                 report["territory"], report["position"], [17, 18, 19])
    _check(talk["fade"] and talk["clips"] == [12] and finish["fade"] and finish["clips"] == [18])
    return ("talk", dict(talk, prompt="normal", move=entry),
            dict(finish, prompt="normal", rewardScene=19, move=exit_move))


def _reception(ctx, source):
    """67777 has no per-actor hooks until FINISH. Only one ToDo and one scene
    remain between the empty handler and Alphinaud's conversation in the room.
    """
    import msq_steps as st

    story, raw = ctx["story"], ctx["raw"]
    calls = sites._script(ctx)
    step = ctx["definition"]["steps"][1]
    st._qualification(ctx, 1)
    target = st._target(ctx, step, "eobj")
    listener = _one(_one(v for v in story["objectives"]["sequences"] if v["seq"] == 1)["listeners"])
    binding = _one(step["interactions"])
    _check(target[:3] == (2006864, 6188047, 395)
           and listener["role"] == "target" and listener["todoIndex"] == 0
           and listener["id"] == _one(story["scriptEventObjects"])["id"] == target[0]
           and _one(step["todos"][0]["textMacros"])["id"] == target[0]
           and binding["actorId"] == target[0] and binding["trigger"] == "interact-eobj"
           and binding["scenes"] == [3] and not binding["pinned"]
           and [v["method"] for v in calls[2]] == ["return"]
           and [v["method"] for v in calls[3]] == ["BeginCutScene", "PlayCutScene", "EndCutScene", "return"]
           and not calls[3][-1]["args"] and not story["content"]["popRanges"])
    for key, value in (("EOBJECT0", target[0]), ("EVENT_ACTION_WAITING2_MIDDLE", 12)):
        _check(raw["defines"][key]["value"] == value
               and [p["value"] for p in story["questParams"] if p["instruction"] == key] == [value])
    _line(ctx, calls[1], "ALPHINAUD_000_003", "巨龍首營地的接待室")
    _line(ctx, calls[4], "ALPHINAUD_000_012", "回伯爵府")
    _movie(ctx, calls[3], 1154)
    site = sites.validate_site(ctx, "eobj", *target, [3])
    after, report = (_one(v["sites"]) for v in source[2:])
    _check(site["clips"] == [3] and not site["fade"] and after["scenes"] == [4]
           and (after["actor"], after["territory"], after["instance"]) == (1016591, 395, 6185332)
           and report["scenes"] == [5, 6] and report["clips"] == [6]
           and [v["cutsceneIds"] for v in calls[6] if v["method"] == "PlayCutScene"] == [[1155], [1156], [1198]])
    return [source[0], dict(seq=1, op="wait", block="", sites=[dict(site, eventAction=12)]), *source[2:]]


def _audience(ctx, source):
    """The gate returns a boolean. The later three-way answer stays in scene 4."""
    raw, story = ctx["raw"], ctx["story"]
    calls = sites._script(ctx)
    entry, exit_move = _moves(ctx)
    _check(raw["defines"]["TERRITORYTYPE0"]["value"] == 428
           and raw["defines"]["ACTOR2"]["value"] == story["target"]["id"] == 1013183
           and raw["defines"]["ACTOR6"]["value"] == 1011223
           and [(x["id"], x["role"]) for x in story["objectives"]["sequences"][-1]["listeners"]
                if x["role"] != "present"] == [(1013183, "target"), (1011223, "present-indexed")])
    _line(ctx, calls[9], "TEMPLEKIGHTGATE_000_070", "艾默里克總騎士長")
    question = _one(v for v in calls[9] if v["method"] == "YesNo")
    _check(question["texts"] == ["要前往神殿騎士團總騎士長室嗎？", "是", "否"]
           and question["args"][-1] == {"define": "DEFAULT_NO"}
           and [v["args"] for v in calls[9] if v["method"] == "return"] == [[{"result": question["id"]}], []])
    # All four movies occur in a single native handler, with a single scene acknowledgement.
    movies = [v for v in calls[3] if v["method"] == "PlayCutScene"]
    _check([v["cutsceneIds"] for v in movies] == [[858], [859], [861], [862]])
    for movie in movies:
        key = movie["args"][0]["define"]
        ref = raw["defines"][key]
        _check(not movie.get("condition") and movie["cutsceneIds"] == [ref["value"]]
               and any(x["define"] == key and x["cutsceneId"] == ref["value"]
                       and x["path"] == "cut/" + ref["cutscene"] + ".cutb" for x in ctx["definition"]["cutscenes"]))
    menu = _one(v for v in calls[4] if v["method"] == "Menu")
    answers = [v for v in calls[4] if v["method"] == "Talk" and v.get("condition")]
    _check(menu["id"] == 47 and menu["texts"] == ["如何作答？", "追擊教皇托爾丹七世", "為奧爾什方報仇", "不回答"]
           and len(answers) == 3 and all(v["condition"].endswith(f"UI_SELECT_CANCEL ? 3 : ret#47) == {i}")
                                          for i, v in enumerate(answers, 1))
           and not any(v["method"] == "CancelEventScene" for v in calls[4])
           and [v["args"] for v in calls[4] if v["method"] == "return"] == [[]]
           and _one(v for v in calls[5] if v["method"] == "QuestReward")["id"] == 2
           and _one(v for v in calls[5] if v["method"] == "QuestCompleted")["condition"] == "ret#2")
    gate = sites.validate_site(ctx, "npc", 1011223, 5820725, 418, [114.596, 24.413, -11.034], [9])
    visit = sites.validate_site(ctx, "npc", 1013183, 5861241, 428, [0.0, 0.02, -6.29], [3, 4, 5])
    _check(not gate["fade"] and not gate["clips"] and visit["fade"] and visit["clips"] == [3])
    return [source[0], dict(seq=255, op="complete", block="", departure=dict(gate, move=entry),
                            sites=[dict(visit, rewardScene=5, move=exit_move)])]


def _review(ctx, stages):
    import msq_steps as st

    q = ctx["id"]
    lane, reason, stamp = _SOURCES[q]
    _check(ctx["lane"] == lane and ctx["root"] == batch.ROOT
           and land._digest([ctx[k] for k in ("raw", "story", "definition", "dispatch")]) == stamp)
    source = [sites.make_offer(ctx), *st.make_steps(ctx), sites.make_report(ctx)]
    if q in (67177, 67777):
        seq = 255 if q == 67177 else 1
        _check(stages == source and [s for s in source if s["block"]] == [batch.blocked(seq, reason)])
        result = _audience(ctx, source) if q == 67177 else _reception(ctx, source)
        _check(not batch.unbound_content(ctx, result))
        return result
    seq = 1 if q == 67887 else 2
    _check(stages == source and source[-2] == batch.blocked(seq, reason)
           and all(not s["block"] for s in source if s["seq"] != seq))
    step = ctx["definition"]["steps"][-2]
    st._qualification(ctx, seq)
    target = st._target(ctx, step, "eobj" if q == 67887 else "npc")
    group = [v for v in ctx["dispatch"]["interactions"] if v["sequence"] == seq]
    st._verify_hook(ctx["raw"], seq, [v["actor"]["define"] for v in group])
    listeners = st._objective_listeners(ctx, seq, group[0])
    _check([v["id"] for v in listeners if v["role"] != "present"] == [target[0]])
    report = _one(source[-1]["sites"])
    bind_pair = _wait if q == 67887 else _return
    op, visit, finish = bind_pair(ctx, sites._script(ctx), target, report, *_moves(ctx))
    result = [*source[:-2], dict(seq=seq, op=op, sites=[visit], block=""),
              dict(seq=255, op="complete", sites=[finish], block="")]
    _check(not batch.unbound_content(ctx, result)
           and [n for stage in result for site in stage["sites"] for n in site["clips"]]
           == sorted(batch.movie_scenes(ctx)))
    return result


def bind(ctx, stages):
    """Return a complete, independently verified route, or leave the original untouched."""
    try:
        if type(ctx["id"]) is int and ctx["id"] in _SOURCES:
            return _review(ctx, stages)
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, OSError, OverflowError):
        return None
    return None
