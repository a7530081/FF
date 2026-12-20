"""TC underwater scene order. Binding a script never authorizes traversal.

The host verifies underwater contacts, the timing of the diving ability
and the lifetime of the optional Ruby Sea mount loan.
"""
import json
import math

import msq_batch as batch
import msq_sites as sites
from msq_area_evidence import _check, _one
from msq_landing import _digest, review_pops
from msq_multi import _speech
from msq_reviewed_passages import review_ruby

# Raw handlers, Quest, XDEF, dispatch, and original route before overlays.
_PIN = "20e0f5789c84ea33a9f63ba33793db6f60e9698c3ed23d47430311fd0d04bd3e"
_ERRORS = (ValueError, TypeError, KeyError, AttributeError, IndexError, OSError, OverflowError)
_POINTS = {
    1: (813, 8260364, "QST_LucKmh108", (-614.362, 27.73, 815.088), .67345102),
    4: (813, 8306951, "QST_LucKmh108", (-132.253, 9.573, 699.554), 2.52217437),
}
# Sequence -> actor, instance, original head, reconstructed order.
_CONTACTS = {
    1: (1032528, 8260348, 8, [7]),
    2: (1030333, 7937220, 9, [8, 9]),
    4: (1030333, 7937220, 28, [28, 29]),
    5: (1032531, 8262653, 35, [35, 36]),
    255: (1032554, 8262663, 39, [38, 39]),
}


def ruby_loan(ctx, route):
    """Describe the teaching and re-loan, without enabling the route or granting anything."""
    try:
        if ctx["id"] != 68020 or ctx["root"] != batch.ROOT or ctx["lane"] != "sb-2":
            return None
        review = review_ruby(ctx, route)
        if not review:
            return None
        calls = sites._script(ctx)
        before, after = _one(route[1]["sites"]), _one(route[-1]["sites"])
        _check(_speech(calls[4])[0] == "ALISAIE" and "等他" in _speech(calls[4])[1][0]
               and _speech(calls[6])[0] == "LYSE" and _speech(calls[7])[0] == "LYSE"
               and _speech(calls[9])[0] == "SOROBAN"
               and before["actor"] == 1019969 and before["scenes"] == [4]
               and after["actor"] == 1019970 and after["scenes"] == [7]
               and [(n, v["id"]) for n, ops in calls.items() for v in ops if v["method"] == "QuestReward"]
               == [(7, 6)] and calls[7][7]["condition"] == calls[7][9]["condition"] == "ret#6")
        film = calls[5]
        _check(film[4]["cutsceneIds"] == [1414] and film[7]["method"] == "ScreenImage"
               and film[7]["args"] == [{"define": "SCREENIMAGE0"}]
               and ctx["raw"]["defines"]["SCREENIMAGE0"]["value"] == 456
               and "潛水" in film[21]["text"] and "翠水鄉" in film[22]["text"]
               and "鬼蝠魟" in film[24]["text"] and "再次騎乘" in film[24]["text"]
               and film[28]["method"] == "HowTo" and film[-1]["method"] == "return"
               and not film[-1]["args"] and not any(v.get("condition") for v in film))
        journal = _one(v["text"] for v in ctx["story"]["text"]["journal"] if v["key"] == "SEQ_02")
        _check(journal.index("潛水") < journal.index("翠水鄉") < journal.index("莉瑟"))
        sequence = sites.validate_site(ctx, "npc", 1019969, 6830037, 613, before["position"], [4, 5])
        _check(sequence == dict(before, scenes=[4, 5], clips=[5], fade=True))
        # Dispatch marks both finish contacts as completing the step. Only
        # Lyse has QuestReward. Soroban's YesNo may cancel or re-loan only.
        defs, hooks = ctx["raw"]["defines"], ctx["raw"]["hooks"]
        _check(defs["ACTOR5"]["value"] == after["actor"] and after["instance"] == review["report"]
               and defs["ACTOR7"]["value"] == review["reloan"]["actor"]
               and "鬼蝠魟" in calls[9][5]["text"] and calls[9][5]["method"] == "YesNo")
        for hook, answers in (("IsAcceptEvent", [[True], [True], [True]]),
                              ("IsAnnounce", [[True], [False], [True, True]])):
            contacts = [v for v in hooks[hook]["steps"] if "== SEQ_FINISH" in v.get("condition", "")]
            _check([v["args"] for v in contacts] == answers
                   and [v["condition"].split()[-1] for v in contacts] == ["ACTOR5", "ACTOR6", "ACTOR7"])
        return dict(review, teaching=sequence, screenImage=456, reportScene=7, reloanOptional=True)
    except _ERRORS:
        return None


def _ruby_route(ctx, route):
    # The journal places the spell between waiting with Alisaie and reporting
    # to Lyse. Scene 5 ends faded out. Its sole PopRange is not the report NPC.
    info = ruby_loan(ctx, route)
    if not info:
        return None
    territory, pop, _, point, yaw = info["landing"]
    move = dict(territory=territory, pop=pop, position=list(point), yaw=yaw)
    offer, talk, report = route
    result = [offer, dict(talk, sites=[dict(info["teaching"], move=move)]), report]
    _check([s["seq"] for s in result] == [0, 1, 255] and not any(s["block"] for s in result)
           and not batch.unbound_content(ctx, result))
    return result


def _crossing(ctx, calls):
    # Unpinned order-DP assigns movie 7 to Ryne at the offer. Her actual
    # ambient speech is 6. Both ends of the trip have a different Urianger.
    # The unique 18-line movie fills the entire gap from 040 through 057.
    dispatch = ctx["dispatch"]
    guess = _one(v for v in dispatch["interactions"] if v["headScene"] == 7)
    _check(guess["sequence"] == 0 and guess["actor"]["id"] == 1032527
           and guess["confidence"] == "order-dp" and not guess["completesStep"]
           and _speech(calls[6])[::2] == ("RYNE", [4]) and _speech(calls[8])[::2] == ("URIANGER", [70])
           and "背上" in _speech(calls[8])[1][0] and "陰沉鄉" in _speech(calls[1])[1][-1])
    clip = _one(v for v in calls[7] if v["method"] == "PlayCutScene")
    _check(clip["cutsceneIds"] == [2243] and clip["cutsceneLines"] == [18]
           and clip["args"] == [{"define": "NCUT_LUCKMH00120"}]
           and ctx["story"]["cutscenes"] == [dict(instruction="NCUT_LUCKMH00120", cutsceneId=2243,
               path="cut/ex3/luckmh/luckmh00120/luckmh00120.cutb")])
    rows = [r for r in ctx["story"]["text"]["dialogue"] if r["key"][-3:].isdigit()
            and 40 <= int(r["key"][-3:]) <= 57]
    _check([int(r["key"][-3:]) for r in rows] == list(range(40, 58))
           and rows[0]["key"] == "URIANGER_000_040" and "水上行走術" in rows[0]["text"]
           and "划船到賢島" in rows[-1]["text"]
           and not {"TEXT_LUCKMH108_03768_" + r["key"] for r in rows}.intersection(
               v.get("textKey") for ops in calls.values() for v in ops))
    params = [v["instruction"] for v in ctx["story"]["questParams"]]
    _check(params[6:9] == ["ACTOR6", "POPRANGE0", "ACTOR7"]
           and params[19:22] == ["EOBJECT3", "POPRANGE1", "ACTOR14"])


def _continuations(ctx, calls):
    from msq_steps import _PRESENTATION

    # One script uses a local answer, another selects a camera for fishing
    # level, race and sex. Neither returns a server-side choice or success.
    for n in (7, 8, 9, 28, 29, 35, 36, 38):
        ops = calls[n]
        _check(all(v["kind"] in _PRESENTATION | {"menu", "jmp"} for v in ops)
               and _one(v for v in ops if v["method"] == "return") == ops[-1]
               and ops[-1]["args"] == [] and not ops[-1].get("condition"))
    _check([(n, v["id"]) for n in (29, 36, 39) for v in calls[n] if v["method"] == "Menu"]
           == [(29, 357), (39, 158)]
           and [(v["i"], v["raw"]["target"]) for v in calls[36] if v["kind"] == "jmp"]
           == [(111, 532), (114, 532), (168, 803), (171, 803)]
           and all(v["raw"]["dir"] == "forward" and "GetRace" in v["condition"]
                   for v in calls[36] if v["kind"] == "jmp"))
    for n, who, line in ((28, "URIANGER", 110), (35, "THANCRED", 150),
                         (37, "URIANGER", 140), (38, "THANCRED", 170)):
        _check(_speech(calls[n])[::2] == (who, [line]))
    # Scene 36's target is Thancred. Urianger is created separately, so the
    # unpinned ambient assignment to ACTOR15 cannot drive this conversation.
    _check({v["speakerKey"] for v in calls[36] if v["method"] == "Talk" and v["actor"] == "target"}
           == {"THANCRED"} and "陰沉鄉" in calls[29][460]["text"]
           and calls[39][286]["method"] == "QuestReward" and calls[39][287]["method"] == "QuestCompleted"
           and calls[39][287]["condition"] == "ret#286")
    cross = ctx["dispatch"]["e28"]["crossCheck"]
    _check(cross["readable"] and not cross["conflicts"] and cross["violations"] == [
        dict(scene=39, sequence=255, actorDefine="ACTOR16", confidence="structure")])


def _removals(ctx, stage, calls):
    # The search circle (Level 8260371) is not an interaction target.
    # Each submerged EObj has its own empty action head and removal message.
    _check(stage["op"] == "interact" and stage["counter"] == "UI8AL"
           and ctx["raw"]["defines"]["EVENTACTION0"]["value"] == 1)
    table = json.loads(sites._zone_file(ctx, 813)[0].read_bytes())
    result = []
    for i, (old, actor, instance) in enumerate(zip(stage["sites"], (2010278, 2010280, 2010282),
                                                  (8260365, 8260366, 8260367), strict=True)):
        n = 15 + 2*i
        row = _one(r for r in table["eobjs"] if r["eobjBaseId"] == actor)
        _check(row["instanceId"] == instance and row["layer"] == "QST_LucKmh108"
               and row["evidence"]["position"] == "client-layout" and row["position"] == old["position"]
               and old["scenes"] == [n+1] and _one(calls[n]) == dict(kind="return", method="return", args=[], i=0)
               and [v["method"] for v in calls[n+1]] == ["SystemTalk", "return"]
               and calls[n+1][0]["textKey"] == "TEXT_LUCKMH108_03768_SYSTEM_000_100")
        guard = f"p3 == EOBJECT{i} and 3 <= p1:GetQuestUI8AL(p0:GetQuestId())"
        for hook in ("IsAcceptEvent", "IsAnnounce"):
            skip = _one(v for v in ctx["raw"]["hooks"][hook]["steps"] if v.get("condition", "").endswith(guard))
            _check(skip["args"] == [False] and " == SEQ_3 and " in skip["condition"])
        site = sites.validate_site(ctx, "eobj", actor, instance, 813, row["position"], [n, n+1])
        _check(site == dict(old, scenes=[n, n+1]))
        result.append(dict(site, eventAction=1))
    return dict(stage, op="wait", sites=result)


def _bind(ctx, route):
    docs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
    _check(ctx["root"] == batch.ROOT and ctx["lane"] == "shb-4" and type(route) is list
           and _digest([*docs, route]) == _PIN)
    calls = sites._script(ctx)
    _crossing(ctx, calls)
    _continuations(ctx, calls)
    pins = review_pops(ctx)
    _check(set(pins) == {8260364, 8306951})
    result = list(route)
    result[3] = _removals(ctx, route[3], calls)
    for i, stage in enumerate(route):
        seq = stage["seq"]
        if seq not in _CONTACTS:
            continue
        actor, instance, head, order = _CONTACTS[seq]
        old = _one(stage["sites"])
        _check(old["scenes"] == [head])
        site = sites.validate_site(ctx, "npc", actor, instance, 813, old["position"], order)
        _check(site == dict(old, scenes=order, clips=([7] if seq == 1 else []), fade=seq != 1))
        if seq in _POINTS:
            zone, pop, _, pos, yaw = _POINTS[seq]
            _check(pins[pop]["pin"] == _POINTS[seq] and math.dist(pos, _one(route[i+1]["sites"])["position"]) < 4)
            site["move"] = dict(territory=zone, pop=pop, position=list(pos), yaw=yaw)
        if seq == 255:
            site["rewardScene"] = 39
        result[i] = dict(stage, sites=[site])
    played = [n for stage in result for site in stage["sites"] for n in site["scenes"]]
    _check(len(played) == len(set(played)) and not any(s["block"] for s in result)
           and not batch.unbound_content(ctx, result))
    return result


def bind(ctx, route):
    """Review the untouched route. Host capability and movement checks remain mandatory."""
    try:
        if type(ctx["id"]) is not int:
            return None
        if ctx["id"] == 68020:
            return _ruby_route(ctx, route)
        if ctx["id"] == 69304:
            return _bind(ctx, route)
    except _ERRORS:
        return None
    return None


def matches(ctx, stage):
    from msq_steps import make_steps
    try:
        if not (ctx["id"] == 68020 and stage["seq"] == 1 or
                ctx["id"] == 69304 and stage["seq"] in (*_CONTACTS, 3)):
            return False
        result = bind(ctx, [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)])
        return result is not None and any(s == stage and _digest(s) == _digest(stage) for s in result)
    except _ERRORS:
        return False
