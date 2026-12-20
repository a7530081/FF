"""Two listeners on one objective: departure is transport, destination arrival advances.

A generated dispatch can associate the first film with the NPC even though the
native territory hook comes first. Match both listener rows, the two return
signatures and the actual source and destination layouts. Never infer a win.
"""
import re

import msq_landing
from msq_sites import validate_site

# Reviewed, adjacent arrival / gate slots, plus optional confirmed post-reward warp.
# Scoped by sheet event, not by a generic NPC name or the first free scene slot.
_PASSAGES = {
    # quest: (source actor, gate instance, destination marker, movie, final warp scene)
    68008: (1020463, 6843417, 6997879, 1403, None),
    68860: (1028303, 7944369, 7928649, 2002, None),
    70401: (1046686, 10312697, 10312801, 3274, None),
    70407: (1046542, 10261501, 10284568, 3280, 15),
    70469: (1048053, 10412983, 10413036, 3356, 11),
}
_LISTENER = 5020000
_MOVIE_CALLS = frozenset("""
    BeginCutScene PlayCutScene EndCutScene EnableSceneSkip DisableSceneSkip
    Skip ResetBGM ChangeBGMVolume PlayBGM PlayBGMWithVolume StopEventBGM Wait return
""".split())
_GATE_CALLS = frozenset("""
    FadeOut WaitForFade Skip ChangeBGMVolume Wait LastingBGM PlayBGMWithVolume
    ContinueEventBGM YesNo Talk TurnTo WaitForTurn LookAt PlayActionTimeline return
""".split())


def _check(condition):
    if not condition:
        raise ValueError("unverified passage")


def _handler(raw, n, allowed):
    scene, = (row for row in raw["scenes"] if row["scene"] == n)
    _check(scene["handler"] == f"OnScene{n:05d}" and
           all(c["method"] in allowed and not c.get("condition") for c in scene["steps"]))
    return scene["steps"]


def _pair(ctx, step, seq, actor, movie):
    raw, d = ctx["raw"], ctx["dispatch"]
    cross = d["e28"]["crossCheck"]
    entries = [e for e in d["interactions"] if e["sequence"] == seq]
    gate, = (e for e in entries if e["actor"]["id"] == actor)
    symbol = gate["actor"]["define"]
    _check(cross["readable"] and cross["orderConsistent"] and not cross["violations"]
           and not cross.get("conflicts") and not d.get("override") and not d.get("previousBuildDisagreements")
           and [r["actorDefine"] for r in cross["listenerOrder"] if r["sequence"] == seq][:2]
           == ["BASE_ID_TERRITORY_TYPE", symbol] and raw["defines"][symbol]["value"] == actor
           and gate["trigger"] == "talk" and gate["actor"]["condition"] == [0, 0]
           and not any(e.get("completesStep") or e.get("handsOverItems") or e.get("startsQuestBattle")
                       for e in entries + step["interactions"]))
    # Exact sequence hook, plus the client-territory guard present in the later scripts.
    prefix = r"(?:not \(p1:GetQuestSequence\(p0:GetQuestId\(\)\) == SEQ_\d+\) and )*"
    event = rf"p1:GetQuestSequence\(p0:GetQuestId\(\)\) == SEQ_{seq} and p3 == BASE_ID_TERRITORY_TYPE"
    suffix = r"(?: and p2 == OBJ_KIND_PC and p0:GetCurrentTerritoryType\(\) == TERRITORYTYPE0)?"
    hook, = (c for c in raw["hooks"]["IsAcceptEvent"]["steps"]
             if re.fullmatch(prefix + event + suffix, c.get("condition") or ""))
    _check(hook["method"] == "return" and hook["args"] == [True])

    first = entries[0]
    intro, = first["scenes"]
    n = intro["scene"]
    primary = step["interactions"][0]
    explicit = first["actor"]["id"] == _LISTENER
    _check(first["actor"]["id"] == primary["actorId"] and first["actor"]["id"] in (_LISTENER, actor)
           and first["headScene"] == primary["headScene"] == n and primary["pinned"] is True
           and first["confidence"] == primary["confidence"] == "order-exact"
           and intro["isCutscene"] and intro["role"] == "cutscene" and intro["returns"] == [{"cond":None,"args":"[]"}]
           and not intro["hasFade"] and primary["playPlan"] == first["playPlan"] ==
           [{"scene":n, "playAfter":None, "when":None}])
    owners = [(e["sequence"], e["actor"]["id"], p["scene"]) for e in d["interactions"]
              for p in e.get("playPlan", ()) if p["scene"] in (n, n+1)]
    if explicit:
        _check(first["trigger"] == "duty-entry" and gate["headScene"] == n+1 and
               owners == [(seq, _LISTENER, n), (seq, actor, n+1)])
    else:
        _check(owners == [(seq, actor, n)] and
               [v["role"] for v in d["unusedScenes"] if v["scene"] == n+1] in (["fade-transition"], ["other"]))

    calls = _handler(raw, n, _MOVIE_CALLS)
    _check([v["method"] for v in calls if v["method"] in ("BeginCutScene", "PlayCutScene", "EndCutScene", "return")]
           == ["BeginCutScene", "PlayCutScene", "EndCutScene", "return"] and calls[-1]["args"] == [])
    play, = (c for c in calls if c["method"] == "PlayCutScene")
    ref, = play["args"]
    key = ref["define"]
    _check(play["cutsceneIds"] == [movie] and raw["defines"][key]["value"] == movie
           and intro["cutscenes"] == [dict(define=key,id=movie)] and
           [v["cutsceneId"] for v in ctx["story"]["cutscenes"] if v["instruction"] == key] == [movie])
    calls = _handler(raw, n+1, _GATE_CALLS)
    prompt = [v for v in calls if v["method"] == "YesNo"]
    if prompt:
        question, = prompt
        _check(question["args"][0]["define"].startswith("TEXT_" + raw["nativeId"].upper() + "_"))
        expected = [{"result": question["id"]}]
    else:
        _check([c["method"] for c in calls[:2]] == ["FadeOut", "WaitForFade"])
        expected = [True]
    _check([c["args"] for c in calls if c["method"] == "return"] == [expected, []])
    return n


def _route(ctx, stages, i):
    from msq_steps import _qualification

    actor, instance, level, movie, final_warp = _PASSAGES[ctx["id"]]
    story, raw = ctx["story"], ctx["raw"]
    step = ctx["definition"]["steps"][i]
    seq = step["seq"]
    _qualification(ctx, seq)
    _check(seq == stages[i]["seq"] == 2 and step["type"] == "unknown" and
           step.get("kinds") == ["talk", "zone-arrival"] and step["alsoTypes"] == ["talk"] and
           not any(step.get(k) for k in ("kills","attunes","emotes","tradeItems","eventActionId","actionIds",
                       "emoteIds","eventItem","followAreas","questBattleId","dutyClearCfcId","special")))
    param, = story["content"]["territoryParams"]
    marker, = step["areaRows"]
    objective, = (t for t in story["objectives"]["todos"] if t["completesSeq"] == seq)
    detail, = objective["levelDetails"]
    item, = step["todos"]
    count, = step["counters"]
    zone = param["territoryId"]
    _check(param["instruction"] == "TERRITORYTYPE0" and zone == raw["defines"]["TERRITORYTYPE0"]["value"]
           and [p["value"] for p in story["questParams"] if p["instruction"] == "TERRITORYTYPE0"] == [zone]
           and marker["territoryId"] == zone and marker["levelRow"] == detail["levelId"] == level
           and marker["levelType"] == 51 and detail["object"] == 0 and marker["evidence"] == "client-sheet"
           and all(marker[k] == detail[k] for k in ("territoryId","position","radius","levelType"))
           and item["qty"] == objective["qty"] == 1 and not objective["standingBy"] and objective["levels"] == [level]
           and objective["index"] == count["todoIndex"] == marker["todoIndex"] == item["index"] and
           count["var"] == "UI8AL" and count["max"] == 0 and objective["countableNum"] == 255)
    group, = (g for g in story["objectives"]["sequences"] if g["seq"] == seq)
    active = [a for a in group["listeners"] if a["role"] != "present"]
    _check([(a["id"],a["uint8A"],a["todoIndex"]) for a in active] ==
           [(_LISTENER,15,item["index"]), (actor,1,item["index"])] and
           [(a["id"],a["role"]) for a in objective["targets"]] ==
           [(_LISTENER,"content-result"),(actor,"area-target")])
    n = _pair(ctx, step, seq, actor, movie)
    contact, = (a for a in story["scriptActors"] if a["id"] == actor)
    place, = contact["placementCandidates"]
    following, = stages[i+1]["sites"]
    _check(place["object"] == actor and place["levelType"] == 8 and place["levelId"] == instance
           and place["territoryId"] != zone and place["territoryId"] == stages[i-1]["sites"][0]["territory"]
           and following["territory"] == zone)
    gate = validate_site(ctx,"npc",actor,instance,place["territoryId"],place["position"],[n+1])
    gate["move"] = msq_landing.landing(ctx,zone,target=following["position"],marker=detail)
    arrival = dict(kind="arrival",actor=_LISTENER,instance=level,territory=zone,position=marker["position"],
                   scenes=[n],clips=[n],fade=False)
    result = list(stages)
    result[i] = dict(seq=seq,op="arrival",block="",sites=[arrival],departure=gate)
    if final_warp is not None:
        # These two returns explicitly keep the BGM until a warp on reward
        # success. The second landing is by the subsequent quest issuer.
        last = result[-1]
        site, = last["sites"]
        handler, = (r for r in raw["scenes"] if r["scene"] == final_warp)
        reward, done, warp = [v for v in handler["steps"]
                              if v["method"] in ("QuestReward", "QuestCompleted", "ContinueEventBGMUntilWarp")]
        _check(last["op"] == "complete" and site["scenes"] == [final_warp] and site["territory"] == zone
               and [reward["method"],done["method"],warp["method"]] ==
               ["QuestReward","QuestCompleted","ContinueEventBGMUntilWarp"]
               and done["condition"] == warp["condition"] == f"ret#{reward['id']}")
        result[-1] = dict(last,sites=[dict(site,move=msq_landing.exit_landing(ctx,zone))])
    return result


def resolve(ctx, stages, i):
    if ctx["id"] not in _PASSAGES:
        return None
    try:
        return _route(ctx, stages, i)
    except (ValueError, TypeError, KeyError, AttributeError, IndexError, OSError, OverflowError):
        return None
