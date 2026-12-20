"""Check complete TC travel sequences, including preceding and following contacts."""
import json
import math

import msq_batch as batch
from msq_area_evidence import _check, _one
from msq_chain_objects import _fingerprint
from msq_landing import _pop_rows, _terrain
from msq_object_evidence import _guards
from msq_sites import validate_site


# _fingerprint includes the unmodified stage plan, native hooks, handlers,
# listener cross-check and objective windows, including unused scene slots.
_PLANS = {
    69936: ("ew-2", "AktKmc102_04400", [2647],
            "4b0dbe7106d244f04f9af81df593f0ca251b0e6f0aec473763b9dbd211e23f2b"),
    70285: ("ew-4", "AktKml106_04749", [3174, 3175],
            "5df05547ef205f7e1406a76f6906eb503b7edc7b9ffde0cc6c1eb5ec54b03eff"),
}

# Independent review_pops joins to planevent matrices in the local marker
# cache. Positions here are the corresponding Level rows, not NPC positions.
_MAPS = {
    959: ("u5f1", "packs", "56b3b2a9eb4d8111c4a9f5e53aa169e613d0951bad2d3158f92ee67ef0352587"),
    958: ("m5f2", "msq-packs", "f18889ae852e67332706f0e13dc3496832f79116e38a619071744030da2c3c74"),
}
_POINTS = {
    69936: ((959, 8949324, (1.729, -28.021, -217.901), -3.12542517),
            (959, 8953700, (-1.411, -28.036, -216.355), -3.09482481),
            (959, 8953785, (206.72, 59.785, 409.11), 0.78832651)),
    70285: ((959, 9932111, (-111.225, 52.832, 397.833), -0.62985589),
            (958, 10279281, (503.554, 10.8, -427.105), -3.10223269)),
}


def _moves(ctx):
    moves = []
    for level, (zone, row, point, yaw) in zip(_pop_rows(ctx), _POINTS[ctx["id"]], strict=True):
        bg, table, digest = _MAPS[zone]
        terrain = _terrain(ctx["root"], zone)
        _check(terrain[0] == bg and terrain[2:5] == ("field", table, digest)
               and level["territoryId"] == zone and level["levelId"] == row
               and level["levelType"] == 40 and level["object"] == 0 and level["position"] == list(point))
        moves.append(dict(territory=zone, pop=row, position=list(point), yaw=yaw))
    return moves


def _target_site(ctx, seq, scenes, kind="npc"):
    from msq_steps import _qualification, _target

    step = ctx["definition"]["steps"][seq]
    _qualification(ctx, seq)
    actor, instance, zone, point = _target(ctx, step, kind)
    cross = ctx["dispatch"]["e28"]["crossCheck"]
    names = [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq]
    group = _one(v["listeners"] for v in ctx["story"]["objectives"]["sequences"] if v["seq"] == seq)
    _check([v["id"] for v in group] == [ctx["raw"]["defines"][k]["value"] for k in names]
           and group[0]["id"] == actor and group[0]["role"] == "target"
           and group[0]["todoIndex"] == seq-1 and all(v["role"] == "present" for v in group[1:]))
    _guards(ctx["raw"], seq, names, ["UI8AL"])
    return validate_site(ctx, kind, actor, instance, zone, point, scenes)


def _return_to_moon(ctx, stages, calls):
    from msq_steps import _script

    first, second = _moves(ctx)
    # Exactly two warp continuations. Movie 3174 returns to the moon facing
    # Livingway. Movie 3175 is triggered at the station and lands in 958.
    # Subsequent travel to the receiver in 962 is still required.
    _check([n for n, ops in calls.items() for v in ops if v["method"] == "ContinueEventBGMUntilWarp"] == [1, 13]
           and [v["method"] for v in calls[13]] == ["ContinueEventBGMUntilWarp", "BeginCutScene", "PlayCutScene",
                                                     "EndCutScene", "Skip", "return"]
           and calls[13][2]["cutsceneIds"] == [3175] and stages[0]["sites"][0]["clips"] == [1]
           and stages[2]["block"] == "scene-unbound" and stages[1]["sites"][0]["scenes"] == [6]
           and any("第三站" in v.get("text", "") for v in calls[6]))
    follow = _one(stages[1]["sites"])
    bearing = math.atan2(follow["position"][0]-first["position"][0], follow["position"][2]-first["position"][2])
    _check(follow["territory"] == first["territory"] and abs(bearing-first["yaw"]) < .01)
    station = _target_site(ctx, 2, [13])
    _check(station["actor"] == 1042201 and station["instance"] == 9070138
           and station["territory"] == second["territory"] and station["clips"] == [13]
           and [next(v["speakerKey"] for v in calls[n] if v["kind"] == "talk") for n in range(14, 19)]
           == ["ALPHINAUD", "ALISAIE", "LIVINGWAY", "MAPPINGWAY", "WATCHEROFMOON"])
    # The order-dp alignment puts 19 under the preceding ambient actor.
    # It is Atheleys speaking to the player. Both halves bind the same five
    # report companions. Scene 19 alone cannot issue a reward.
    binds = [f"BIND_ACTOR0{i}" for i in range(3, 8)]
    _script(ctx, [19])
    report = _one(stages[-1]["sites"])
    _check(report["scenes"] == [20] and report["actor"] == 1037106 and report["instance"] == 8860000
           and all([v["args"][0]["define"] for v in calls[n] if v["method"] == "BindCharacter"] == binds
                   for n in (19, 20))
           and [(v["actor"], v["speakerKey"]) for v in calls[19] if v["kind"] == "talk"] == [("target", "ATHELEYS")]*3)
    end = validate_site(ctx, "npc", report["actor"], report["instance"], report["territory"],
                        report["position"], [19, 20])
    stages[0] = dict(stages[0], sites=[dict(_one(stages[0]["sites"]), move=first)])
    stages[2] = dict(seq=2, op="talk", block="", sites=[dict(station, move=second)])
    stages[-1] = dict(stages[-1], sites=[dict(end, rewardScene=20)])


def _flight(ctx, stages, calls):
    from msq_steps import _cosmetic_menu, _script

    arrival, north, south = _moves(ctx)
    raw, story = ctx["raw"], ctx["story"]
    # EventAction 60 (共鳴), EventAction_0_tc.exd column 2 = 5.
    # The only interaction with the mushroom is the third objective.
    _check([v for v in story["questParams"] if v["instruction"].startswith("EVENT")] ==
           [dict(instruction="EVENTACTION0", value=60)] and raw["defines"]["EVENTACTION0"]["value"] == 60
           and _one(calls[13])["method"] == "return" and not calls[13][0]["args"]
           and _one(stages[3]["sites"])["scenes"] == [14] and stages[5]["block"] == "scene-unbound")
    _script(ctx, [14])
    site = _target_site(ctx, 3, [13, 14], "eobj")
    _check(site["actor"] == 2012177 and site["instance"] == 8949780 and site["fade"] and not site["clips"])
    # 27 is the only Y'shtola travel confirmation. Preserve cancellation,
    # the actual mounted path, and the entire arrival conversation.
    ask, cancel = calls[27][5:7]
    _check(ask["method"] == "YesNo" and ask["id"] == 5 and cancel["method"] == "CancelEventScene"
           and cancel["condition"] == "ret#5 == false"
           and _one(v for v in calls[27] if v["method"] == "Talk")["speakerKey"] == "YSHTOLA"
           and all(_one(v for v in calls[n] if v["method"] == "return") is calls[n][-1]
                   and not calls[n][-1]["args"] and not calls[n][-1].get("condition") for n in (27, 28, 29)))
    _cosmetic_menu(ctx, calls[29])
    _check(calls[28][3]["method"] == "SetMount" and calls[28][3]["actor"] == "player"
           and calls[29][6]["method"] == "SetMount" and calls[29][6]["args"] == [0]
           and calls[29][3]["args"][0] == {"define":"LOC_POS_ACTOR0"}
           and calls[29][218]["args"][0] == {"define":"PLANDEF_LOC_POS_ACTOR2"})
    # The optional north/south taxi paths (38-41) end at POPRANGE1/2.
    # Their endpoints are checked against native path matrices in tests.
    # Only 28 continues into a separate arrival scene. POPRANGE0 and
    # LOC_POS_ACTOR0 are its distinct north-side story landing.
    paths = {}
    for n in (28, 39, 41):
        paths[n] = [v["args"][0]["define"] for v in calls[n] if v.get("actor") == "player" and v["method"] == "PathMove"]
    params = [v["instruction"] for v in story["questParams"]]
    _check(paths[28] == paths[39] == ["LOC_CPATH0", "LOC_CPATH_FADE"]
           and paths[41] == ["LOC_CPATH4", "LOC_CPATH_FADE_02"]
           and [raw["defines"][k]["value"] for k in paths[39]+paths[41]] == [8953666,8953683,8953707,8953772]
           and params.index("POPRANGE0") < params.index("ACTOR20") < params.index("POPRANGE1")
           and raw["defines"]["LOC_POS_ACTOR0"]["value"] == 8949326
           and [v["id"] for v in story["objectives"]["todos"][-1]["targets"]] == [1038894, 1038893, 1038871]
           and math.dist(north["position"], arrival["position"]) < 4
           and math.dist(south["position"], _one(stages[4]["sites"])["position"]) < 4)
    ride = _target_site(ctx, 5, [27, 28, 29])
    _check(ride["actor"] == 1040518 and ride["instance"] == 8949318 and ride["fade"] and not ride["clips"])
    stages[3] = dict(seq=3, op="wait", block="", sites=[dict(site, eventAction=60)])
    stages[5] = dict(seq=5, op="talk", block="", sites=[dict(ride, prompt="normal", move=arrival)])


def _bind(ctx, stages):
    q = ctx["id"]
    lane, native, clips, digest = _PLANS[q]
    raw, definition, d, story = (ctx[k] for k in ("raw", "definition", "dispatch", "story"))
    stats = raw["decode"]["stats"]
    _check(q == raw["questId"] == definition["questId"] == d["questId"] == story["id"]
           and ctx["lane"] == lane and native == raw["nativeId"] == definition["nativeId"] == story["nativeId"] == d["nativeId"]
           and stats["instructions"] == stats["visited"] and stats["args"] == stats["args_resolved"]
           and stats["unknown_ops"] == 0 and not story["itemsUsed"] and not story["content"]["questBattles"]
           and not story["content"]["instanceContent"] and not d.get("override") and not d.get("previousBuildDisagreements")
           and not any(definition["items"][k] for k in ("eventItems", "eventItemVars", "trade", "tradeScenes"))
           and clips == [v["cutsceneId"] for v in story["cutscenes"]] == [v["cutsceneId"] for v in definition["cutscenes"]]
           and _fingerprint(ctx, stages) == digest)
    route = list(stages)
    calls = {v["scene"]: v["steps"] for v in raw["scenes"]}
    {69936: _flight, 70285: _return_to_moon}[q](ctx, route, calls)
    _check(not any(v["block"] for v in route) and not batch.unbound_content(ctx, route))
    return route


def bind(ctx, stages):
    try:
        if ctx.get("id") in _PLANS:
            return _bind(ctx, stages)
    except (ValueError, KeyError, TypeError, AttributeError, IndexError, StopIteration, OSError, OverflowError):
        pass
    return None


def matches_wait(ctx, stage):
    """Recheck the original plan. Never authorize action 60 by its ID alone."""
    from msq_steps import make_steps
    from msq_sites import make_offer, make_report

    try:
        if ctx.get("id") == 69936 and stage.get("seq") == 3 and stage.get("op") == "wait":
            plan = _bind(ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)])
            return json.dumps(stage, sort_keys=True, allow_nan=False) == json.dumps(plan[3], sort_keys=True)
    except (ValueError, KeyError, TypeError, AttributeError, IndexError, StopIteration, OSError, OverflowError):
        pass
    return False
