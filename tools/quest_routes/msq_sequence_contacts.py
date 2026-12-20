"""Bind the two missing contacts and the unassigned keystone film of 68684.

Keep the entry prompt, room conversation and conference separate. The two
guards have different native reply contracts. No individual stage is released
until the entire original sequence and the two destinations are verified.
"""
import math

import msq_batch as batch
import msq_landing as land
import msq_sites as sites
from msq_area_evidence import _check, _one


# All four TC inputs, including the decoder's original competing assignments.
_SOURCE = "7276196e720f531ba1535636067a52627c5a7f6e953eb47cc2beaeab2c344428"
_POINTS = (
    (744, 7226900, "QST_WARP", (-0.156, 0.0, 16.242), 3.14159265),
    (621, 7587642, "QST_StmBde106", (774.625, 80.0, 441.017), -2.79324919),
)


def _line(ctx, calls, key, phrase, method="Talk", sheet="dialogue"):
    row = _one(v for v in ctx["story"]["text"][sheet] if v["key"] == key)
    name = "TEXT_STMBDE106_03148_" + key
    call = _one(v for v in calls if v.get("textKey") == name)
    _check(call["method"] == method and {"define": name} in call["args"]
           and phrase in row["text"] and phrase in call["text"])
    return call


def _markers(ctx, report):
    # QST_WARP is a shared entrance. This quest points to it explicitly in
    # both the Level and Quest param tables and identifies the room by ID.
    points = land.review_pops(ctx)
    _check(tuple(p["pin"] for p in points.values()) == _POINTS)
    zone = _one(ctx["definition"]["zone"]["territoryParams"])
    _check(zone == _one(ctx["story"]["content"]["territoryParams"])
           and zone["territoryId"] == ctx["raw"]["defines"]["TERRITORYTYPE0"]["value"] == 744
           and zone["name"] == "歸燕館" and points[7226900]["terrain"][0] == "e3e7"
           and points[7587642]["terrain"][0] == "g3f3"
           and (report["actor"], report["instance"], report["territory"]) == (1026242, 7587640, 621)
           and math.dist(report["position"], _POINTS[1][3]) < 4)
    return [dict(territory=z, pop=p, position=list(pos), yaw=yaw) for z, p, _, pos, yaw in _POINTS]


def _room_pin(ctx, seq, entry, link):
    import msq_steps as st

    data, raw = ctx["dispatch"], ctx["raw"]
    cross = data["e28"]["crossCheck"]
    names = [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq]
    st._verify_hook(raw, seq, names)
    group = _one(v for v in ctx["story"]["objectives"]["sequences"] if v["seq"] == seq)
    rows = group["listeners"]
    _check(seq == 3 and names == [f"ACTOR{i}" for i in range(6, 14)]
           and [raw["defines"][k]["value"] for k in names] == [v["id"] for v in rows]
           and [(v["role"], v["todoIndex"]) for v in rows] ==
           [("target", 2)] + [("present", 255)] * 6 + [("present-indexed", 2)]
           and all(v["uint8A"] == 1 for v in rows) and rows[0]["id"] == 1026469
           and rows[-1]["id"] == 1024974 and link["pinned"] is False)
    # ACTOR12 is an unnamed bystander, with a return-only slot in this group.
    omitted = _one(v for v in data["noScene"] if v["sequence"] == seq)
    assigned = [v for v in data["interactions"] if v["sequence"] == seq]
    _check(omitted["actor"]["define"] == "ACTOR12" and omitted["actor"]["id"] == 1025001
           and assigned[0] is entry and [v["headScene"] for v in assigned] == [8, 9, 10, 11, 12, 13, 15]
           and [v["actor"]["define"] for v in assigned] == names[:6] + names[7:]
           and [v["actor"]["listenerRow"] for v in assigned] == [5, 6, 7, 8, 9, 10, 12]
           and raw["scenes"][14]["steps"] == [dict(i=0, kind="return", method="return", args=[])]
           and not assigned[-1]["completesStep"] and assigned[-1]["actor"]["id"] == 1024974)


def _room(ctx, calls, move):
    import msq_steps as st

    step = ctx["definition"]["steps"][3]
    target = st._target(ctx, step, "npc")
    _check(target[:3] == (1026469, 7629582, 744)
           and st._witness(ctx, step, "npc", target[0], 4, pin_check=_room_pin) == [8])
    _check(_line(ctx, calls[8], "ALISAIE_000_120", "歡迎回來")["actor"] == "target"
           and all(v["kind"] == "camera" for v in calls[8] if v.get("condition")))
    _line(ctx, calls[8], "YSHTOLA_000_131", "阿拉米格人居住區會合")
    person = _one(v for v in ctx["story"]["scriptActors"] if v["id"] == 1024974)
    location = _one(person["placementCandidates"])
    todo = _one(v for v in ctx["story"]["objectives"]["todos"] if v["completesSeq"] == 3)
    _check(_one(todo["standingBy"])["id"] == person["id"] == location["object"]
           and (location["territoryId"], location["levelId"], location["levelType"]) == (759, 7226675, 8))
    _line(ctx, calls[15], "KIENKANGATEKEEPER03028_100_003", "歸燕館")
    prompt = _line(ctx, calls[15], "EVENTAREA_WARP_100_004", "進入歸燕館", "YesNo")
    _check(prompt["args"][-1] == {"define": "DEFAULT_NO"} and prompt["id"] == 4
           and [v["args"] for v in calls[15] if v["method"] == "return"] == [[{"result": 4}], []])
    gate = sites.validate_site(ctx, "npc", 1024974, 7226675, 759, location["position"], [15])
    visit = sites.validate_site(ctx, "npc", *target, [8])
    _check(not gate["fade"] and visit["fade"] and not gate["clips"] and not visit["clips"])
    return dict(seq=3, op="talk", sites=[visit], block="", departure=dict(gate, move=move))


def _conference(ctx, calls, move):
    import msq_steps as st

    # The DP index assigned 24 to an unnamed actor in 744. Its script is
    # explicitly the Resistance gate guard, whose sole objective is in 621.
    old = _one(v for v in ctx["dispatch"]["interactions"] if v["headScene"] == 24)
    target = st._target(ctx, ctx["definition"]["steps"][5], "npc")
    _check(old["sequence"] == 4 and not old["completesStep"] and old["actor"]["id"] == 1025001
           and target[:3] == (1024065, 7074874, 621)
           and ctx["raw"]["defines"]["ACTOR18"]["name"] == "阿拉米格解放軍衛兵"
           and calls[23] == [dict(i=0, kind="return", method="return", args=[])])
    _line(ctx, calls[24], "RESISTANCEGATEGUARD_000_210", "前來參加會議")
    _line(ctx, calls[24], "RESISTANCEGATEGUARD_000_220", "連續播放過場動畫", "SystemTalk")
    _line(ctx, calls[24], "RESISTANCEGATEGUARD_000_221", "時間", "SystemTalk")
    ask = _line(ctx, calls[24], "Q1_000_000", "前往會場", "YesNo", "system")
    cancel = _one(v for v in calls[24] if v["method"] == "CancelEventScene")
    _check(ask["args"][-1] == {"define": "DEFAULT_NO"} and not ask.get("condition")
           and cancel["condition"] == f"ret#{ask['id']} == false"
           and [v["args"] for v in calls[24] if v["method"] == "return"] == [[]])
    site = sites.validate_site(ctx, "npc", *target, [24, 25])
    _check(site["clips"] == [25] and not site["fade"])
    return dict(site, prompt="normal", move=move)


def _bind(ctx, stages):
    import msq_steps as st

    _check(ctx["root"] == batch.ROOT and ctx["lane"] == "sb-4"
           and land._digest([ctx[k] for k in ("raw", "story", "definition", "dispatch")]) == _SOURCE)
    source = [sites.make_offer(ctx), *st.make_steps(ctx), sites.make_report(ctx)]
    _check(stages == source and source[3] == batch.blocked(3, "scene-unbound")
           and all(not v["block"] for v in source if v["seq"] != 3))
    raw, dispatch = ctx["raw"], ctx["dispatch"]
    cross = dispatch["e28"]["crossCheck"]
    _check(cross == ctx["definition"]["sceneDispatch"]["crossCheck"] and cross["readable"]
           and cross["orderConsistent"] and not cross["violations"] and not dispatch["override"]
           and not dispatch["previousBuildDisagreements"])
    for seq in (1, 2, 3, 4, 5):
        st._qualification(ctx, seq)
        if seq != 3:
            st._verify_hook(raw, seq, [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq])
    calls = sites._script(ctx)
    st._script(ctx, [3, 4, 6, 8, 25])
    # 3 announces the activation. 4 is its contiguous unused movie, before
    # Hien's ambient slot 5 and his acknowledgement in the next objective.
    _line(ctx, calls[3], "YSHTOLA_000_040", "啟動楔石")
    _line(ctx, calls[6], "HIEN_000_070", "辛苦了")
    _check([(n, op["args"][0]["define"], op["cutsceneIds"]) for n in calls for op in calls[n]
            if op["method"] == "PlayCutScene"] ==
           [(4, "LOC_NCUT_01", [1816]), (25, "LOC_NCUT_02", [1817]), (25, "LOC_NCUT_03", [1818])])
    first = st._target(ctx, ctx["definition"]["steps"][1], "npc")
    _check(first[:3] == (1025874, 7587530, 622) and _one(source[1]["sites"])["scenes"] == [3]
           and _one(source[5]["sites"])["scenes"] == [25])
    keystone = sites.validate_site(ctx, "npc", *first, [3, 4])
    enter, exit_move = _markers(ctx, _one(source[-1]["sites"]))
    source[1] = dict(source[1], sites=[keystone])
    source[3] = _room(ctx, calls, enter)
    source[5] = dict(source[5], sites=[_conference(ctx, calls, exit_move)])
    _check(not batch.unbound_content(ctx, source) and keystone["clips"] == [4])
    return source


def bind_sequence(ctx, stages):
    """Return a new complete route only for the reviewed single unresolved step."""
    try:
        if type(ctx["id"]) is int and ctx["id"] == 68684:
            return _bind(ctx, stages)
    except (ValueError, TypeError, KeyError, IndexError, OSError, OverflowError, AttributeError):
        return None
    return None
