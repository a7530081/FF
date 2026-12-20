"""Reviewed TC Inventory(true) interactions. Opening the picker never credits an objective."""
import msq_arrival
import msq_batch as batch
import msq_sites as sites
from msq_area_evidence import _check, _one
from msq_landing import _digest
from msq_multi import _branches, _counter
from msq_object_evidence import _guards


# Raw script, story, definition, dispatch, and the unmodified route.
_SOURCE = {
    68874: "3433c68f501a91198771114dc42efb73ca7b8dff3f11afed47d1868fb8facf77",
    70439: "46b42ad2379b032d91795ec241855009c69f5e3f452ad095fadda964a48e0031",
    68843: "a7317a6a67088e021ba9d3349e4ab45c774315681f744c2735b66166542968b9",
    69211: "15f24e71d108f51fe2e240d56a79a38973e5b68e4597bb4423cc9030fd30e6c6",
}

# Use sequence, first GetEventItems sequence, item, quantity variable, kind, territory,
# then targets in listener order (define, base, instance, picker, per-target flag).
_USE = {
    68874: (2, 0, 2002553, "UI8BH", "npc", 817, (("ACTOR6", 1029250, 7927606, 8, None),)),
    70439: (5, 4, 2003487, "UI8BH", "eobj", 1189, (("EOBJECT0", 2013651, 10310711, 19, None),)),
    68843: (1, 0, 2002534, "UI8CH", "eobj", 816, (
        ("EOBJECT0", 2009819, 7947330, 2, "UI8BL"),
        ("EOBJECT1", 2009820, 7947344, 4, "UI8AL"),
        ("EOBJECT2", 2009821, 7947356, 6, "UI8BH"))),
    69211: (4, 3, 2002904, "UI8BH", "npc", 815, (
        ("ACTOR10", 1027939, 7891343, 14, None),
        ("ACTOR11", 1027910, 7810870, 17, None),
        ("ACTOR12", 1027909, 7810869, 20, None))),
}
_ERRORS = (ValueError, TypeError, KeyError, IndexError, AttributeError, OSError, OverflowError)
_EMPTY = [dict(kind="return", method="return", args=[], i=0)]


def _item(ctx, step, seq, first, item, counter, targets):
    raw, story, definition = ctx["raw"], ctx["story"], ctx["definition"]
    entry = _one(story["itemsUsed"])
    local = _one(step["todos"])
    macro = _one(v for v in local["textMacros"] if v["sheet"] == "EventItem")
    _check(entry["instruction"] == "ITEM0" and entry["name"] == macro["name"]
           and entry["eventItemId"] == macro["id"] == raw["defines"]["ITEM0"]["value"] == item
           and _one(v["value"] for v in story["questParams"] if v["instruction"] == "ITEM0") == item
           and not definition["items"]["tradeScenes"] and not definition["items"]["trade"])
    # 68843 changes quantity variables on acceptance. UI8BH then becomes a site flag.
    rows = raw["hooks"]["GetEventItems"]["steps"]
    expected = []
    test = "p1:GetQuestSequence(p0:GetQuestId()) == SEQ_"
    _check(len(rows) == seq - first + 2 and rows[-1]["args"] == [] and not rows[-1].get("condition"))
    for n, call in enumerate(rows[:-1], first):
        var = counter if n else "UI8BH"
        condition = " and ".join([f"not ({test}{i})" for i in range(n)] + [test + str(n)])
        _check(call["condition"] == condition and call["method"] == "return"
               and call["args"] == [{"define": "ITEM0"}, {"expr": f"p1:GetQuest{var}(p0:GetQuestId())"}, n == seq]
               and call["args"][2] is (n == seq))
        expected.append(dict(sequence=n, items=[dict(define="ITEM0", eventItemId=item, var=var)],
                             label="client-lua-static"))
    _check(definition["items"]["eventItemVars"] == ctx["dispatch"]["eventItemVars"] == expected)
    # The client hook binds all three of sequence, target base and item.
    usable = raw["hooks"]["IsEventItemUsable"]["steps"]
    _check(len(usable) == len(targets) + 2 and [v["args"] for v in usable[-2:]] == [[False], []]
           and not any(v.get("condition") for v in usable[-2:]))
    for i, (name, actor, *_) in enumerate(targets):
        terms = [test + str(seq)] + [f"not (p2:GetBaseId() == {t[0]})" for t in targets[:i]]
        terms += ["p2:GetBaseId() == " + name, "p3 == ITEM0"]
        _check(raw["defines"][name]["value"] == actor and usable[i]["condition"] == " and ".join(terms)
               and usable[i]["method"] == "return" and usable[i]["args"] == [True])


def _continuations(ctx, calls, targets):
    from msq_steps import _PRESENTATION, _script

    q = ctx["id"]
    _check([n for n, body in calls.items() for v in body if v["method"] == "Inventory"] ==
           [t[3] for t in targets])
    for _, _, _, n, _ in targets:
        _check(calls[n] == [dict(kind="ui", method="Inventory", actor="quest", args=[True], i=0),
                            dict(kind="return", method="return", args=[], i=1)]
               and calls[n][0]["args"][0] is True)
        if q == 68843 and n == 4:
            _check(calls[5] == _EMPTY)  # This site has a real empty continuation.
        else:
            _script(ctx, [n+1])
    if q == 70439:
        # 20 explains the magnet. 21 closes the group scene after a local
        # walk-out. Its unconditional CancelMove has no landing or result.
        tail = calls[21]
        _check([(v["scene"], v["role"]) for v in ctx["dispatch"]["unusedScenes"]] == [(20, "talk")]
               and any("磁鐵礦" in v.get("text", "") for v in calls[20])
               and any("隕石" in v.get("text", "") for v in tail)
               and [v for v in tail if v["kind"] not in _PRESENTATION] ==
               [dict(kind="move", method="CancelMove", actor="quest", args=[], i=225)]
               and [v["method"] for v in tail[-4:]] == ["CancelMove", "Wait", "EnableSceneSkip", "return"]
               and _one(v for v in tail if v["method"] == "return") == tail[-1]
               and not tail[-1]["args"] and not tail[-1].get("condition")
               and not any(v["method"] in ("LoadMovePosition", "ContinueEventBGMUntilWarp") for v in tail))
    if q == 69211:
        # 16, 19, 22 are repeat lines. A patient can count only once.
        for n, first, repeat in ((14, "230", "250"), (17, "220", "240"), (20, "225", "245")):
            for scene, suffix in ((n+1, first), (n+2, repeat)):
                _check(any(v.get("actor") == "target" and v.get("textKey", "").endswith("_" + suffix)
                           for v in calls[scene]))


def _selection(ctx, calls):
    from msq_steps import _qualification

    q = ctx["id"]
    seq, first, item, var, kind, zone, targets = _USE[q]
    step = ctx["definition"]["steps"][seq]
    _qualification(ctx, seq)
    _item(ctx, step, seq, first, item, var, targets)
    _continuations(ctx, calls, targets)
    objectives = ctx["story"]["objectives"]
    todo = _one(v for v in objectives["todos"] if v["completesSeq"] == seq)
    listeners = _one(v["listeners"] for v in objectives["sequences"] if v["seq"] == seq)
    _check(todo["qty"] == _one(step["todos"])["qty"] == len(targets) == len(todo["levelDetails"])
           and [v["id"] for v in todo["targets"]] == [t[1] for t in targets]
           and [v["id"] for v in listeners if v["role"] == "target"] == [t[1] for t in targets])
    stage = dict(seq=seq, op="talk" if kind == "npc" else "interact", sites=[], block="")
    names = list(dict.fromkeys(v["actorDefine"] for v in step["interactions"]))
    if len(targets) > 1:
        stage["counter"] = _counter(ctx, step, todo)
    if q == 69211:
        _check(stage["counter"] == "UI8AL" and _branches(ctx["raw"], seq, names, 3, "UI8AL") == 0)
    else:
        _guards(ctx["raw"], seq, names, [t[4] or "UI8AL" for t in targets])
    for i, (name, actor, instance, n, flag) in enumerate(targets):
        pair = listeners[i*2:i*2+2]
        _check([(v["id"], v["role"], v["todoIndex"], v["uint8A"]) for v in pair] ==
               [(actor, "present", 255, 1), (actor, "target", todo["index"], 8)] and names[i] == name)
        point = todo["levelDetails"][i]
        _check((point["object"], point["levelId"], point["territoryId"]) == (actor, instance, zone)
               and point["levelType"] == (8 if kind == "npc" else 45))
        scenes = [n, n+1, n+2] if q == 70439 else [n, n+1]
        site = sites.validate_site(ctx, kind, actor, instance, zone, point["position"], scenes)
        _check(site["scenes"] == scenes and not site["clips"] and site["fade"] is (q == 70439))
        # Only the exact item reply at the picker may begin the continuation.
        site.update(selectItem=item, selectScene=n, selectFrom=max(first, 1), selectCounter=var)
        if flag:
            site["flag"] = flag
        stage["sites"].append(site)
    return stage


def _care(ctx, route, calls):
    from msq_steps import _qualification, _script, _target

    # TC EventAction 72, CastTime 5. The two visits have distinct cues.
    _check(ctx["raw"]["defines"]["EVENTACTION0"]["value"] == 72
           and [(v["scene"], v["role"]) for v in ctx["dispatch"]["unusedScenes"]] ==
           [(11, "empty-handler"), (14, "empty-handler")])
    for seq, head, phrase in ((3, 11, "繼續照顧"), (4, 14, "起效")):
        _qualification(ctx, seq)
        _guards(ctx["raw"], seq, ["ACTOR6", "ACTOR5"], ["UI8AL"])
        target = _target(ctx, ctx["definition"]["steps"][seq], "npc")
        _script(ctx, [head+1])
        _check(target[:3] == (1029250, 7927606, 817) and calls[head] == _EMPTY
               and any(phrase in v.get("text", "") for v in calls[head+1]))
        site = sites.validate_site(ctx, "npc", *target, [head, head+1])
        _check(site["scenes"] == [head, head+1] and not site["clips"] and not site["fade"])
        route[seq] = dict(seq=seq, op="wait", sites=[dict(site, eventAction=72)], block="")


def bind(ctx, route):
    """Keep the native entry, selection, every continuation and both care visits atomic."""
    try:
        q = ctx["id"]
        if type(q) is not int or q not in _SOURCE or type(route) is not list:
            return None
        docs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
        _check(ctx["root"] == batch.ROOT and _digest(docs + [route]) == _SOURCE[q])
        calls = sites._script(ctx)
        result = list(route)
        if q == 69211:
            result[1] = msq_arrival.resolve(ctx, ctx["definition"]["steps"][1], 2, "objective-unknown")
            entry = _one(result[1]["sites"])
            _check(result[1]["op"] == "arrival" and entry["actor"] == 5020000 and entry["instance"] == 8132182
                   and entry["territory"] == 844 != _one(route[0]["sites"])["territory"]
                   and entry["scenes"] == entry["clips"] == [2] and not entry["fade"])
        if q == 68874:
            _care(ctx, result, calls)
        result[_USE[q][0]] = _selection(ctx, calls)
        _check(not any(v["block"] for v in result) and not batch.unbound_content(ctx, result))
        return result
    except _ERRORS:
        return None


def matches(ctx, stage):
    """Attest only stages replaced by the reviewed projection."""
    from msq_steps import make_steps

    try:
        if ctx["id"] in _SOURCE and type(stage["seq"]) is int and 1 <= stage["seq"] < 255:
            original = [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)]
            route = bind(ctx, original)
            if route is not None:
                n = stage["seq"]
                return route[n] != original[n] and stage == route[n] and _digest(stage) == _digest(route[n])
    except _ERRORS:
        pass
    return False
