"""Reviewed dialogue / movie pairs. Keep both handlers and move only after the film."""
import json
import math

import msq_landing
from msq_loose_film import bind_remaining
from msq_area_evidence import _check, _npc, _one
from msq_single_contact import _announce
from msq_sites import _zone_file, make_offer, make_report, validate_site


# Original route before the repair, including the accept menu in 70906 and
# the post-reward film in 70786. Pin decoded handlers and hooks as one unit.
_ROUTES = {
    70901: (4, [[0, 1], [7], [14], [24], [], [44]],
            "cbab205300bdf109eef19fa1a5d70848c242dc70ae89a9a82e347c463f46d6d6"),
    70906: (2, [[0, 1, 2], [8], [], [22]],
            "2806e6675b506e87bc4b67c192d049d9381e3c62c185e5eebd6178d46fdd559a"),
    70786: (1, [[0, 1], [], [11], [19], [25], [32, 33]],
            "1af92cb0ea176ed4b7e5b48f53a34cc36bba829d6b483f7fb971c9084dc7decb"),
}
# Objective actor / Level / territory, movie handler, film, next Level, landing zone.
_PAIRS = {
    (70901, 4): ((2014835, 11859434, 1186), 35, 3674, 11859495, 1186),
    (70906, 2): ((1054565, 11860546, 1186), 16, 3682, 11860609, 1186),
    (70786, 1): ((1052521, 11174910, 1207), 4, 3531, 11041785, None),
    (70786, 4): ((1052272, 11041800, 1186), 26, 3532, 11041782, 1207),
}


def _listeners(ctx, seq, entry):
    from msq_steps import _objective_listeners, _verify_hook
    raw, d = ctx["raw"], ctx["dispatch"]
    cross = d["e28"]["crossCheck"]
    names = [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq]
    rows = _objective_listeners(ctx, seq, entry)
    _verify_hook(raw, seq, names)
    _announce(raw, seq, names)
    _check(len(rows) == len(names) == len(set(names)) == len({v["id"] for v in rows}))
    for row, key in zip(rows, names):
        ref = raw["defines"][key]
        _check(ref["value"] == row["id"] and ref["kind"] == row["kind"]
               and (ref.get("name") or "") == row["name"])
    missing = [v["actor"] for v in d["noScene"] if v["sequence"] == seq]
    omitted = {70901: ["ACTOR3"], 70906: ["ACTOR15"]}.get(ctx["id"], [])
    _check([v["define"] for v in missing] == omitted and names[0] not in omitted
           and all(v["id"] == raw["defines"][v["define"]]["value"] for v in missing))
    group = [v for v in d["interactions"] if v["sequence"] == seq]
    links = ctx["definition"]["steps"][seq]["interactions"]
    _check(group[0] is entry and [v["actorDefine"] for v in links] == [k for k in names if k not in omitted])
    for item, link in zip(group, links, strict=True):
        actor = item["actor"]
        i = names.index(link["actorDefine"])
        _check(actor["define"] == names[i] and actor["id"] == link["actorId"] == rows[i]["id"]
               and actor["name"] == link["actorName"] == rows[i]["name"]
               and actor["condition"] == [0, 0] and actor["listenerRow"] == entry["actor"]["listenerRow"] + i
               and link["scenes"] == [item["headScene"]] and link["playPlan"] == item["playPlan"]
               and all(v["completesStep"] is (i == 0) and not v.get("isAcceptConflict")
                       and not v.get("needsFadeOrZoneMove") for v in (item, link)))
    return group


def _search(ctx):
    """Three EObjs, three matching LookAt/SystemTalk starts, then the only movie.

    The inferred dispatch assigned 34 to an ambient NPC despite its explicit
    system-only mismatch. His repeated voice is at 22, 32 and 43 instead.
    """
    from msq_steps import _target
    raw, d, steps = ctx["raw"], ctx["dispatch"], ctx["definition"]["steps"]
    for seq, scene, instance in ((2, 14, 11859426), (3, 24, 11859433), (4, 34, 11859434)):
        oid = 2014831 + seq
        obj = steps[seq]
        prompt = raw["scenes"][scene]["steps"][1]
        _check(_target(ctx, obj, "eobj")[:3] == (oid, instance, 1186)
               and _one(_one(obj["todos"])["textMacros"])["id"] == oid
               and raw["scenes"][scene-1]["steps"] == [dict(kind="return", method="return", args=[], i=0)]
               and prompt["textKey"] == f"TEXT_KINGMI102_05365_SYSTEM_000_{60 + 10*seq:03d}"
               and prompt["method"] == "SystemTalk")
    _check([h["scene"] for h in raw["scenes"] if any(
           v.get("speakerKey") == "OBLIVIONM05365" and v.get("actor") == "target"
           for v in h["steps"])] == [22, 32, 43])
    old = _one(v for v in d["interactions"] if any(s["scene"] == 34 for s in v["scenes"]))
    link = _one(v for step in steps for v in step["interactions"] if 34 in v["scenes"])
    before = _one(v["listeners"] for v in ctx["story"]["objectives"]["sequences"] if v["seq"] == 3)
    hint = _one(v for v in steps[3]["unpinnedAmbient"] if 34 in v["candidateScenes"])
    _check(old["sequence"] == 3 and link in steps[3]["interactions"] and link["pinned"] is False
           and link["scenes"] == hint["candidateScenes"] == [34] and hint["confidence"] == "order-dp"
           and old["actor"]["define"] == link["actorDefine"] == hint["actorDefine"] == "ACTOR10"
           and old["actor"]["id"] == link["actorId"] == hint["actorId"] == before[-1]["id"] == 1054526
           and old["actor"]["listenerRow"] == 28 and old["headScene"] == link["headScene"] == 34
           and before[-1]["role"] == "present" and before[-1]["todoIndex"] == 255
           and old["actor"]["condition"] == [0, 0] and old["alignCost"] == 2.5
           and _one(old["scenes"])["role"] == "system-message")
    for v in (old, link):
        _check(v["confidence"] == "order-dp" and v["basis"] == ["penalty:system-only-scene-for-npc"]
               and v["trigger"] == "talk" and v["playPlan"] == [dict(scene=34, playAfter=None, when=None)]
               and not any(v.get(k) for k in ("completesStep", "isAcceptConflict", "hasCutscene", "tradeItems",
                       "handsOverItems", "startsQuestBattle", "needsFadeOrZoneMove", "nextSequenceOnComplete")))


def _pair(ctx, step, following):
    from msq_steps import _hw_speaks, _qualification, _target, _witness
    q, seq, raw, d = ctx["id"], step["seq"], ctx["raw"], ctx["dispatch"]
    steps = ctx["definition"]["steps"]
    who, n, clip, next_level, landing = _PAIRS[q, seq]
    obj = step["type"] == "interact-eobj"
    kind = "eobj" if obj else "npc"
    _check(steps[seq] is step and steps[seq+1]["seq"] == following and type(following) is int
           and step["type"] == ("interact-eobj" if q == 70901 else "talk") and step["kinds"] == [step["type"]]
           and _one(step["counters"])["max"] == 0 and not any(step.get(k) for k in (
               "alsoTypes", "kills", "areaRows", "standingBy", "followAreas", "attunes", "emotes", "eventRanges",
               "eventActionId", "eventActions", "actionIds", "emoteIds", "tradeItems", "questBattleId",
               "eventItem", "dutyClearCfcId", "special")))
    _qualification(ctx, seq)
    target = _target(ctx, step, kind)
    todo = _one(v for v in ctx["story"]["objectives"]["todos"] if v["completesSeq"] == seq)
    nxt = _target(ctx, steps[seq+1], "npc")
    _check(target[:3] == who and nxt[1] == next_level and not todo["standingBy"] and todo["countableNum"] == 255)
    entry = _one(v for v in d["interactions"] if v["sequence"] == seq and v["completesStep"])
    link = _one(v for v in step["interactions"] if v["completesStep"])
    group = _listeners(ctx, seq, entry)
    joined = (q, seq) == (70786, 4)
    _check(link["pinned"] is joined and entry["confidence"] == ("join" if joined else "order-dp")
           and entry["alignCost"] <= 0 and entry["hasCutscene"] is link["hasCutscene"] is obj)

    def pin(context, index, item, source):
        _check(context is ctx and index == seq and item is entry and source is link)

    _check(_witness(ctx, step, kind, who[0], following, pin_check=pin) == [n if obj else n-1])
    scenes = raw["scenes"]
    right = group[1]
    _check(right["headScene"] == n+1 and right["confidence"] == "join"
           and _hw_speaks(raw, scenes[n+1], right["actor"]["name"]))
    if obj:
        _search(ctx)
        _check(entry["actor"]["listenerRow"] == 29 and _one(entry["scenes"])["role"] == "cutscene")
    else:
        left = _one(v for v in d["interactions"] if v["headScene"] == n-2)
        _check(left["sequence"] == seq-1 and left["confidence"] == "join"
               and _hw_speaks(raw, scenes[n-2], left["actor"]["name"])
               and _hw_speaks(raw, scenes[n-1], entry["actor"]["name"])
               and [v["role"] for v in d["unusedScenes"] if v["scene"] == n] == ["cutscene"]
               and not any(x["scene"] == n for item in d["interactions"] for x in item["scenes"])
               and not any(n in item["scenes"] for st in steps for item in st["interactions"])
               and not any(p["scene"] == n for rows in (d["interactions"], [a for st in steps for a in st["interactions"]])
                           for item in rows for p in item["playPlan"]))
        rows = json.loads(_zone_file(ctx, who[2])[0].read_bytes())["npcs"]
        actor = _one(v for v in rows if v["instanceId"] == who[1])
        _npc(ctx, _one(step["targetEnpc"]), actor, "QST_" + raw["nativeId"].split("_")[0], who[2])
        if q == 70906:
            # CancelMove follows PathWalkOut and a fade on bound NPC $2 (Gossan).
            # The player still has to travel to the separate 1192 report.
            bound = raw["defines"]["BIND_ACTOR_08"]["value"]
            _check(bound == 11860549 and _one(v["enpcBaseId"] for v in rows if v["instanceId"] == bound)
                   == group[3]["actor"]["id"] == 1054568 and nxt[2] == 1192)
    film = _one(v for v in scenes[n]["steps"] if v["method"] == "PlayCutScene")
    key = _one(film["args"])["define"]
    _check(film["cutsceneIds"] == [clip] and raw["defines"][key]["value"] == clip
           and _one(entry["scenes"])["cutscenes"] == ([dict(define=key, id=clip)] if obj else [])
           and [v["value"] for v in ctx["story"]["questParams"] if v["instruction"] == key] == [clip]
           and all([v["cutsceneId"] for v in table["cutscenes"] if v["instruction"] == key] == [clip]
                   for table in (ctx["story"], ctx["definition"])))
    site = validate_site(ctx, kind, *target, [n-1, n])
    _check(site["clips"] == [n] and site["fade"] is (landing is None))
    if landing:
        move = msq_landing.landing(ctx, landing)
        anchor = target if q == 70906 else nxt
        _check(move["territory"] == anchor[2] and math.dist(move["position"], anchor[3]) < 8)
        site["move"] = move
    return dict(seq=seq, op="interact" if obj else "talk", sites=[site], block="")


# Reviewed single missing talk. Pin the decoded evidence (including unassigned
# handlers and the listener table), never a generated route. A different source
# build must be checked again before reusing any displaced ambient dialogue.
_CONTACTS = {
    68050: (1, 4, "8a84cb32f14e3efb662125545fbca840c953b6657e8c345f4816a46b86115751"),
    68720: (1, 2, "6d58ae4569cdb60bff48817c018c0cd060b076283a00e7b6111d4f5f35e9dd1f"),
    69180: (1, 2, "75a4da7f2666eb026f7524d14a0e9c60b8aa44421bbb83d911158eb1daed50b6"),
    69951: (2, 8, "1d825182611b81b86a0fdb8c2b4c71a55abc9e01f0a6bc35bd06e9a5f514a738"),
}


def _contact(ctx, stages, i):
    from msq_steps import (_compile, _hw_speaks, _objective_listeners, _qualification,
                           _target, _verify_hook, _witness)

    q, raw, d, story, definition = (ctx[k] for k in ("id", "raw", "dispatch", "story", "definition"))
    index, head, digest = _CONTACTS[q]
    steps, scenes = definition["steps"], raw["scenes"]
    _check(i == index and q == story["id"] == definition["questId"] == d["questId"] == raw["questId"]
           and story["nativeId"] == definition["nativeId"] == d["nativeId"] == raw["nativeId"]
           and not d.get("override") and not d.get("previousBuildDisagreements")
           and all(raw["defines"][p["instruction"]]["value"] == p["value"] for p in story["questParams"])
           and msq_landing._digest([scenes, raw["hooks"], story["objectives"], steps, d["interactions"],
                                    d["noScene"], d["e28"], d["unusedScenes"]]) == digest
           and stages == [make_offer(ctx), *[_compile(ctx, st, steps[j+1]["seq"]) if j != i else
                     dict(seq=i, op="blocked", sites=[], block="scene-unbound")
                     for j, st in enumerate(steps[1:-1], 1)], make_report(ctx)]
           and [v["seq"] for v in stages if v["block"]] == [i])
    step = steps[i]
    _qualification(ctx, i)
    target = _target(ctx, step, "npc")
    entry = _one(v for v in d["interactions"] if v["sequence"] == i and v["completesStep"])
    key = entry["actor"]["define"]
    rows = _objective_listeners(ctx, i, entry)
    names = [v["actorDefine"] for v in d["e28"]["crossCheck"]["listenerOrder"] if v["sequence"] == i]
    if names:
        _check(names[0] == key and [raw["defines"][n]["value"] for n in names] == [v["id"] for v in rows])
        _verify_hook(raw, i, names)
        _announce(raw, i, names)
    else:
        # A one-listener sequence has no emitted accept/announce dispatch.
        _check(_one(rows)["id"] == target[0] and _one(step["interactions"])["actorDefine"] == key)

    def pin(context, seq, item, link):
        _check(context is ctx and seq == i and item is entry and link["pinned"] is False
               and link["confidence"] == "order-dp")

    _check(_witness(ctx, step, "npc", target[0], steps[i+1]["seq"], pin_check=pin) == [head])
    out = list(stages)

    def bind(j, order, **fields):
        address = target if j == i else _target(ctx, steps[j], "npc")
        site = validate_site(ctx, "npc", *address, order)
        out[j] = dict(seq=steps[j]["seq"], op="complete" if j == -1 else "talk",
                      sites=[dict(site, **fields)], block="")

    def speakers(n):
        return [op["speakerKey"] for op in scenes[n]["steps"] if op["kind"] == "talk" and op.get("actor") == "target"]

    def displaced(seq, n, actor):
        link = _one(v for v in steps[seq]["interactions"] if v["headScene"] == n)
        _check(not link["completesStep"] and not link["pinned"] and link["confidence"] == "order-dp"
               and link["actorDefine"] == actor and link["scenes"] == [n])

    if q == 68050:
        # The loaded position is for Magnai's weapon. The quest PopRange
        # belongs to the end of the audience, before talking to Hien.
        load = scenes[head]["steps"][0]
        _check(_hw_speaks(raw, scenes[head], rows[0]["name"]) and load["method"] == "LoadMovePosition"
               and _one(x for x in scenes[head]["steps"] if x["method"] == "CreateObject")["args"][1:] == load["args"])
        bind(i, [head], move=msq_landing.landing(ctx, target[2]))
    elif q == 68720:
        # Maxima continues speaking as the target in the airship scene.
        # The EObj is an unannounced extra, not another objective. The two
        # surrounding voices are Hoary Boulder (7) and Maxima at Cid (9).
        displaced(i, 3, "EOBJECT0")
        _check(rows[1]["role"] == "present" and speakers(2) == ["MAXIMA"]
               and speakers(3)[0] == "MAXIMA" and speakers(7) == ["HOARYBOULDER"] and speakers(9) == ["MAXIMA"]
               and d["e28"]["crossCheck"]["violations"] == [
                   dict(scene=9, sequence=1, actorDefine="ACTOR0", confidence="order-dp")])
        bind(i, [2, 3], move=msq_landing.landing(ctx, _one(stages[-1]["sites"])["territory"]))
    elif q == 69180:
        # Bragi recurs after each following objective. Katliss's equipment
        # request precedes the response and reward in the next handler.
        _check([v["headScene"] for v in d["interactions"] if v["actor"]["id"] == target[0]] == [2, 4, 7, 11]
               and all(set(speakers(n)) == {"BRAGI"} for n in (2, 4, 7, 11))
               and d["unusedScenes"] == [dict(scene=8, role="talk")]
               and all(_hw_speaks(raw, scenes[n], _one(steps[-1]["targetEnpc"])["name"]) for n in (8, 9)))
        bind(i, [head])
        bind(-1, [8, 9], rewardScene=9)
    else:
        # Underwater examination is a system message. Keep both distinct
        # search objects and surface dialogue before the second movie.
        displaced(4, 13, key)
        first, child, surface, report = [_one(stages[j]["sites"]) for j in (1, 3, 4, -1)]
        _check([(v["actor"], v["instance"], v["scenes"]) for v in (first, child)] ==
               [(2012207, 8952277, [5]), (2012208, 8952284, [10])]
               and target[3][1] < 0 < surface["position"][1] and child["position"][1] < target[3][1]
               and [op["method"] for op in scenes[head]["steps"]] == ["SystemTalk", "SystemTalk", "return"]
               and _hw_speaks(raw, scenes[12], _one(steps[4]["targetEnpc"])["name"]))
        out[1] = dict(stages[1], sites=[dict(first, move=msq_landing.landing(ctx, target[2], target=target[3]))])
        bind(i, [head])
        bind(4, [12, 13], move=msq_landing.landing(ctx, report["territory"], target=report["position"]))
    return out


def bind_sequence(ctx, stages, i):
    """Accept only the whole reviewed route, including both corrections in 70786."""
    try:
        q, raw, d = ctx["id"], ctx["raw"], ctx["dispatch"]
        if q in _CONTACTS:
            return _contact(ctx, stages, i)
        if q not in _ROUTES:
            return None
        index, order, digest = _ROUTES[q]
        cross, steps = d["e28"]["crossCheck"], ctx["definition"]["steps"]
        _check(all(raw["defines"][p["instruction"]]["value"] == p["value"] for p in ctx["story"]["questParams"]))
        _check(ctx["lane"] == "dt-3" and q == ctx["story"]["id"] == raw["questId"]
               == d["questId"] == ctx["definition"]["questId"] and raw["nativeId"] == d["nativeId"]
               == ctx["story"]["nativeId"] == ctx["definition"]["nativeId"]
               and i == index and [j for j, st in enumerate(stages) if st["block"]] == [i]
               and stages[i] == dict(seq=i, op="blocked", sites=[], block="scene-unbound")
               and [s["seq"] for s in stages] == [s["seq"] for s in steps] == [*range(len(order)-1), 255]
               and stages[0] == make_offer(ctx) and stages[-1] == make_report(ctx)
               and [([] if j == i else _one(st["sites"])["scenes"]) for j, st in enumerate(stages)] == order
               and cross["readable"] and cross["orderConsistent"] and not cross["violations"]
               and not cross.get("conflicts") and not d.get("override") and not d.get("previousBuildDisagreements")
               and msq_landing._digest([raw["scenes"], raw["hooks"]]) == digest)
        result = list(stages)
        for j in ((1, 4) if q == 70786 else (i,)):
            value = _pair(ctx, steps[j], stages[j+1]["seq"])
            if j != i:
                previous = dict(_one(value["sites"]), scenes=order[j], clips=[])
                del previous["move"]
                _check(stages[j] == dict(value, sites=[previous]))
            result[j] = value
        return result
    except (ValueError, KeyError, TypeError, AttributeError, OSError, IndexError, OverflowError):
        return None
