"""TC contacts where an unpinned ambient listener took the post-reward film.

Check the actual optional dialogue and the journal return independently.
No scene number, conversation or position is inferred for other quests.
"""
from math import dist
from typing import NamedTuple

import msq_batch as batch
import msq_sites as sites
from msq_area_evidence import _check, _one
from msq_landing import _digest, review_pops
from msq_reviewed_contacts import _ERRORS


# Decoded handlers, Quest, definition, dispatch and unmodified input stages.
_SOURCE = {
    68837: "c363d47fece976f86664c1972a82d77ff6402d220e9a2a19fe80c9fea1c32903",
    70066: "6396bf6801dc4896179d9a7af0ec35e13137d1e98896adcbe8ed55a53feab0fb",
    70283: "bfccbb406d577d06e43b4f8d8abb764073b38b78a56ecbf76d73fd96654323d4",
}
# Target, Level, territory, original alignment, reviewed scene sequence, speaker.
_CONTACTS = {
    68837: {3: (1027322, 7828240, 819, 28, [27], "GLYNARD")},
    70066: {1: (1039595, 9162336, 1056, 7, [7], "YSHTOLA"),
            2: (1039600, 9160176, 963, 13, [13], "VARSHAHN")},
    70283: {2: (1039645, 9160828, 963, 6, [5, 6], "VARSHAHN"),
            3: (1045652, 9931968, 959, 11, [11, 12], "LIVINGWAY")},
}


class _Report(NamedTuple):
    target: tuple
    speaker: str
    scene: int
    result: int
    films: tuple
    ambient: int
    token: str


_REPORT = {
    68837: _Report((1030610, 7970130, 819), "GUIDEOFTHEPENDANTS", 34, 14, (1979, 1980, 1981), 1028923, "ACTOR12"),
    70066: _Report((1039600, 9160176, 963), "VARSHAHN", 19, 34, (2817,), 1039605, "ACTOR16"),
    70283: _Report((1045658, 9964020, 1162), "MYSTERIOUSPERSON", 18, 31, (3165, 3166, 3167), 1045657, "ACTOR11"),
}


def _speakers(lines, actor="target"):
    return {v["speakerKey"] for v in lines if v["method"] == "Talk" and v["actor"] == actor}


def _bound_speaker(ctx, calls, tag, actor, level, zone, speaker):
    # Join the speaker's local Lua receiver to that exact NPC via BindCharacter.
    npc = _one(v for v in ctx["story"]["scriptActors"] if v["id"] == actor)
    point = _one(npc["placementCandidates"])
    bind = _one(v for v in calls if v["method"] == "BindCharacter" and v["args"] == [dict(define=tag)])
    _check(ctx["raw"]["defines"][tag]["value"] == point["levelId"] == level
           and point["object"] == actor and point["territoryId"] == zone
           and _speakers(calls, f'${bind["id"]}') == {speaker})
    sites._placement(ctx, "npc", actor, level, zone, point["position"])


def _pin(ctx, seq, entry, source):
    from msq_steps import _verify_hook

    cross = ctx["dispatch"]["e28"]["crossCheck"]
    names = [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq]
    rows = _one(s["listeners"] for s in ctx["story"]["objectives"]["sequences"] if s["seq"] == seq)
    _check(entry["confidence"] == "order-dp" and source["pinned"] is False
           and entry["actor"]["define"] == names[0]
           and [ctx["raw"]["defines"][name]["value"] for name in names] == [v["id"] for v in rows]
           and [v["id"] for v in rows if v["role"] == "target"] == [entry["actor"]["id"]])
    _verify_hook(ctx["raw"], seq, names)


def _tavern(ctx, calls):
    from msq_steps import _PRESENTATION

    # All seven dialogue slots shifted. Glynard's first line is 27, and
    # the Exarch has an identical optional line on each side of the reward.
    sites._ambient(ctx, 2, 1028935, 27, "talk", "scene-unbound")
    names = ("GLYNARD", "GRANSON", "LUEREEQ", "GIOTT", "CERIGG", "BRAGI", "MYSTERYVOICE")
    _check(all(_speakers(calls[i]) == {name} for i, name in enumerate(names, 27))
           and calls[33] == calls[38] and _speakers(calls[36]) == {"GLYNARD"})
    _bound_speaker(ctx, calls[27], "BIND_ACTOR5", 1030830, 7960743, 819, "CYELLA")
    # LCUT_POS0..3 are solely the four CreateCharacter positions.
    keys = [dict(define=f"LCUT_POS{i}") for i in range(4)]
    uses = [(v["method"], v["actor"], v["args"]) for v in calls[27] if "LCUT_POS" in str(v["args"])]
    spawns = [("CreateCharacter", "quest", [dict(define=f"LCUT_ACTOR{i}"), key])
              for i, key in enumerate(keys)]
    _check(uses == [("LoadMovePosition", "quest", keys), *spawns]
           and all(v["kind"] in _PRESENTATION and (not v.get("condition") or v["kind"] == "camera")
                   and v["method"] != "ContinueEventBGMUntilWarp" for v in calls[27])
           and sites._returns(calls, 27) == [([], None)])


def _film(calls, ids, warp):
    methods = [v["method"] for v in calls]
    allowed = sites._CINEMATIC | {"ContinueEventBGMUntilWarp"}
    _check(all(not v.get("condition") and v["method"] in allowed for v in calls)
           and methods.count("ContinueEventBGMUntilWarp") == int(warp)
           and methods.count("BeginCutScene") == methods.count("EndCutScene") == 1
           and methods.index("EndCutScene") < methods.index("return")
           and all(methods.index("BeginCutScene") < i < methods.index("EndCutScene")
                   for i, method in enumerate(methods) if method == "PlayCutScene")
           and [v["cutsceneIds"] for v in calls if v["method"] == "PlayCutScene"] == [[k] for k in ids])


def _talk(ctx, calls, seq, following):
    from msq_steps import _qualification, _script, _target, _witness

    _qualification(ctx, seq)
    step = sites._source(ctx, seq)
    target = _target(ctx, step, "npc")
    q = ctx["id"]
    actor, instance, zone, head, scenes, speaker = _CONTACTS[q][seq]
    _check(target[:3] == (actor, instance, zone) and _speakers(calls[scenes[0]]) == {speaker}
           and _witness(ctx, step, "npc", actor, following, pin_check=_pin) == [head])
    if q == 68837:
        _tavern(ctx, calls)
    elif q == 70283 and seq == 3:
        _script(ctx, [11])
        _film(calls[12], (3164,), True)
        _check(sites._returns(calls, 12) == [([], None)])
    else:
        _script(ctx, scenes, local=True)
        if q == 70283:
            # Varshahn starts Zero's soul transfer in 5, then directs the
            # player to Livingway in 6. Both dialogues are at the same NPC.
            _bound_speaker(ctx, calls[5], "BIND_ACTOR03", 1039646, 9160829, 963, "YSHTOLA")
            _check(_speakers(calls[6]) == {"VARSHAHN"} and any(
                "零的靈魂" in v.get("text", "") for v in calls[5])
                   and any("生命威" in v.get("text", "") for v in calls[6]))
    point = sites.validate_site(ctx, "npc", *target, scenes)
    _check(point["fade"] == (q == 68837 or seq == 2) and
           point["clips"] == ([12] if (q, seq) == (70283, 3) else []))
    return dict(seq=seq, op="talk", sites=[point], block="")


def _ambient(ctx, calls, spec):
    q, dispatch = ctx["id"], ctx["dispatch"]
    seq, n = max(_CONTACTS[q]), spec.scene + 1
    movie = sites._ambient(ctx, seq, spec.ambient, n, "cutscene", "site-report-clip-owner")
    _check(dispatch["e28"]["crossCheck"]["violations"] ==
           [dict(scene=n, sequence=seq, actorDefine=spec.token, confidence="order-dp")]
           and [v["id"] for v in movie["cutscenes"]] == list(spec.films))
    if q == 68837:
        return  # The identical lines are verified in _tavern.
    if q == 70066:
        scene, line, tag, level, zone, speaker = 13, 18, "BIND_ACTOR09", 9160183, 963, "ALCHEMIST04530"
    else:
        scene, line, tag, level, zone, speaker = 11, 17, "BIND_ACTOR08", 9931977, 959, "MAPPINGWAY"
    _bound_speaker(ctx, calls[scene], tag, spec.ambient, level, zone, speaker)
    _check(dict(scene=line, role="talk") in dispatch["unusedScenes"] and _speakers(calls[line]) == {speaker}
           and sites._returns(calls, line) == [([], None)])


def _report(ctx, calls):
    from msq_steps import _cosmetic_menu

    q = ctx["id"]
    spec = _REPORT[q]
    _ambient(ctx, calls, spec)
    n, reward = sites._calls(calls, "QuestReward")
    done_at, done = sites._calls(calls, "QuestCompleted")
    owner = _one(v for v in ctx["dispatch"]["interactions"] if v["headScene"] == n)
    result = f"ret#{spec.result}"
    _check(n == done_at == spec.scene and sites._finish_actor(ctx, spec.target[0]) == owner["actor"]["define"]
           and owner["sequence"] == 255 and owner["completesStep"] and owner["confidence"] == "structure"
           and _one(owner["scenes"])["reward"] and owner["actor"]["id"] == spec.target[0]
           and _speakers(calls[n]) == {spec.speaker} and not reward.get("condition")
           and reward["args"] == [dict(param=2), dict(param=1)] and reward["id"] == spec.result
           and done["i"] > reward["i"] and done["condition"] == result
           and sites._returns(calls, n) == [([dict(result=spec.result), dict(expr=result+"[1]")], None), ([], None)])
    if q == 70066:
        _cosmetic_menu(ctx, calls[n][:calls[n].index(reward)])
    elif q == 68837:
        ask = _one(v for v in calls[n] if v["method"] == "YesNo")
        cancel = _one(v for v in calls[n] if v["method"] == "CancelEventScene")
        _check(ask["id"] == 8 and not ask.get("condition") and ask["i"] < cancel["i"] < reward["i"]
               and cancel["condition"] == "ret#8 == false" and cancel["args"] == [])
    _film(calls[n+1], spec.films, q == 70283)
    _check(sites._returns(calls, n+1) == [([dict(expr="...")], None), ([], None)])
    point = sites._location(ctx, False, [n, n+1])
    _check((point["actor"], point["instance"], point["territory"]) == spec.target
           and point["clips"] == [n+1] and not point["fade"])
    return dict(seq=255, op="complete", sites=[point], block="")


def _landings(ctx, route):
    points = review_pops(ctx)

    def landing(zone, row, layer, position, yaw):
        _check(points[row]["pin"] == (zone, row, layer, position, yaw))
        return dict(territory=zone, pop=row, position=list(position), yaw=yaw)

    receipt = _one(route[-1]["sites"])
    if ctx["id"] == 68837:
        # The sole Quest PopRange is outside the Pendants, in the same
        # territory. Use it only after the inn scene returns the reward.
        _check(set(points) == {7947223})
        receipt["move"] = landing(819, 7947223, "QST_LucKma402", (63.786, 1.708, 263.198), -2.81516719)
    else:
        # Two explicit warp cues, in quest parameter order. The first pop
        # shares Zero's layer. The second is within 5 m of 70284's issuer.
        _check(list(points) == [9963945, 9995153] and ctx["raw"]["defines"]["TERRITORYTYPE0"]["value"] == 1162)
        entry = landing(1162, 9963945, "QST_AktKml104", (41.135, 56.69, 468.588), -2.67863025)
        final = landing(1162, 9995153, "QST_AktKml104_02", (29.689, 56.477, 471.944), 2.71213852)
        next_npc = sites._placement(ctx, "npc", 1045662, 10110171, 1162, [32.919, 56.683, 468.164])
        _check(dist(entry["position"], receipt["position"]) < 3 and dist(final["position"], next_npc) < 5)
        _one(route[3]["sites"])["move"] = entry
        receipt["move"] = final


def bind(ctx, route):
    try:
        q = ctx["id"]
        if type(q) is not int or q not in _SOURCE or type(route) is not list:
            return None
        docs = [ctx[key] for key in ("raw", "story", "definition", "dispatch")]
        _check(ctx["root"] == batch.ROOT and _digest(docs + [route]) == _SOURCE[q])
        calls = sites._script(ctx)
        result = list(route)
        for seq in _CONTACTS[q]:
            result[seq] = _talk(ctx, calls, seq, route[seq+1]["seq"])
        result[-1] = _report(ctx, calls)
        if q != 70066:
            _landings(ctx, result)
        _check(not any(s["block"] for s in result) and not batch.unbound_content(ctx, result))
        return result
    except _ERRORS:
        return None
