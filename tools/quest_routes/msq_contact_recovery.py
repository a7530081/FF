"""Reviewed HW talk sequences that the ordinary scene matcher cannot prove.

The only stored exceptions are original client handlers. Keep the dialogue,
cutscenes, credits and skip paths in the client's own order. Cross-checks for
the adjacent spoken and voiced sections and the return to the Rising Stones:
https://ffxiv.gamerescape.com/wiki/Dreams_of_the_Lost
https://ffxiv.gamerescape.com/wiki/The_Far_Edge_of_Fate
"""
import hashlib
import json

import msq_landing
from msq_sites import validate_site


# Pin the four ordered source records, including competing scene assignments,
# actor tables and optional return paths. Never reuse a review on a new build.
_REVIEW = {
    67186: ("scene-index", 1, 255, "hw-3", "HeaVna601_01650",
            (1013183, 5861241, 428), (1013162, 5860537, 418),
            "25450872818475e9593df6d90c4eed7fa46cbc913866a13d1a9ff19fbc39262a"),
    67697: ("scene-index", 1, 2, "hw-3", "HeaVnb106_02161",
            (1011935, 5810995, 398), (1012401, 5859947, 418),
            "14cdcb04ac0e48809269c7c5fc454f8e5fd6e3af0923b1df8a3e7489ec185dbf"),
    67895: ("scene-action", 3, 255, "hw-4", "HeaVng104_02359",
            (1018329, 6532840, 152), (1018331, 6532869, 351),
            "0c0be41dd05a874d0041efe2638287272de57b8175879d5f9e5c270dbbabb6e4"),
}


def _check(ok):
    if not ok:
        raise ValueError("unverified HW contact")


def _calls(ctx, n):
    scene, = (v for v in ctx["raw"]["scenes"] if v["scene"] == n)
    calls = scene["steps"]
    _check(scene["handler"] == f"OnScene{n:05d}" and scene["params"] == ["quest", "player", "target"]
           and [op for op in calls if op["method"] == "return"] == [calls[-1]]
           and calls[-1]["args"] == [] and not any(op.get("condition") for op in calls))
    return calls


def _movies(ctx, calls, clips):
    _check([(op["args"], op["cutsceneIds"]) for op in calls if op["method"] == "PlayCutScene"]
           == [([{"define": key}], [clip]) for key, clip in clips])
    for key, clip in clips:
        ref = ctx["raw"]["defines"][key]
        _check(ref["kind"] == "Cutscene" and ref["value"] == clip)
        for source in (ctx["story"], ctx["definition"]):
            row, = (v for v in source["cutscenes"] if v["instruction"] == key)
            _check(row["cutsceneId"] == clip and row["path"] == "cut/" + ref["cutscene"] + ".cutb")


def _vidofnir(ctx, step, target):
    import msq_steps as st

    raw, definition = ctx["raw"], ctx["definition"]
    sheet, = (v for v in ctx["story"]["objectives"]["sequences"] if v["seq"] == 1)
    listener, = sheet["listeners"]
    link, = step["interactions"]
    _check(not ctx["dispatch"] and not step["scenes"] and
           listener["id"] == link["actorId"] == raw["defines"]["ACTOR4"]["value"] == target[0]
           and listener["role"] == link["role"] == "target" and listener["todoIndex"] == 0
           and listener["name"] == raw["defines"]["ACTOR4"]["name"] == "維德弗尼爾"
           and st._hw_scene(ctx, definition["steps"][2], 1012401) == [7])
    # The early speaker join assigned 5 to Alphinaud, but his lines are
    # on a spawned character. The interaction target only speaks as Vidofnir.
    calls = _calls(ctx, 5)
    lines = [v for v in calls if v["kind"] == "talk"]
    _check(len(lines) == 16 and {(v["actor"], v["speakerKey"]) for v in lines}
           == {("target", "VIDOFNIR"), ("$0 (LOC_ACTOR10)", "ALPHINAUD")}
           and calls[0]["method"] == "CreateCharacter" and calls[0]["id"] == 0
           and calls[0]["args"][0] == {"define": "LOC_ACTOR10"}
           and [v["textKey"] for v in lines] == definition["scenes"]["5"]["textKeys"]
           and all(op["kind"] in st._PRESENTATION for op in calls))
    # The sole loaded position is consumed only by two landscape cameras.
    marker = "LOC_MARKER_10"
    _check(raw["defines"][marker]["value"] == 6113413 and
           [v["value"] for v in ctx["story"]["questParams"] if v["instruction"] == marker] == [6113413]
           and [(v["i"], v["method"]) for v in calls if marker in str(v["args"])]
           == [(3, "LoadMovePosition"), (53, "PlayLandscapeCamera"), (80, "PlayLandscapeCamera")])
    _movies(ctx, _calls(ctx, 6), [("CUT_SCENE_N_01", 1053)])
    st._script(ctx, [6])
    site = validate_site(ctx, "npc", *target, [5, 6])
    _check(site["clips"] == [6] and site["fade"] is True)
    return site


def _credits(ctx, step, target):
    import msq_steps as st

    dispatch = ctx["dispatch"]
    _check(st._witness(ctx, step, "npc", target[0], 255) == [22])
    entry, = (v for v in dispatch["interactions"] if v["sequence"] == 3 and v["completesStep"])
    group = st._objective_listeners(ctx, 3, entry)
    names = [v["actorDefine"] for v in dispatch["e28"]["crossCheck"]["listenerOrder"] if v["sequence"] == 3]
    st._verify_hook(ctx["raw"], 3, names)
    _check([ctx["raw"]["defines"][key]["value"] for key in names] == [v["id"] for v in group]
           and entry["actor"]["define"] == names[0] == "ACTOR12" and entry["needsFadeOrZoneMove"])
    calls = _calls(ctx, 22)
    _movies(ctx, calls, [("CUT_SCENE_N_01", 1312), ("CUT_SCENE_N_04", 1378)])
    _check([(v["i"], v["method"], v["actor"], v["args"]) for v in calls
            if v["kind"] not in st._PRESENTATION] == [(6, "PlayStaffRoll", "quest", [3])]
           and [v["method"] for v in calls[8:11]] == ["FadeOut", "WaitForFade", "EndCutScene"]
           and calls[-2]["method"] == "Skip")
    site = validate_site(ctx, "npc", *target, [22])
    _check(site["clips"] == [22] and site["fade"] is True)
    # The sole matching quest PopRange is inside the next objective's map.
    # review_pops verifies the Level row, layer, matrix, position and facing.
    point = msq_landing.review_pops(ctx, 6544038)[6544038]
    _check(point["terrain"] == ("l1e1", "bg/ffxiv/lak_l1/evt/l1e1", "indoor", "served-index",
             "dac79cb835c3a7b7324a117809ddc253797bced662790efccaa04e3d03334a10")
           and point["pin"] == (351, 6544038, "QST_HeaVng104", (0.143, 2.0, 21.076), -3.13810563))
    zone, pop, _, position, yaw = point["pin"]
    site["move"] = dict(territory=zone, pop=pop, position=list(position), yaw=yaw)
    return site


def _gate(ctx, step, target):
    import msq_steps as st

    raw, definition, story = ctx["raw"], ctx["definition"], ctx["story"]
    # One slot per listener after the two offer handlers. The old speaker
    # index also finds Aymeric in optional dialogue *after* the reward (19).
    # The gate and the film instead match consecutive sequence 1 slots 7/8.
    order = st._hw_order(raw)
    sheet, = (v for v in story["objectives"]["sequences"] if v["seq"] == 1)
    names = [key for seq, key in order if seq == 1]
    _check(not ctx["dispatch"] and order[5:7] == [(1, "ACTOR6"), (1, "ACTOR7")]
           and len(order) + 2 == definition["turnIn"]["rewardScene"] == 16
           and [raw["defines"][key]["value"] for key in names] == [v["id"] for v in sheet["listeners"]]
           and [v["role"] for v in sheet["listeners"][:2]] == ["target", "present-indexed"]
           and definition["sceneDispatch"]["warpScenes"] == [8]
           and step["standingBy"][0]["value"]["id"] == 1011223)
    person, = (v for v in story["scriptActors"] if v["id"] == 1011223)
    place, = person["placementCandidates"]
    _check((place["object"], place["levelId"], place["territoryId"], place["levelType"])
           == (1011223, 5820725, 418, 8))
    gate, = (v for v in raw["scenes"] if v["scene"] == 8)
    talk, prompt, answer, tail = gate["steps"][-4:]
    _check(gate["handler"] == "OnScene00008" and talk["actor"] == "target"
           and talk["speakerKey"] == "TEMPLEKIGHTGATE" and prompt["method"] == "YesNo"
           and prompt["args"][-1] == {"define": "DEFAULT_NO"} and prompt["texts"][1:] == ["是", "否"]
           and answer["method"] == tail["method"] == "return"
           and answer["args"] == [{"result": prompt["id"]}] and tail["args"] == []
           and not any(op.get("condition") for op in gate["steps"]))
    _movies(ctx, _calls(ctx, 7), [("CUT_SCENE_N_01", 874)])
    st._script(ctx, [7])
    contact = validate_site(ctx, "npc", 1011223, 5820725, 418, place["position"], [8])
    site = validate_site(ctx, "npc", *target, [7])
    _check(contact["clips"] == [] and site["clips"] == [7] and contact["fade"] is site["fade"] is False)
    markers = msq_landing.review_pops(ctx)
    for source, zone, pop, position, yaw, checksum in (
            (contact, 428, 5861351, (0.0, 0.0, 7.5), -3.14159257,
             "0d213a351023c3f19b0d468864640702ec43b73fe97cf183a3d6352f0013e3e3"),
            (site, 418, 5861401, (111.5, 24.386, -9.5), -0.15707964,
             "bb2f455db2dbd56e34f005df5f89d5d7642fa4ca73d6736b44c60e533f1f7783")):
        _check(markers[pop]["pin"] == (zone, pop, "QST_HeaVna601", position, yaw)
               and markers[pop]["terrain"][-1] == checksum)
        source["move"] = dict(territory=zone, pop=pop, position=list(position), yaw=yaw)
    return dict(seq=1, op="talk", sites=[site], block="", departure=contact)


def _resolve(ctx, step, following, reason):
    import msq_steps as st

    q = ctx["id"]
    why, seq, nxt, lane, native, start, end, digest = _REVIEW[q]
    steps = ctx["definition"]["steps"]
    _check(type(q) is int and type(following) is int and type(step["seq"]) is int
           and (reason, step["seq"], following, ctx["lane"], ctx["raw"]["nativeId"])
           == (why, seq, nxt, lane, native) and step is steps[seq]
           and steps[seq+1]["seq"] == nxt and step["type"] == "talk")
    records = [ctx[k] for k in ("story", "raw", "definition", "dispatch")]
    data = json.dumps(records, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    _check(hashlib.sha256(data.encode("utf-8")).hexdigest() == digest)
    st._qualification(ctx, seq)
    target = st._target(ctx, step, "npc")
    _check(target[:3] == start and st._target(ctx, steps[seq+1], "npc")[:3] == end)
    if q == 67186:
        return _gate(ctx, step, target)
    site = (_vidofnir if q == 67697 else _credits)(ctx, step, target)
    return dict(seq=seq, op="talk", sites=[site], block="")


def resolve(ctx, step, following, reason):
    """Recover exactly one reviewed interior contact without mutating its sources."""
    try:
        return _resolve(ctx, step, following, reason)
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, OverflowError, OSError):
        return None


def bind_gates(ctx, stages):
    """Bind entry and re-entry to the Lotus Stand only with the full credits route."""
    try:
        steps = ctx["definition"]["steps"]
        _check(ctx["id"] == 67895 and [v["seq"] for v in stages] == [0, 1, 2, 3, 255]
               and all(not v["block"] for v in stages)
               and stages[3] == _resolve(ctx, steps[3], 255, "scene-action"))
        point = msq_landing.review_pops(ctx, 6543809)[6543809]
        _check(point["pin"] == (205, 6543809, "QST_HeaVng104", (38.983, 4.027, 34.984), -2.40471943)
               and point["terrain"][-1] == "5fc8bb5f4ab69f3b380baa134a173cda627abafecbfc90f12267bef363c517c5")
        priest, = (p for p in ctx["story"]["scriptActors"] if p["id"] == 1000460)
        place, = priest["placementCandidates"]
        _check((place["levelId"], place["territoryId"], place["object"]) == (3854439, 133, 1000460))
        result = list(stages)
        for seq, n, actor, scene in ((1, 9, 1003027, 5), (2, 18, 1018430, 12)):
            stage = stages[seq]
            site, = stage["sites"]
            _check(stage["op"] == "talk" and "departure" not in stage and site["territory"] == 205
                   and site["actor"] == actor and site["scenes"] == [scene])
            match, = (v for v in ctx["dispatch"]["interactions"] if v["sequence"] == seq
                      and v["actor"]["id"] == 1000460)
            ask, reply, tail = ctx["raw"]["scenes"][n]["steps"][-3:]
            _check(match["headScene"] == n and not match["completesStep"]
                   and ask["method"] == "YesNo" and ask["args"][-1] == {"define": "DEFAULT_NO"}
                   and reply["args"] == [{"result": ask["id"]}] and tail["args"] == [])
            gate = validate_site(ctx, "npc", 1000460, 3854439, 133, place["position"], [n])
            zone, pop, _, coords, yaw = point["pin"]
            gate["move"] = dict(territory=zone, pop=pop, position=list(coords), yaw=yaw)
            result[seq] = dict(stage, departure=gate)
        return result
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, OverflowError, OSError):
        return None
