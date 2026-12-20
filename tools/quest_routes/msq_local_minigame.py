"""Native aiming exercise with a distinct scene acknowledgement.

This adapter only identifies the TC handler and its success contract. An
interaction starts the prompt. Only the host can credit the subsequent
normal, zero-argument reply for the aiming scene followed by the film.
"""
import math

import msq_batch as batch
import msq_landing as land
import msq_sites as sites
from msq_area_evidence import _check, _one


# Raw Lua, story, XDEF and dispatch. The alignment leaves both surrounding
# scenes unused. An edit to any of those records requires another review.
_SOURCE = "a525d3dbc1fa265dfcbb7d28e211faf986170065729c2d2808790079630a3e5f"
_POINT = (817, 7990153, "QST_LucKmc109", (-527.159, 2.566, -38.591), 0.64736534)


def _snipe(calls):
    # A result code is consumed locally. Neither the instruction nor the
    # following cutscene is a valid substitute for the reply to scene 9.
    scene = _one(n for n, ops in calls.items() for op in ops if op["method"] == "Snipe")
    _check(scene == 9)
    ops = calls[scene]
    _check([v["method"] for v in ops] == ["Visible", "Snipe", "CancelEventScene", "Skip", "return"])
    hide, aim, cancel, skip, done = ops
    _check(hide["actor"] == "target" and hide["args"] == [{"define": "VISIBLE_HIDE"}]
           and aim["kind"] == "minigame" and aim["id"] == 1
           and aim["args"] == [{"define": "SNP0"}, {"define": "SNIPE_OPTION_DISABLE_FADE_IN"}]
           and all(v["actor"] == "quest" for v in (aim, cancel, skip))
           and not any(v.get("condition") for v in (hide, aim, done)))
    failed = f"not ret#{aim['id']} == SNIPE_RESULT_SUCCESS"
    _check(cancel["kind"] == "scene_end" and cancel["condition"] == failed and cancel["args"] == []
           and skip["condition"] == f"not ({failed})"
           and skip["args"] == [{"define": "SKIP_FINALIZE_AUTO_FADEIN"}] and done["args"] == [])
    return scene


def _scenes(ctx, calls):
    # The named mural on either side, the instruction and only film of this
    # quest place the exercise between Y'shtola's request and her report.
    _check([v["method"] for v in calls[8]] == ["SystemTalk", "return"]
           and [v["method"] for v in calls[10]] == ["BeginCutScene", "PlayCutScene", "EndCutScene", "return"]
           and all(not v.get("condition") for n in (8, 10) for v in calls[n])
           and calls[8][-1]["args"] == calls[10][-1]["args"] == [])
    for n, key, phrase in ((7, "YSHTOLA_000_072", "壁畫"), (8, "SYSTEM_000_090", "瞄準牆上的畫"),
                           (12, "YSHTOLA_000_111", "壁畫")):
        line = _one(v for v in calls[n] if v.get("textKey") == "TEXT_LUCKMC109_03330_" + key)
        text = _one(v for v in ctx["story"]["text"]["system" if n == 8 else "dialogue"] if v["key"] == key)
        _check(phrase in line["text"] and phrase in text["text"])
    for key, value in (("SNP0", 29), ("EOBJECT0", 2009877), ("NCUT_EVENT_LUCKMC109_01", 2006)):
        _check(ctx["raw"]["defines"][key]["value"] == value
               and [p["value"] for p in ctx["story"]["questParams"] if p["instruction"] == key] == [value])
    film = calls[10][1]
    _check(film["cutsceneIds"] == [2006] and film["args"] == [{"define": "NCUT_EVENT_LUCKMC109_01"}]
           and all([(c["cutsceneId"], c["path"]) for c in doc["cutscenes"]] ==
                   [(2006, "cut/ex3/lucact/lucact03060/lucact03060.cutb")]
                   for doc in (ctx["story"], ctx["definition"])))
    return _snipe(calls)


def _landing(ctx):
    point = _one(land.review_pops(ctx).values())
    _check(point["pin"] == _POINT)
    zone, pop, _, position, yaw = point["pin"]
    report = sites.make_report(ctx)
    receiver = _one(report["sites"])
    _check(report["op"] == "complete" and report["seq"] == 255
           and (receiver["actor"], receiver["instance"], receiver["territory"], receiver["scenes"])
           == (1029221, 7927455, zone, [12]) and math.dist(position, receiver["position"]) <= 6)
    return dict(territory=zone, pop=pop, position=list(position), yaw=yaw)


def _mural(ctx, step):
    import msq_steps as st

    _check(ctx["root"] == batch.ROOT and ctx["lane"] == "shb-2"
           and ctx["definition"]["steps"][4] is step
           and land._digest([ctx[k] for k in ("raw", "story", "definition", "dispatch")]) == _SOURCE)
    st._qualification(ctx, 4)
    target = st._target(ctx, step, "eobj")
    dispatch = ctx["dispatch"]
    group = [v for v in dispatch["interactions"] if v["sequence"] == 4]
    objective, ambient = group
    listeners = st._objective_listeners(ctx, 4, objective)
    st._verify_hook(ctx["raw"], 4, ["EOBJECT0", "ACTOR5"])
    _check(target[:3] == (2009877, 7927454, 817)
           and [(v["id"], v["role"]) for v in listeners] == [(target[0], "target"), (1029220, "present")]
           and (objective["actor"]["id"], objective["headScene"], objective["nextSequenceOnComplete"])
           == (target[0], 9, 255) and objective["completesStep"] is True
           and ambient["headScene"] == 11 and not ambient["completesStep"]
           and [(v["scene"], v["role"]) for v in dispatch["unusedScenes"]]
           == [(8, "system-message"), (10, "cutscene")])
    snipe = _scenes(ctx, sites._script(ctx))
    site = sites.validate_site(ctx, "eobj", *target, [8, snipe, 10])
    _check(site["scenes"] == [8, 9, 10] and site["clips"] == [10] and site["fade"] is False)
    return dict(seq=4, op="interact", block="", sites=[dict(site, snipeScene=snipe, move=_landing(ctx))])


def resolve(ctx, step, following, reason):
    """Single-aim mural only. bind_signal checks the paired interaction separately."""
    try:
        if (type(ctx["id"]) is int and ctx["id"] == 68866 and step["seq"] == 4
                and type(following) is int and following == 255 and reason == "scene-role"):
            return _mural(ctx, step)
    except (ValueError, TypeError, KeyError, IndexError, AttributeError, OSError, OverflowError):
        return None
    return None


_SIGNAL_SOURCE = "f14b998af41c3c8f662b88db5ebff4537e753b16d2e6800c1c907a42ab71c405"


def _signal_stage(ctx, route):
    """One objective, two successes. The second lookout is not a new click."""
    from msq_steps import _qualification
    _check(land._digest([ctx[k] for k in ("raw", "story", "definition", "dispatch")]) == _SIGNAL_SOURCE)
    _check([(s["seq"], s["op"]) for s in route] ==
           [(0, "accept"), (1, "talk"), (2, "blocked"), (3, "talk"), (255, "complete")]
           and route[2]["block"] == "scene-role")
    for n in (1, 2, 3):
        _qualification(ctx, n)
    step = ctx["definition"]["steps"][2]
    obj = _one(step["targetEobj"])
    row = _one(obj["levelRows"])
    _check((obj["eobjId"], row["eobjObject"], row["levelRow"], row["territoryId"], row["levelType"]) ==
           (2010813, 2010813, 8134621, 814, 45))
    events = sites._script(ctx)
    aims = [(n, op) for n, body in events.items() for op in body if op["method"] == "Snipe"]
    _check([n for n, _ in aims] == [11, 13])
    for (n, aim), key, ident in zip(aims, ("SNP0", "SNP1"), (39, 45), strict=True):
        _check(ctx["raw"]["defines"][key]["value"] == ident and
               aim["args"] == [{"define": key}, {"define": "SNIPE_OPTION_DISABLE_FADE_IN"}] and
               not aim.get("condition"))
        cancel = _one(c for c in events[n] if c["method"] == "CancelEventScene")
        _check(cancel["condition"] == f"not ret#{aim['id']} == SNIPE_RESULT_SUCCESS")
    for n in (5, 10, 11, 12, 13, 14, 20, 21):
        _check(events[n][-1]["method"] == "return" and events[n][-1]["args"] == [])
    _check(any(c["method"] == "SystemTalk" for c in events[10]) and
           all(any(c.get("speakerKey") == "CHAINUZZ" for c in events[n]) for n in (5, 12, 14, 20)) and
           _one(c for c in events[21] if c["method"] == "PlayCutScene")["args"][0] == {"define": "CUTSCENE0"})
    sight = sites.validate_site(ctx, "eobj", obj["eobjId"], row["levelRow"], 814,
                                row["position"], [10, 11, 12, 13, 14])
    _check(sight["fade"] and not sight["clips"])
    # The first post-scene marker is at the lookout. The other faces the receiver.
    # LOC_POS_LCUT3_START is a camera staging position inside the scene.
    pops = land.review_pops(ctx)
    _check(set(pops) == {8171175, 8136669})

    def contact(seq, npc, scenes, pop, destination, clips):
        source = _one(route[seq]["sites"])
        _check(source["actor"] == npc and source["territory"] == 814)
        verified = sites.validate_site(ctx, "npc", npc, source["instance"], 814, source["position"], scenes)
        zone, instance, layer, point, yaw = pops[pop]["pin"]
        _check((zone, instance, layer) == (814, pop, "QST_LucKmg108") and
               math.dist(point, destination["position"]) < 7 and verified["fade"] and verified["clips"] == clips)
        move = dict(territory=zone, pop=pop, position=list(point), yaw=yaw)
        return dict(route[seq], sites=[dict(verified, move=move)])

    first = contact(1, 1031761, [5], 8171175, sight, [])
    pair = dict(seq=2, op="interact", block="", sites=[dict(sight, snipeScene=11, snipeAgain=13)])
    after = contact(3, 1031765, [20, 21], 8136669, _one(route[-1]["sites"]), [21])
    return [route[0], first, pair, after, route[-1]]


def bind_signal(ctx, route):
    if ctx["id"] == 69216:
        try:
            return _signal_stage(ctx, route)
        except (KeyError, IndexError, TypeError, ValueError, OSError, AttributeError, OverflowError):
            return None
    return None
