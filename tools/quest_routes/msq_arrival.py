"""A territory-change hook plus a unique movie is an arrival, never a duty clear."""
import math
import re

LISTENER = 5020000
TERRITORY = "TERRITORYTYPE0"
_MOVIE = frozenset("""
    BeginCutScene PlayCutScene EndCutScene EnableSceneSkip DisableSceneSkip ResetSkip Skip
    PlayBGM StopEventBGM ContinueEventBGM ChangeBGMVolume Dismount Wait Zoom return
""".split())


def resolve(ctx, step, following, reason):
    if reason != "objective-unknown" or step.get("kinds") != ["zone-arrival"]:
        return None
    try:
        return _arrival(ctx, step, following)
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, OverflowError):
        return None


def _arrival(ctx, step, following):
    from msq_steps import _need, _one, _qualification

    why = "arrival"
    seq = step["seq"]
    story, raw, dispatch = ctx["story"], ctx["raw"], ctx["dispatch"]
    _qualification(ctx, seq)
    _need(step["type"] == "unknown" and following > seq and not any(step.get(k) for k in (
        "alsoTypes", "kills", "attunes", "emotes", "tradeItems", "eventActionId", "actionIds",
        "emoteIds", "eventItem", "followAreas", "questBattleId", "dutyClearCfcId", "special")), why)

    # The special listener is also used for duties. Require the actual TC territory
    # hook and a single level marker. Its radius is a map hint, not a range trigger.
    todo = _one(step["todos"], why)
    marker = _one(step["areaRows"], why)
    target = _one((t for t in story["objectives"]["todos"] if t["completesSeq"] == seq), why)
    detail = _one(target["levelDetails"], why)
    zone, level = marker["territoryId"], marker["levelRow"]
    _need(all(type(v) is int and v > 0 for v in (zone, level)) and len(marker["position"]) == 3
          and all(math.isfinite(v) for v in marker["position"]), why)
    param = _one(story["content"]["territoryParams"], why)
    _need(param["instruction"] == TERRITORY and param["territoryId"] == zone == raw["defines"][TERRITORY]["value"]
          and [p["value"] for p in story["questParams"] if p["instruction"] == TERRITORY] == [zone]
          and todo["index"] == marker["todoIndex"] == target["index"] and target["qty"] == todo["qty"] == 1
          and target["levels"] == [level] and detail["levelId"] == level and not detail["object"]
          and marker["levelType"] == 51 and marker["evidence"] == "client-sheet"
          and all(marker[k] == detail[k] for k in ("territoryId", "position", "levelType", "radius"))
          and _one(target["targets"], why)["id"] == LISTENER and not target["standingBy"], why)
    actors = _one((v["listeners"] for v in story["objectives"]["sequences"] if v["seq"] == seq), why)
    listener = _one((a for a in actors if a["role"] != "present"), why)
    _need(listener["id"] == LISTENER and listener["kind"] == "special" and listener["uint8A"] == 15
          and listener["todoIndex"] == todo["index"] and not _one(step["counters"], why)["max"], why)
    branch = _one((a for a in raw["hooks"]["IsAcceptEvent"]["steps"] if
                   re.fullmatch(r"(?:not \(p1:GetQuestSequence\(p0:GetQuestId\(\)\) == SEQ_\d+\) and )*"
                                rf"p1:GetQuestSequence\(p0:GetQuestId\(\)\) == SEQ_{seq} and p3 == BASE_ID_TERRITORY_TYPE",
                                a.get("condition") or "")), why)
    _need(branch["method"] == "return" and branch["args"] == [True], why)

    src = _one((v for v in step["interactions"] if v["actorId"] == LISTENER), why)
    hit = _one((v for v in dispatch["interactions"] if v["sequence"] == seq and v["actor"]["id"] == LISTENER), why)
    cross = dispatch["e28"]["crossCheck"]
    _need(cross["readable"] is True and cross["orderConsistent"] is True and not cross.get("conflicts")
          and not cross.get("violations") and not dispatch.get("override") and not dispatch.get("previousBuildDisagreements")
          and hit["actor"]["condition"] == [0, 0] and hit["actor"]["listenerKind"] == "duty"
          and src["trigger"] == hit["trigger"] == "duty-entry"
          and not any(v.get("completesStep") for v in step["interactions"]), why)
    scene = _one(hit["scenes"], why)
    n = scene["scene"]
    _need(src["headScene"] == hit["headScene"] == n and src["scenes"] == [n] and n > 0
          and scene["role"] == "cutscene" and scene["isCutscene"] and not scene["hasFade"]
          and not scene["fadeOutWithoutFadeIn"] and scene["returns"] == [{"cond": None, "args": "[]"}]
          and all(v["playPlan"] == [{"scene": n, "playAfter": None, "when": None}]
                  and not (v.get("handsOverItems") or v.get("startsQuestBattle") or v.get("needsFadeOrZoneMove")
                           or v.get("isAcceptConflict")) for v in (src, hit)), why)
    # A derived slot needs independent, adjacent lower and upper sequence owners.
    owners = [(c["scene"], v["sequence"]) for v in dispatch["interactions"] for c in v["scenes"]]
    _need([j for num, j in owners if num == n] == [seq]
          and (src["confidence"] == hit["confidence"] == "order-exact" and src["pinned"] is True or
               src["confidence"] == hit["confidence"] == "order-dp" and
               (n - 1, seq - 1) in owners and (n + 1, following) in owners), why)
    script = _one((s for s in raw["scenes"] if s["scene"] == n), why)
    calls = script["steps"]
    methods = [c["method"] for c in calls]
    _need(script["handler"] == f"OnScene{n:05d}" and set(methods) <= _MOVIE
          and not any(c.get("condition") for c in calls) and methods.count("return") == 1
          and methods[-1] == "return" and calls[-1]["args"] == []
          and methods.count("BeginCutScene") == methods.count("EndCutScene") == 1
          and methods.index("BeginCutScene") < methods.index("PlayCutScene")
          and max(i for i, m in enumerate(methods) if m == "PlayCutScene") < methods.index("EndCutScene")
          and not any(c["args"] for c in calls if c["method"] == "Dismount"), why)
    movies = [c["args"][0]["define"] for c in calls if c["method"] == "PlayCutScene"]
    _need(movies and scene["cutscenes"] == [{"define": v, "id": raw["defines"][v]["value"]} for v in movies], why)
    return dict(seq=seq, op="arrival", block="", sites=[dict(kind="arrival", actor=LISTENER,
                instance=level, territory=zone, position=marker["position"], scenes=[n], clips=[n], fade=False)])
