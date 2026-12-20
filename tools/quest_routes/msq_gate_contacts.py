"""TC 68502 and 70274. Confirm the indoor visit and count only the announced contacts."""
import json
import math

import msq_batch as batch
import msq_sites as sites
from msq_area_evidence import _check, _one
from msq_landing import _digest, review_pops
from msq_multi import _dialogue, _npc_location
from msq_reviewed_contacts import _ERRORS
from msq_target_flags import Target, _dialogues
from msq_verified_visits import _prompt


# Raw handlers, Quest sheet, XDEF, dispatch and the untouched offer-to-report route.
_SOURCE = {
    68502: "eeea3298c4e00b9a471f9ae4dd15b41ab21b37db54100151a4d6a399a6a76a87",
    70274: "86b4b041e6b3ad8e0d0add74fbeb3295706d3a7e3bc4a642e8b21bfbff08c911",
}
_POPS = {
    68502: ((738, 7080999, "QST_StmBdb105", (-0.022, -2.0, 48.084), -3.13971363),
            (621, 7074693, "QST_StmBdb105", (755.226, 70.0, 437.037), 0.36563464)),
    70274: ((1160, 9906221, "QST_AktKmk104", (11.986, 3.0, 74.366), 3.12935615),
            (1160, 10034471, "QST_AktKmk104", (5.144, 3.0, 22.22), 0.53592958)),
}


def _guard_pin(ctx, seq, entry, source):
    # There is no SEQ_1 branch in this script's IsAcceptEvent. The sole
    # listener is the same guard whose later re-entry prompt returns a flag.
    calls = sites._script(ctx)
    _check(ctx["id"] == 68502 and seq == 1 and entry["confidence"] == "order-dp"
           and source["pinned"] is False and source["actorDefine"] == "ACTOR3"
           and not any(v["sequence"] == 1 for v in ctx["dispatch"]["e28"]["crossCheck"]["listenerOrder"])
           and [(v["sequence"], v["headScene"], v["completesStep"]) for v in ctx["dispatch"]["interactions"]
                if v["actor"]["id"] == 1024113] == [(1, 4, True), (2, 6, False), (3, 16, False), (4, 25, False)]
           and calls[4][:-1] == calls[6][:-2] and calls[6][-2]["args"] == [{"result": 6}]
           and all(calls[n][6:8] == calls[4][6:8] for n in (16, 25)))
    _prompt(calls, 4, 6, "ret#6 == false", "要進入超越技術研究所嗎？")


def _gate(ctx, calls, result):
    from msq_steps import _PRESENTATION, _objective_listeners, _qualification, _target, _witness

    _qualification(ctx, 1)
    lab = ctx["id"] == 68502
    step = ctx["definition"]["steps"][1]
    target = _target(ctx, step, "npc")
    if lab:
        origin, dest = (1024113, 7074683, 621), (738, 1024114, 7080992, [5])
        scene, key = 4, "RESONATORIUMGUARD"
    else:
        origin, dest = (1045435, 9843645, 958), (1160, 1045769, 9995091, [14])
        scene, key = 7, "VARSHAHNBIG"
    next_site = _one(result[2]["sites"])
    entry = _one(v for v in ctx["dispatch"]["interactions"] if v["sequence"] == 1 and v["completesStep"])
    listeners = _objective_listeners(ctx, 1, entry)
    _check(target[:3] == origin and (not lab or len(listeners) == 1)
           and (next_site["territory"], next_site["actor"], next_site["instance"], next_site["scenes"]) == dest
           and _witness(ctx, step, "npc", origin[0], 2, pin_check=_guard_pin) == [scene])
    body = calls[scene]
    _check({v["speakerKey"] for v in body if v["method"] == "Talk" and v["actor"] == "target"} == {key}
           and [v["method"] for v in body if v["kind"] not in _PRESENTATION] == ["YesNo", "CancelEventScene"]
           and [v["args"] for v in body if v["method"] == "return"] == [[]])
    if not lab:
        ask, cancel = body[18:20]
        _check(ask["id"] == 18 and ask["text"] == "要進入元老院站嗎？" and not cancel["args"]
               and cancel["method"] == "CancelEventScene" and cancel["condition"] == "ret#18 == false"
               and not any(v.get("condition") for v in body if v != cancel)
               and [v["method"] for v in body[-5:]] == ["FadeOut", "WaitForFade", "Skip", "Wait", "return"])
    site = sites.validate_site(ctx, "npc", *target, [scene])
    _check(site["scenes"] == [scene] and not site["clips"] and site["fade"] == (not lab))
    site["prompt"] = "direct" if lab else "normal"
    result[1] = dict(seq=1, op="talk", sites=[site], block="")


def _moves(ctx, calls, result):
    pins = _POPS[ctx["id"]]
    _check(tuple(v["pin"] for v in review_pops(ctx).values()) == pins)
    # The two quest-specific Level rows follow the gate and the last
    # indoor conversation. 70274's second marker is still in the station.
    last = _one(result[4]["sites"])
    if ctx["id"] == 68502:
        _check(last["scenes"] == [24] and "離開這裡" in [v["text"] for v in calls[24] if v["method"] == "Talk"][-1]
               and _one(result[-1]["sites"])["territory"] == 621)
    else:
        # Infer the stage from the parameter order and scene's bound cast.
        # LOC_POS_SEQ4_PC itself carries no numeric destination in the decode.
        params = [(v["instruction"], v["value"]) for v in ctx["story"]["questParams"]]
        i = params.index(("POPRANGE1", pins[1][1]))
        actor = _one(v for v in ctx["story"]["scriptActors"] if v["id"] == 1045767)
        _check(params[i-2:i] == [("ACTOR17", last["actor"]), ("ACTOR18", actor["id"])]
               and params[i+1] == ("ACTOR19", _one(result[5]["sites"])["actor"])
               and _one(actor["placementCandidates"])["levelId"] == ctx["raw"]["defines"]["BIND_ACTOR_09"]["value"]
               and last["scenes"] == [34] and calls[34][0]["args"] == [{"define": "BIND_ACTOR_09"}]
               and any(v["method"] == "Position" and v.get("actor") == "player"
                       and v["args"][0] == {"define": "LOC_POS_SEQ4_PC"} for v in calls[34])
               and _one(result[5]["sites"])["territory"] == 958)
    for seq, (zone, pop, _, point, yaw) in zip((1, 4), pins, strict=True):
        site = _one(result[seq]["sites"])
        _check("move" not in site and (site["fade"] or site.get("prompt") == "direct"))
        move = dict(territory=zone, pop=pop, position=list(point), yaw=yaw)
        result[seq] = dict(result[seq], sites=[dict(site, move=move)])


def _guards(ctx, targets):
    """The guard and the discarded label do not announce progress in the lab."""
    from msq_steps import _NEGATED, _SEQUENCES

    cross, raw = ctx["dispatch"]["e28"]["crossCheck"], ctx["raw"]
    names = [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == 3]
    group = _one(v["listeners"] for v in ctx["story"]["objectives"]["sequences"] if v["seq"] == 3)
    _check(cross["readable"] and cross["orderConsistent"] and not cross["violations"]
           and [v["id"] for v in group[:len(targets)]] == list(targets))
    expected = {"IsAcceptEvent": [], "IsAnnounce": []}
    for i, (name, listener) in enumerate(zip(names, group, strict=True)):
        actor = listener["id"]
        _check(raw["defines"][name]["value"] == actor and listener["uint8A"] == 1)
        terms = [f"not (p3 == {n})" for n in names[:i]] + [f"p3 == {name}"]
        if actor in targets:
            field, limit = targets[actor]
            stop = (False, terms + [f"{limit} <= p1:GetQuest{field}(p0:GetQuestId())"])
            expected["IsAnnounce"].append(stop)
            if listener["kind"] == "EObj":
                expected["IsAcceptEvent"].append(stop)
        expected["IsAnnounce"].append((actor in targets, terms))
        expected["IsAcceptEvent"].append((True, terms))
    for hook, wanted in expected.items():
        actual = []
        for op in raw["hooks"][hook]["steps"]:
            cond = _NEGATED.sub("", op.get("condition", ""))
            if _SEQUENCES.findall(cond) == ["3"]:
                terms = [t for t in cond.split(" and ") if t]
                _check(op["method"] == "return" and _SEQUENCES.fullmatch(terms[0]))
                actual.append((_one(op["args"]), terms[1:]))
        _check(actual == wanted)


def _objectives(ctx, step):
    from msq_multi import _counter

    todos = [t for t in ctx["story"]["objectives"]["todos"] if t["completesSeq"] == 3]
    if ctx["id"] == 68502:
        # Both type-51 hints are the same marker. The sheet includes the
        # outdoor gate as a third listener. Only two have positive markers.
        todo = _one(todos)
        _check(todo["levels"] == [7081707, 7081707] and todo["qty"] == _one(step["todos"])["qty"] == 2
               and [t["id"] for t in todo["targets"]] == [2009058, 1024118, 1024113]
               and all(t["levelType"] == 51 and t["object"] == 0 for t in todo["levelDetails"])
               and _one(step["counters"]) == dict(todoIndex=2, var="UI8AH", max=2, label="client-lua-static"))
        key = "not (p2 == 0) and not (p2 == 1) and p2 == 2"
        op = _one(v for v in ctx["raw"]["hooks"]["GetTodoArgs"]["steps"] if v.get("condition") == key)
        _check(op["args"] == [{"expr": "p1:GetQuestUI8AH(p0:GetQuestId())"}, 2])
        _guards(ctx, {2009058: ("UI8BH", 1), 1024118: ("UI8AL", 1)})
        return "UI8AH"
    fields = {}
    for todo, local, count, expected in zip(todos, step["todos"], step["counters"], ("UI8BH", "UI8AL"), strict=True):
        field = _counter(ctx, dict(todos=[local], counters=[count]), todo)
        _check(field == expected and todo["qty"] == 2)
        for actor, level in zip(todo["targets"], todo["levelDetails"], strict=True):
            _check(actor["id"] == level["object"] and actor["role"] == "target")
            fields[actor["id"]] = (field, 2)
    _check(list(fields) == [2013350, 2013351, 1045492, 1045493])
    _guards(ctx, fields)
    return ""


def _contacts(ctx, calls):
    from msq_steps import _qualification, _script

    _qualification(ctx, 3)
    lab = ctx["id"] == 68502
    zone, _, layer, _, _ = _POPS[ctx["id"]][0]
    table = json.loads(sites._zone_file(ctx, zone)[0].read_bytes())
    step = ctx["definition"]["steps"][3]
    counter = _objectives(ctx, step)
    params = [(v["instruction"], v["value"]) for v in ctx["story"]["questParams"]]
    actions = ([("EOBJECT0", 2009058), ("EVENTACTION0", 54), ("EOBJECT1", 2009059), ("EVENTACTION1", 1)]
               if lab else [("EOBJECT0", 2013350), ("EVENTACTION0", 7), ("EOBJECT1", 2013351), ("EVENTACTION1", 54)])
    i = params.index(actions[0])
    _check(params[i:i+4] == actions and all(ctx["raw"]["defines"][k]["value"] == v for k, v in actions))
    objects = [(7080997, 12, "魔導裝置")] if lab else [(9878032, 20, "青磷水"), (9878033, 22, "物資")]
    result = []
    for i, (instance, head, word) in enumerate(objects):
        actor, action = actions[2*i][1], actions[2*i+1][1]
        row = _one(v for v in table["eobjs"] if v["eobjBaseId"] == actor)
        source = _one(v for v in step["targetEobj"] if v["eobjId"] == actor)
        _check(row["instanceId"] == instance and row["layer"] == layer and table["territory"] == zone
               and row["evidence"]["position"] == "client-layout" and row["name"] == source["name"]
               and source["todoIndex"] == 2)
        if lab:
            # The machine and the engineer are linked on both sides of
            # the timed action. Scene 18 is the unrelated staff notice.
            link = [{"define": "BIND_ACTOR_5"}]
            tech = _one(v for v in table["npcs"] if v["enpcBaseId"] == 1020517)
            # Pin the actual EventObject, since the ToDo repeats a broad
            # type-51 marker and has no placement coordinates for EOBJECT0.
            _check(row["position"] == [-0.0368, 2.0972, -40.5842]
                   and tech["instanceId"] == ctx["raw"]["defines"]["BIND_ACTOR_5"]["value"] == 7081697
                   and tech["layer"] == layer and math.dist(tech["position"], row["position"]) < 4
                   and [v["method"] for v in calls[12]] == ["BindCharacter", "LookAt", "return"]
                   and calls[12][0]["args"] == calls[13][0]["args"] == link
                   and [(v["actor"], v["speakerKey"]) for v in calls[13] if v["kind"] == "talk"]
                   == [("$0", "IRONWORKSENGINEER")] * 3)
        else:
            level = _one(v for v in source["levelRows"] if v["eobjObject"] == actor)
            _check(level["levelRow"] == instance and level["levelType"] == 45 and level["territoryId"] == zone
                   and math.dist(level["position"], row["position"]) < .01
                   and calls[head] == [dict(kind="return", method="return", args=[], i=0)])
        _script(ctx, [head+1])
        _check(word in _one(v["text"] for v in calls[head+1] if v["kind"] == "system_talk"))
        site = sites.validate_site(ctx, "eobj", actor, instance, zone, row["position"], [head, head+1])
        _check(site["scenes"] == [head, head+1])
        result.append(dict(site, flag="UI8BH", eventAction=action))

    residents = ([(1024118, 7080996, 14, "FLAMEDOCTOR", 28, "ACTOR8")] if lab else [
        (1045492, 9878054, 24, "MARCUS", 39, "ACTOR14"),
        (1045493, 9878055, 26, "PELAGIA", 40, "ACTOR15")])
    for actor, instance, first, speaker, later, name in residents:
        row = _one(v for v in table["npcs"] if v["enpcBaseId"] == actor)
        source = _one(v for v in step["targetEnpc"] if v["enpcBaseId"] == actor)
        _check(row["instanceId"] == instance and row["evidence"]["position"] == "client-layout"
               and source["todoIndex"] == (2 if lab else 3))
        _npc_location(ctx, source, row, zone, layer if lab else "QST_MAIN_PUB")
        if lab:
            # The investigator repeats his last line under a different key.
            who, lines, keys = _dialogue(ctx, first)
            _check(who == speaker and keys == [86, 87] and _dialogue(ctx, first+1) == _dialogue(ctx, later)
                   == (speaker, [lines[-1]], [88])
                   and _one(v["headScene"] for v in ctx["dispatch"]["interactions"]
                            if v["sequence"] == 4 and v["actor"]["id"] == actor) == later)
        else:
            # Dispatch assigned Pelagia's first line to Marcus. Their later
            # repeats independently establish which initial speech belongs to each.
            _dialogues(ctx, Target(actor, first, speaker, later), ctx["definition"]["steps"][4], name)
        site = sites.validate_site(ctx, "npc", actor, instance, zone, row["position"], [first])
        _check(site["scenes"] == [first])
        result.append(dict(site, flag="UI8AL"))
    _check(all(not v["clips"] and not v["fade"] for v in result))
    return dict(seq=3, op="mixed", sites=result, counter=counter, block="")


def bind(ctx, route):
    """Keep the gate, mixed objectives and landings atomic."""
    try:
        quest = ctx["id"]
        if type(quest) is not int or quest not in _SOURCE or type(route) is not list or ctx["root"] != batch.ROOT:
            return None
        docs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
        _check(_digest(docs + [route]) == _SOURCE[quest] and "xdef-" + ctx["lane"] == ctx["definition"]["lane"])
        result, calls = list(route), sites._script(ctx)
        _gate(ctx, calls, result)
        result[3] = _contacts(ctx, calls)
        _moves(ctx, calls, result)
        _check(not any(v["block"] for v in result) and not batch.unbound_content(ctx, result))
        return result
    except _ERRORS:
        return None


def matches(ctx, stage):
    from msq_steps import make_steps

    try:
        n = stage["seq"]
        if ctx["id"] in _SOURCE and type(n) is int and n in (1, 3, 4):
            original = [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)]
            route = bind(ctx, original)
            return (route is not None and route[n] != original[n] and stage == route[n]
                    and _digest(stage) == _digest(route[n]))
    except _ERRORS:
        pass
    return False
