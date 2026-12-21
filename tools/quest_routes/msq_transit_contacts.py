"""Native transit conversations, recovery contacts and EnterTerritory films.

A type-51 hint is never a spawn. Moves come from the quest-specific Level
40 rows checked against the served terrain. An interrupted traveller can use
the original departure interaction without being credited for the arrival.
"""
from copy import deepcopy
import json
import math
from typing import NamedTuple

import msq_batch as batch
import msq_hw_entry as gateway
import msq_multi as multi
import msq_passage as passage
import msq_sites as sites
from msq_area_evidence import _check, _one
from msq_arrival import LISTENER
from msq_landing import _digest, review_pops
from msq_object_evidence import _guards


class _Transit(NamedTuple):
    lane: str
    digest: str  # Client script, story, objective definition, dispatch.
    contact: tuple  # Actor, placement, source territory.
    scenes: tuple  # First talk, zone movie, recovery talk.
    marker: int
    movies: tuple
    pins: tuple


_ROUTES = {
    67126: _Transit("hw-1", "777b5bd0a510ffb53d1e1330cd8989de223cab1249cff081ec7e98cfc633a0b4",
                    (1012353, 5857242, 419), ((3,), 6, 7), 5857263, (793,),
                    ((401, 5858677, "QST_HeaVna111", (-736.136, -104.822, 464.971), 1.06412625),)),
    70433: _Transit("dt-1", "f4d585cf21f6f448502e7e57d3808ea35c0f6a29078e50fae61cb78acca468af",
                    (1047509, 10306278, 1185), ((3, 4), 10, 11), 10306978, (3308,),
                    ((1189, 10306941, "QST_KinGmc101_002", (20.98, 8.206, -658.689), -0.52506063),)),
    69183: _Transit("shb-3", "d54b35e38c8b577618f1cb5905fd59ba7d787e538eb89b73695d3c8c5b468df2",
                    (1030333, 7937220, 813), ((18,), 24, 30), 10810334, (2058, 2059, 2060),
                    ((818, 7954162, "QST_LucKmf104", (278.471, 414.783, -859.147), 0.5103814),)),
    69318: _Transit("shb-4", "c79e6995e359fae627868e1c88f5c3c27dd6b45bb743ffe6494b2444cdf16e43",
                    (1033888, 8370933, 844), ((3,), 12, 13), 8370947, (2334, 2335, 2336, 2337, 2338),
                    ((844, 8011414, "QST_LucKma103", (0.039, 0.0, 9.714), 3.14159265),
                     (351, 8401635, "QST_LucKmi112_003", (0.151, 2.0, 19.44), 3.14159265))),
}
_ERRORS = (ValueError, TypeError, KeyError, AttributeError, IndexError, OSError, OverflowError)
_EMPTY = [dict(kind="return", method="return", args=[], i=0)]


def _landings(ctx, spec):
    observed = tuple(v["pin"] for v in review_pops(ctx).values())
    params = ctx["story"]["content"]["territoryParams"]
    _check(observed == spec.pins and len(params) == len(observed))
    result = []
    for i, (zone, pop, _, point, yaw) in enumerate(observed):
        symbol = f"TERRITORYTYPE{i}"
        _check(params[i]["instruction"] == symbol and params[i]["territoryId"] == zone
               and ctx["raw"]["defines"][symbol]["value"] == zone
               and _one(v["value"] for v in ctx["story"]["questParams"] if v["instruction"] == symbol) == zone)
        result.append(dict(territory=zone, pop=pop, position=list(point), yaw=yaw))
    return result


def _group(ctx, seq):
    raw, cross = ctx["raw"], ctx["dispatch"]["e28"]["crossCheck"]
    group = _one(v["listeners"] for v in ctx["story"]["objectives"]["sequences"] if v["seq"] == seq)
    names = [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq]
    _check(cross["readable"] and cross["orderConsistent"] and not cross["violations"]
           and not cross.get("conflicts") and not ctx["dispatch"].get("override")
           and [LISTENER if k == "BASE_ID_TERRITORY_TYPE" else raw["defines"][k]["value"] for k in names]
           == [v["id"] for v in group])
    return group, names


def _contact(ctx, step, actor, pin, scenes):
    target = _one(v for v in step["targetEnpc"] if v["enpcBaseId"] == actor)
    record = _one(v for v in ctx["story"]["scriptActors"] if v["id"] == actor)
    place = _one(record["placementCandidates"])
    _check((actor, target["levelRow"], target["territoryId"]) == pin
           and (place["object"], place["levelId"], place["territoryId"]) == pin
           and place["levelType"] == 8 and place["position"] == target["position"])
    site = sites.validate_site(ctx, "npc", *pin, target["position"], list(scenes))
    _check(site["scenes"] == list(scenes) and not site["clips"])
    return site


def _arrival(ctx, spec, seq, moves):
    raw = ctx["raw"]
    step = ctx["definition"]["steps"][seq]
    group, names = _group(ctx, seq)
    active = [v for v in group if v["role"] != "present"]
    todo = _one(t for t in ctx["story"]["objectives"]["todos"] if t["completesSeq"] == seq)
    marker, level = _one(step["areaRows"]), _one(todo["levelDetails"])
    zone, pop = moves[-1]["territory"], moves[-1]["pop"]
    expected = [(LISTENER, "content-result"), (spec.contact[0], "area-target")]
    if ctx["id"] == 69318:
        expected.append((1030533, "area-target"))
    _check(step["type"] == "unknown" and step["kinds"] == ["talk", "zone-arrival"] and step["alsoTypes"] == ["talk"]
           and not any(step.get(k) for k in ("kills", "attunes", "emotes", "tradeItems", "eventActionId",
                                              "followAreas", "questBattleId", "dutyClearCfcId", "special"))
           and names[0] == "BASE_ID_TERRITORY_TYPE" and active[0]["uint8A"] == 15
           and [(v["id"], v["role"]) for v in active] == [(v["id"], v["role"]) for v in todo["targets"]] == expected
           and all(v["todoIndex"] == seq-1 for v in active)
           and todo["qty"] == _one(step["todos"])["qty"] == 1 and not todo["standingBy"]
           and marker["levelRow"] == level["levelId"] == spec.marker and level["object"] == 0
           and level["levelType"] == 51 and all(marker[k] == level[k] for k in ("territoryId", "position", "levelType"))
           and _one(step["counters"]) == dict(todoIndex=seq-1, var="UI8AL", max=0, label="client-lua-static"))
    # Only the PC entering the reviewed territory is a valid arrival. Do
    # not turn the non-PC display branch into an alternative trigger.
    prior = {67126: (0, 1), 70433: (1,), 69183: (0, 2, 3), 69318: (0, 1)}[ctx["id"]]
    predicate = "p1:GetQuestSequence(p0:GetQuestId()) == SEQ_"
    base = " and ".join([f"not ({predicate}{n})" for n in prior] +
                        [predicate + str(seq), "p3 == BASE_ID_TERRITORY_TYPE"])
    for hook in ("IsAcceptEvent", "IsAnnounce"):
        condition = base
        if hook == "IsAcceptEvent" and ctx["id"] != 67126:
            condition += f" and p2 == OBJ_KIND_PC and p0:GetCurrentTerritoryType() == TERRITORYTYPE{len(moves)-1}"
        op = _one(v for v in raw["hooks"][hook]["steps"] if v.get("condition") == condition)
        _check(op["method"] == "return" and op["args"] == [True])

    scene = spec.scenes[1]
    body = passage._handler(raw, scene, passage._MOVIE_CALLS | {"ResetSkip", "PlayCamera", "Zoom"})
    film = [v for v in body if v["method"] == "PlayCutScene"]
    _check([v["method"] for v in body if v["method"] in ("BeginCutScene", "PlayCutScene", "EndCutScene", "return")]
           == ["BeginCutScene"] + ["PlayCutScene"] * len(spec.movies) + ["EndCutScene", "return"]
           and body[-1]["args"] == [])
    for call, movie in zip(film, spec.movies, strict=True):
        symbol = _one(call["args"])["define"]
        _check(call["cutsceneIds"] == [movie] and raw["defines"][symbol]["value"] == movie
               and _one(v["cutsceneId"] for v in ctx["story"]["cutscenes"] if v["instruction"] == symbol) == movie)
    # HW's level-51 hint points to the departure desk. Do not put
    # coordinates from territory 419 into the territory 401 entry.
    if ctx["id"] == 67126:
        _check(level["territoryId"] == spec.contact[2] and passage._pair(ctx, step, seq, spec.contact[0], 793) == 6)
        instance, point = pop, list(moves[-1]["position"])
    else:
        _check(level["territoryId"] == zone)
        instance, point = spec.marker, level["position"]
    return dict(kind="arrival", actor=LISTENER, instance=instance, territory=zone, position=point,
                scenes=[scene], clips=[scene], fade=False)


def _rocks(ctx, calls):
    # Both formations share the sole inspection action. Each has its own
    # prelude, result line and credit field. Broad map hints are not actors.
    raw = ctx["raw"]
    step = ctx["definition"]["steps"][2]
    group, names = _group(ctx, 2)
    todo = _one(v for v in ctx["story"]["objectives"]["todos"] if v["completesSeq"] == 2)
    _check(step["type"] == "interact-eobj" and names[:2] == ["EOBJECT0", "EOBJECT1"]
           and multi._counter(ctx, step, todo) == "UI8AH" and todo["qty"] == 2
           and [k for k in raw["defines"] if k.startswith("EVENTACTION")] == ["EVENTACTION0"]
           and raw["defines"]["EVENTACTION0"]["value"] == 2
           and [(v["instruction"], v["value"]) for v in ctx["story"]["questParams"][7:10]] ==
           [("EOBJECT0", 2010137), ("EVENTACTION0", 2), ("EOBJECT1", 2010138)])
    _guards(raw, 2, names, ["UI8BH", "UI8AL"])
    table = json.loads(sites._zone_file(ctx, 813)[0].read_bytes())
    result = []
    for i, (actor, row, n, flag) in enumerate(((2010137, 7950474, 8, "UI8BH"), (2010138, 7950477, 10, "UI8AL"))):
        hint = todo["levelDetails"][i]
        placed = _one(t for t in table["eobjs"] if t["eobjBaseId"] == actor)
        _check(hint["levelType"] == 51 and hint["territoryId"] == 813 and hint["object"] == 0
               and group[i]["id"] == todo["targets"][i]["id"] == actor and group[i]["role"] == "area-target"
               and group[i]["name"] == placed["name"] and placed["layer"] == "QST_LucKmf104"
               and placed["instanceId"] == row and placed["evidence"]["position"] == "client-layout"
               and math.dist(placed["position"], hint["position"]) <= hint["radius"]
               and calls[n] == _EMPTY and [v["method"] for v in calls[n+1]] == ["SystemTalk", "return"]
               and gateway._interaction(ctx, 2, actor, n+1, "interact-eobj")["confidence"] == "order-exact")
        site = sites.validate_site(ctx, "eobj", actor, row, 813, placed["position"], [n, n+1])
        _check(not site["fade"] and not site["clips"])
        result.append(dict(site, flag=flag, eventAction=2))
    return dict(seq=2, op="wait", counter="UI8AH", sites=result, block="")


def _question(calls, n, answer, cue):
    ask = _one(v for v in calls[n] if v["method"] == "YesNo")
    _check(ask["id"] == answer and cue in ask["text"] and not ask.get("condition")
           and _one(v for v in calls[n] if v["method"] == "FadeOut")["condition"] == f"ret#{answer} == true"
           and sites._returns(calls, n) == [([{"result": answer}], None), ([], None)])


def _ocular(ctx, calls, moves):
    # The clerk's offer only enters the Ocular. The second, distinct
    # confirmation belongs to Beq Lugg, and nobody else can start the films.
    _question(calls, 10, 5, "前往觀星室")
    _question(calls, 13, 0, "繼續進行主線劇情")
    ask = _one(v for v in calls[3] if v["method"] == "YesNo")
    _check(ask["id"] == 9 and "與同伴們回歸" in ask["text"]
           and _one(v for v in calls[3] if v["method"] == "CancelEventScene")["condition"] == "ret#9 == false"
           and sum(v["method"] == "SystemTalk" for v in calls[3]) == 2 and calls[11] == _EMPTY
           and _one(v for v in calls[20] if v["method"] == "YesNo")["text"] == "要前往觀星室嗎？")
    gate = gateway._interaction(ctx, 1, 1030533, 10, "talk")
    _check(gate["actor"]["condition"] == [0, 0] and gate["actor"]["listenerRow"] == 8)
    clerk = _contact(ctx, ctx["definition"]["steps"][2], 1030533, (1030533, 8049587, 819), (10,))
    _check(clerk["fade"] and moves[0]["territory"] == 844 and moves[1]["territory"] == 351)
    # 20/24 are optional visits back to the Ocular. Neither grants the
    # arrival, and a declined 10/13 never changes the journal.
    return dict(clerk, move=moves[0])


def _bind(ctx, stages):
    from msq_steps import _qualification, _verify_hook, make_steps

    q, spec = ctx["id"], _ROUTES[ctx["id"]]
    _check(ctx["root"] == batch.ROOT and ctx["lane"] == spec.lane
           and _digest([ctx[k] for k in ("raw", "story", "definition", "dispatch")]) == spec.digest
           and stages == [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)]
           and not stages[0]["block"] and not stages[-1]["block"])
    seq = 4 if q == 69183 else 2
    for n in range(2 if q == 69183 else 1, seq+1):
        _qualification(ctx, n)
    calls = sites._script(ctx)
    moves = _landings(ctx, spec)
    step = ctx["definition"]["steps"][seq-1]
    actor = spec.contact[0]
    first, film, repeat = spec.scenes
    group, names = _group(ctx, seq-1)
    _verify_hook(ctx["raw"], seq-1, names)
    _check(group[0]["id"] == actor and group[0]["role"] in ("area-target", "target")
           and step["type"] == "talk" and step["kinds"] == ["talk"] and _one(step["todos"])["qty"] == 1
           and all(sites._returns(calls, n) == [([], None)] for n in first)
           and spec.contact[2] != moves[-1]["territory"] == _one(stages[seq+1]["sites"])["territory"])
    result = stages[:]
    start = _contact(ctx, step, actor, spec.contact, first)
    recover = _contact(ctx, ctx["definition"]["steps"][seq], actor, spec.contact, (repeat,))
    arrival = _arrival(ctx, spec, seq, moves)
    talk = dict(seq=seq-1, op="talk", block="", sites=[])
    if q == 67126:
        # The original prompt defaults to No. Scene 7 returns a flag,
        # unlike scene 3, where declining calls CancelEventScene.
        guard = gateway._talk(ctx, 1, (*spec.contact, 3), True)
        _check(guard == dict(start, prompt="direct") and calls[3][4]["args"] == calls[7][4]["args"])
        start = guard
    elif q == 70433:
        # Only the attendant introduces boarding. The local menu and
        # race-dependent staging resolve before the unconditional warp.
        _check(start["fade"] and recover["fade"]
               and [(v["scene"], v["role"]) for v in ctx["dispatch"]["unusedScenes"]] ==
               [(3, "talk"), (11, "fade-transition")]
               and _one(v for v in calls[3] if v["method"] == "Talk")["speakerKey"] == "EMPLOYEESTERMINAL04897"
               and not _one(v for v in calls[4] if v["method"] == "ContinueEventBGMUntilWarp").get("condition")
               and [(v["actor"]["id"], v["headScene"]) for v in ctx["dispatch"]["interactions"]
                    if v["sequence"] == 2 and v["actor"]["id"] != actor] ==
               [(1047510+i, 12+i) for i in range(5)]
               and [v["method"] for v in calls[11][:2]] == ["FadeOut", "WaitForFade"]
               and sites._returns(calls, 11) == [([True], None), ([], None)])
    elif q == 69183:
        result[2] = _rocks(ctx, calls)
        # Scenes 25..29 belong to five non-objective listeners. Only 30
        # repeats 18 exactly, now returning a travel flag rather than credit.
        _check(not start["fade"] and not recover["fade"] and calls[18][:-1] == calls[30][:-2]
               and sites._returns(calls, 30) == [([True], None), ([], None)]
               and [(v["actor"]["id"], v["headScene"]) for v in ctx["dispatch"]["interactions"]
                    if v["sequence"] == 4] == [(LISTENER, 24)] + [(1030328+i, 25+i) for i in range(6)])
    else:
        _check(start["fade"] and recover["fade"] and film == 12 and repeat == 13
               and _one(stages[0]["sites"])["territory"] == 819)
        talk["departure"] = _ocular(ctx, calls, moves)
        start["prompt"] = "normal"
    talk["sites"].append(dict(start, move=moves[-1]))
    result[seq-1] = talk
    result[seq] = dict(seq=seq, op="arrival", block="", sites=[arrival], departure=dict(recover, move=deepcopy(moves[-1])))
    _check(not any(v["block"] for v in result) and not batch.unbound_content(ctx, result))
    return result


def bind(ctx, stages):
    if not isinstance(ctx, dict) or type(ctx.get("id")) is not int or ctx["id"] not in _ROUTES:
        return None
    try:
        return _bind(ctx, stages)
    except _ERRORS:
        return None


def matches(ctx, stage):
    from msq_steps import make_steps

    try:
        seq = stage["seq"]
        if ctx["id"] not in _ROUTES or type(seq) is not int or seq not in ((2, 3, 4) if ctx["id"] == 69183 else (1, 2)):
            return False
        result = bind(ctx, [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)])
        return result is not None and seq < len(result)-1 and _digest(result[seq]) == _digest(stage)
    except _ERRORS:
        return False
