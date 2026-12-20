"""TC survey contacts, including the non-credit residents and the bird exercise.

70063 stays closed. Its ACTOR3/4/5 have distinct IsQuestEffect conditions
and have separate UI8BL/AL/BH guards for a single UI8AH objective.
"""
from math import dist

import msq_batch as batch
import msq_sites as sites
from msq_area_evidence import _check, _one
from msq_landing import _digest, review_pops
from msq_multi import _counter
from msq_reviewed_contacts import _ERRORS


# TC handlers, Quest, XDEF, scene dispatch and unchanged input stages.
_SOURCE = {
    70458: "f967ef7cc299829150057499ab640c9112baa8c05bfe97e7291cc5e7606081e3",
    70463: "a0325e0e66335d146e53c3d11b409b33d7159422d17375409b1ee50384197f01",
    69899: "8d9883c65b9d51f0d41583277eb8cb3a53bda9e001fc8deb12fd731ff627bba6",
}
# Native PopRange, event layer, Level position and marker yaw. The common
# 1170 gate in 70458 belongs to the optional scene 8, not the speech.
_MOVES = {
    (70458, 3): (1185, 10457883, "QST_KinGmd111", (-66.684, 100.0, -157.122), 1.64295152),
    (70463, 7): (1191, 10411944, "QST_KinGmd116", (285.456, 63.486, -172.185), -1.00609755),
    (69899, 1): (956, 9021871, "QST_AKtKma107", (415.89, 166.412, -448.711), 2.39867628),
    (69899, 5): (956, 8931115, "QST_AKtKma107", (580.08, 162.193, -431.1), 0.0),
}
# First visits only. The generated dispatch includes repeat and ambient
# lines. The script speaker and the individual listener identify each pair.
_CONTACTS = {
    70458: {1: ((9, "DEPRESSEDWOMAN04922"), (10, "ALPACAHERDER04922"), (11, "STUNNEDFARMER04922")),
            2: ((18, "HOARDINGESIDENT04922"), (19, "FLUSTEREDMAN04922"), (20, "RESIDENTSONALERT04922")),
            3: ((27, "WUKLAMAT"),)},
    70463: {4: ((28, "WUKLAMAT"),), 7: ((39, "ERENVILLE"),)},
    69899: {1: ((5, "GUIDEOFTHEARCHEION"),), 3: ((14, "TROUBLEDSTUDENT04363"), (16, "TIREDSTAFF04363")),
            4: ((20, "ERENVILLE"),)},
}
_FILMS = {(70458, 3): (28, 3342), (70463, 7): (40, 3348), (69899, 5): (27, 2599)}


def _area(ctx, seq, calls):
    step = ctx["definition"]["steps"][seq]
    sheet = ctx["story"]["objectives"]
    todo = _one(t for t in sheet["todos"] if t["completesSeq"] == seq)
    rows = _one(s["listeners"] for s in sheet["sequences"] if s["seq"] == seq)
    targets = todo["targets"]
    actors = [v["id"] for v in targets]
    _check([v["id"] for v in rows if v["role"] == "area-target" and v["todoIndex"] == seq-1] == actors
           and all(v["uint8A"] == 1 for v in rows) and len(set(actors)) == len(actors))
    hint = todo["levelDetails"][0]
    _check(hint["object"] == 0 and hint["levelType"] == 51 and todo["levelDetails"] == [hint]*todo["qty"])
    if ctx["id"] == 70458:
        # Both districts contain five candidates. The last two explicitly
        # say no persuasion is required. Neither may count towards the three.
        ignored = {1: ((1047054, 12), (1047055, 14)), 2: ((1047052, 21), (1047053, 23))}[seq]
        _check(len(actors) == 5 and todo["qty"] == 3 and tuple(actors[3:]) == tuple(t[0] for t in ignored))
        for _, n in ignored:
            _check(any("並不需要你勞費口舌說服" in v.get("text", "") for v in calls[n]))
        targets = targets[:3]
    _check(len(targets) == todo["qty"])
    if todo["qty"] > 1:
        _check(_counter(ctx, step, dict(todo, targets=targets)) == "UI8AL")
    return hint, targets


def _talk(ctx, seq, speakers, calls):
    from msq_steps import _target

    step = ctx["definition"]["steps"][seq]
    contacts = []
    if step["targetEnpc"][0]["role"] == "area-target":
        hint, targets = _area(ctx, seq, calls)
        for t, source in zip(targets, step["targetEnpc"][:len(targets)], strict=True):
            _check(t["id"] == source["enpcBaseId"] and t["name"] == source["name"]
                   and source["territoryId"] == hint["territoryId"] and source["npcTable"]["status"] == "ok"
                   and dist(hint["position"], source["position"]) <= hint["radius"])
            contacts.append((t["id"], source["levelRow"], source["territoryId"], source["position"]))
    else:
        contacts.append(_target(ctx, step, "npc"))
    points = []
    for target, (n, speaker) in zip(contacts, speakers, strict=True):
        _check(any(v.get("speakerKey") == speaker and v.get("actor") == "target" for v in calls[n])
               and not any("並不需要你勞費口舌說服" in v.get("text", "") for v in calls[n]))
        pair = (ctx["id"], seq)
        scenes = [n, n+1] if pair in _FILMS or pair == (70463, 4) else [n]
        if pair == (70463, 4):
            _check(any(v.get("speakerKey") == speaker and "機器兵" in v["text"] for v in calls[29]))
        site = sites.validate_site(ctx, "npc", *target, scenes)
        _check(site["scenes"] == scenes)
        points.append(site)
    stage = dict(seq=seq, op="talk", sites=points, block="")
    if len(points) > 1:
        stage.update(counter="UI8AL")
    return stage


def _station(ctx, calls):
    hint, targets = _area(ctx, 3, calls)
    params = ctx["story"]["questParams"][15:20]
    _check([(v["instruction"], v["value"]) for v in params] ==
           [("EOBJECT0", 2013817), ("EVENTACTION0", 22), ("EOBJECT1", 2013818),
            ("EOBJECT2", 2013819), ("EVENTACTION1", 50)])
    # TC EventAction rows 22 (實行, 61103) and 50 (張望, 61104) both
    # have CastTime 5. Assignment is inferred from parameter order and
    # the two rail inspections vs. looking at the house. Verify in-client.
    points = []
    objects = ctx["definition"]["steps"][3]["targetEobj"]
    for j, (obj, target, label, action) in enumerate(zip(objects, targets, ("調度轉盤", "鐵軌", "住房"),
                                                         (22, 22, 50), strict=True)):
        n = 16 + j*2
        marker = _one(obj["npcTable"])
        _check(obj["eobjId"] == target["id"] == 2013817 + j and marker["rows"] == 1
               and marker["instanceId"] == 10411826 + j and marker["layer"] == "QST_KinGmd116"
               and marker["territory"] == hint["territoryId"] == 1191
               and dist(hint["position"], marker["position"]) <= hint["radius"]
               and calls[n] == [dict(kind="return", method="return", args=[], i=0)]
               and [v["method"] for v in calls[n+1]] == ["SystemTalk", "return"]
               and label in calls[n+1][0]["text"])
        point = sites.validate_site(ctx, "eobj", target["id"], marker["instanceId"], 1191,
                                    marker["position"], [n, n+1])
        _check(not point["fade"] and not point["clips"])
        points.append(dict(point, eventAction=action))
    return dict(seq=3, op="wait", sites=points, counter="UI8AL", block="")


def _bird(ctx, calls):
    from msq_steps import _target

    target = _target(ctx, ctx["definition"]["steps"][5], "eobj")
    aim = _one(v for v in calls[26] if v["method"] == "Snipe")
    cancel = _one(v for v in calls[26] if v["method"] == "CancelEventScene")
    _check(target[:3] == (2011839, 8911488, 956) and "麻醉針" in calls[25][0]["text"]
           and any("麻醉針" in v.get("text", "") for v in calls[20])
           and ctx["raw"]["defines"]["SNP_0"]["value"] == 51
           and aim["args"] == [{"define": "SNP_0"}, {"define": "SNIPE_OPTION_DISABLE_FADE_IN"}]
           and cancel["condition"] == f"not ret#{aim['id']} == SNIPE_RESULT_SUCCESS"
           and calls[26][-1]["method"] == "return" and calls[26][-1]["args"] == [])
    site = sites.validate_site(ctx, "eobj", *target, [25, 26, 27])
    _check(not site["fade"] and site["clips"] == [27])
    return dict(seq=5, op="interact", sites=[dict(site, snipeScene=26)], block="")


def bind(ctx, route):
    from msq_steps import _qualification

    try:
        q = ctx["id"]
        if type(q) is not int or q not in _SOURCE or type(route) is not list:
            return None
        docs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
        _check(ctx["root"] == batch.ROOT and _digest(docs + [route]) == _SOURCE[q])
        result = list(route)
        calls = sites._script(ctx)
        pops = review_pops(ctx)
        for seq in [s["seq"] for s in route if s["block"]]:
            _qualification(ctx, seq)
            key = (q, seq)
            if key == (70463, 3):
                stage = _station(ctx, calls)
            elif key == (69899, 5):
                stage = _bird(ctx, calls)
            else:
                stage = _talk(ctx, seq, _CONTACTS[q][seq], calls)
            if key in _MOVES:
                point = _one(stage["sites"])
                zone, row, _, position, yaw = _MOVES[key]
                _check(pops[row]["pin"] == _MOVES[key] and point["territory"] == zone)
                if key in _FILMS:
                    scene, movie = _FILMS[key]
                    _check(point["clips"] == [scene] and _one(v["cutsceneIds"] for v in calls[scene]
                           if v["method"] == "PlayCutScene") == [movie])
                # Infer the second Labyrinthos landing from Quest parameter
                # order. The walk to Alphinaud starts after the film.
                if key == (69899, 5):
                    _check([(p["instruction"], p["value"]) for p in ctx["story"]["questParams"][15:18]]
                           == [("EOBJECT1", 2011839), ("POPRANGE1", row), ("ACTOR13", 1038718)])
                else:
                    after = _one(route[seq+1]["sites"])
                    _check(after["territory"] == zone and dist(after["position"], position) < 5)
                point.update(move=dict(territory=zone, pop=row, position=list(position), yaw=yaw))
            result[seq] = stage
        _check(not any(v["block"] for v in result) and not batch.unbound_content(ctx, result))
        return result
    except _ERRORS:
        return None


def matches(ctx, stage):
    from msq_steps import make_steps

    try:
        seq = stage["seq"]
        if ctx["id"] in _SOURCE and type(seq) is int and 1 <= seq < 255:
            source = [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)]
            if seq < len(source) - 1 and source[seq]["block"]:
                route = bind(ctx, source)
                return route is not None and route[seq] == stage and _digest(stage) == _digest(route[seq])
    except _ERRORS:
        pass
    return False
