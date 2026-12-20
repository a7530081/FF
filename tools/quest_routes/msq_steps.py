"""Compile only witnessed linear MSQ objectives from the existing TC tables.

Each intermediate sequence is retained, even after a closed objective. The
runtime must never skip a closed step to reach a later operation or reward.
"""
import math
import re

from msq_sites import validate_site


class _Stop(ValueError):
    pass


def _need(ok, code):
    if not ok:
        raise _Stop(code)


def _one(rows, code):
    items = list(rows)
    _need(len(items) == 1, code)
    return items[0]


def _positive(x):
    return type(x) is int and x > 0


def _blocked(seq, reason):
    return dict(seq=seq, op="blocked", sites=[], block=reason)


# Unknown script classes are closed. Even a statement that returns [] can
# start an external task, launch a menu, affect state, warp or end a scene.
_PRESENTATION = frozenset("""
    turn animation visibility bind spawn walk_in walk_out camera wait
    event_picture gaze skip_control fade screen_image sound vfx bgm log_message
    talk system_talk talk_close position cutscene_begin cutscene cutscene_end
    return
""".split())
_STOPS = {
    "menu": "scene-choice", "yes_no": "scene-choice", "scene_end": "scene-cancel",
    "quest_progress": "scene-progress", "trade": "delivery", "yes_no_battle": "quest-battle",
    "quest_effect": "quest-effect", "sequential": "sequential", "minigame": "minigame",
    "work": "scene-work", "gimmick": "gimmick", "mount": "mount", "jmp": "scene-branch",
}
_SEQUENCES = re.compile(r"p1:GetQuestSequence\(p0:GetQuestId\(\)\) == SEQ_(\w+)")
_NEGATED = re.compile(r"not \(" + _SEQUENCES.pattern + r"\)")


def _qualification(ctx, seq):
    # Decode only an explicit test on the current sequence. A condition on
    # the final report is the responsibility of the report/host gate.
    hook = ctx["raw"].get("hooks", {}).get("IsQualified", {})
    for call in hook.get("steps", ()):
        if call.get("method") != "return" or (call.get("args") == [] or call.get("args", [None])[0] is True):
            continue
        condition = _NEGATED.sub("", call.get("condition", ""))
        tests = _SEQUENCES.findall(condition)
        if len(tests) == 1 and tests[0] in ("OFFER", "FINISH", "0", "255"):
            continue
        if len(tests) == 1 and tests[0].isdigit() and int(tests[0]) != seq:
            continue
        for arg in call.get("args", []):
            if isinstance(arg, dict) and arg.get("define") in {
                "QUALIFICATION_EQUIP", "QUALIFICATION_MOUNT", "QUALIFICATION_STATUS",
                "QUALIFICATION_GUARD", "QUALIFICATION_ITEM",
            }:
                raise _Stop(arg["define"].lower().replace("_", "-"))
        raise _Stop("qualification")


def _target(ctx, step, kind):
    seq = step["seq"]
    todo = _one((v for v in ctx["story"]["objectives"]["todos"] if v["completesSeq"] == seq),
                "objective-count")
    row = _one(step["todos"], "objective-count")
    _need(row["index"] == todo["index"] and row["qty"] == todo["qty"] == 1
          and type(row["qty"]) is int and type(todo["qty"]) is int, "objective-quantity")
    target = _one(todo["targets"], "objective-target")
    level = _one(todo["levelDetails"], "placement-count")
    actor, instance, zone = target["id"], level["levelId"], level["territoryId"]
    actor_type, level_type = ("ENpcResident", 8) if kind == "npc" else ("EObj", 45)
    _need(all(_positive(v) for v in (actor, instance, zone)) and
          target["kind"] == actor_type and target["role"] == "target" and
          todo["levels"] == [instance] and level["levelType"] == level_type and
          level["object"] == actor, "objective-position")

    if kind == "npc":
        _need(not step.get("targetEobj"), "mixed-targets")
        source = _one(step["targetEnpc"], "target-count")
        _need(source["enpcBaseId"] == actor, "npc-target")
        placement = source
    else:
        _need(not step.get("targetEnpc"), "mixed-targets")
        source = _one(step["targetEobj"], "target-count")
        _need(source["eobjId"] == actor, "object-target")
        placement = _one(source["levelRows"], "object-count")
        _need(placement["eobjObject"] == actor and placement["levelType"] == level_type, "object-target")
    _need(source.get("role", "target") == "target" and source.get("todoIndex", row["index"]) == row["index"],
          "objective-role")
    _need(placement["levelRow"] == instance and placement["territoryId"] == zone, "placement-id")
    here, there = level["position"], placement["position"]
    _need(len(here) == len(there) == 3 and all(type(v) in (int, float) for v in (*here, *there))
          and math.dist(here, there) < .01, "placement-position")
    return actor, instance, zone, here


def _listener_pin(ctx, seq, entry, source):
    """A candidate alone cannot prove an interaction.

    Reconstruct all positive actor branches for this sequence independently
    from the decoded hook. Require an exact, contiguous, unique local mapping,
    also consistent with the compiler's cross-check. No script is evaluated.
    """
    dispatch = ctx["dispatch"]
    cross = dispatch.get("e28", {}).get("crossCheck", {})
    _need(entry["confidence"] == "order-dp" and cross.get("readable") is True and
          cross.get("orderConsistent") is True and cross.get("violations") == [] and
          not any(v["sequence"] == seq for v in dispatch.get("noScene", [])), "scene-unbound")
    branches = []
    for call in ctx["raw"]["hooks"].get("IsAcceptEvent", {}).get("steps", ()):
        if call["method"] != "return" or call.get("args") != [True]:
            continue
        match = _NEGATED.sub("", call.get("condition", ""))
        if _SEQUENCES.findall(match) != [str(seq)]:
            continue
        terms = [v for v in match.split(" and ") if v and not re.fullmatch(r"not \(p3 == \w+\)", v)]
        _need(len(terms) == 2 and _SEQUENCES.fullmatch(terms[0]) and
              re.fullmatch(r"p3 == (?:ACTOR|EOBJECT)\d+", terms[1]), "scene-conditional")
        branches.append(terms[1][6:])
    ordered = sorted((a for a in dispatch["interactions"] if a["sequence"] == seq),
                     key=lambda a: a["headScene"])
    calls = [v["scene"] for a in ordered for v in a["scenes"]]
    _need(branches and len(set(branches)) == len(branches) and
          branches == [v["actor"]["define"] for v in ordered] ==
          [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq] and
          calls == list(range(calls[0], calls[-1] + 1)), "scene-unbound")
    # Do not step across an uncovered nonempty handler at a group boundary.
    used = [s["scene"] for a in dispatch["interactions"] for s in a["scenes"]]
    lo = max((v for v in used if v < calls[0]), default=-1)
    hi = min((v for v in used if v > calls[-1]), default=65536)
    for scene in ctx["raw"]["scenes"]:
        if lo < scene["scene"] < hi and scene["scene"] not in calls:
            _need(all(op["method"] == "return" and op.get("args") == [] and not op.get("condition")
                      for op in scene["steps"]), "scene-gap")
    _need(source.get("actorDefine") == entry["actor"]["define"] and source.get("pinned") is False,
          "scene-unbound")


def _witness(ctx, step, kind, actor, following):
    seq, dispatch = step["seq"], ctx["dispatch"]
    _need(dispatch, "scene-index")
    entry = _one((v for v in dispatch["interactions"] if v["sequence"] == seq
                  and v.get("completesStep") is True), "scene-target-count")
    source = _one((v for v in step["interactions"] if v.get("completesStep") is True),
                  "definition-target-count")
    a = entry["actor"]
    _need(a["id"] == actor == source["actorId"] and a["listenerKind"] == kind and
          a["condition"] == [0, 0] and source.get("actorDefine", a["define"]) == a["define"],
          "listener")
    definition = ctx["raw"]["defines"].get(a["define"])
    _need(definition and definition["value"] == actor and definition["kind"] ==
          ("ENpcResident" if kind == "npc" else "EObj"), "actor-define")
    _need(entry["stepType"] == step["type"] and entry["trigger"] == source["trigger"]
          and entry["trigger"] in (("talk",) if kind == "npc" else ("interact-eobj", "eobj-interact")),
          "event-trigger")
    _need(entry.get("nextSequenceOnComplete", following) == following ==
          source.get("nextSequenceOnComplete", following), "next-sequence")
    _need(not source.get("isAcceptConflict"), "listener-conflict")
    for binding in (entry, source):
        _need(not binding.get("handsOverItems") and not binding.get("tradeItems"), "delivery")
        _need(not binding.get("startsQuestBattle"), "quest-battle")

    scenes = [scene["scene"] for scene in entry["scenes"]]
    _need(scenes and scenes[0] == entry["headScene"] == source["headScene"]
          and scenes == source.get("scenes", scenes) and scenes == [v["scene"] for v in entry["playPlan"]]
          and entry["playPlan"] == source["playPlan"] and
          all(p.get("playAfter") == (None if i == 0 else scenes[i-1]) and
              (p.get("when") is None or i > 0 and p["when"].get("op") == "any" and
               p["when"].get("returnIndex") is None and p["when"].get("value") is None)
              for i, p in enumerate(entry["playPlan"])),
          "scene-order")
    _need(all(sum(v["scene"] == n for i in dispatch["interactions"] for v in i["scenes"]) == 1
              for n in scenes), "scene-reused")
    _need(not any(v.get("handsOverItems") or v.get("startsQuestBattle") or
                  v["role"] not in ("talk", "system-message", "cutscene", "scene")
                  for v in entry["scenes"]), "scene-role")
    _need(all(v.get("returns") == [{"cond": None, "args": "[]"}] for v in entry["scenes"]),
          "scene-reply")
    _need(source.get("confidence") == entry["confidence"], "scene-evidence")
    if source.get("pinned") is not True and entry["confidence"] not in ("join", "order-exact", "speaker-pair"):
        _listener_pin(ctx, seq, entry, source)
    return scenes


def _script(ctx, scenes):
    for n in scenes:
        script = _one((h for h in ctx["raw"]["scenes"] if h["scene"] == n), "scene-id")
        calls = script["steps"]
        _need(calls and script["handler"] == f"OnScene{n:05d}", "scene-handler")
        reply = _one((op for op in calls if op["method"] == "return"), "scene-reply")
        _need(reply is calls[-1] and reply["args"] == [] and not reply.get("condition"),
              "scene-reply")
        for op in calls:
            kind = op["kind"]
            _need(kind in _PRESENTATION, _STOPS.get(kind, "scene-action"))
            _need(op["method"] not in ("LoadMovePosition", "ContinueEventBGMUntilWarp"),
                  "scene-movement")
        _need(any(v["kind"] in ("talk", "system_talk", "cutscene") for v in calls), "scene-empty")


def _compile(ctx, step, following):
    seq, typ = step["seq"], step["type"]
    _need(ctx["id"] != 66726, "dedicated-escort")
    if (ctx["id"], seq) in {(67116, 1), (67116, 2), (67116, 3), (67119, 1), (67119, 2)}:
        raise _Stop("journey-required")
    if (ctx["id"], seq) in {(68054, 2), (70454, 2)}:
        raise _Stop("scene-movement")
    if (ctx["id"], seq) == (70413, 1):
        raise _Stop("scene-branch")
    if ctx["id"] == 65965:
        raise _Stop("oath-object")
    _qualification(ctx, seq)
    if typ not in ("talk", "interact-eobj"):
        raise _Stop(typ if typ in {
            "instance-entry", "kill", "wait-at-location", "deliver-item", "quest-battle",
            "investigate", "use-emote", "enter-area", "station-proof", "content-result",
            "instance-result", "quest-battle-result",
        } else "objective-unknown")
    _need(not step.get("alsoTypes") and (not step.get("kinds") or step["kinds"] == [typ]),
          "mixed-objective")
    _need(not any(step.get(k) for k in ("kills", "areaRows", "followAreas", "attunes", "emotes",
              "eventActionId", "actionIds", "emoteIds", "tradeItems", "questBattleId",
              "eventItem", "dutyClearCfcId", "special")), "special-objective")
    kind, op = ("npc", "talk") if typ == "talk" else ("eobj", "interact")
    actor, instance, zone, pos = _target(ctx, step, kind)
    scenes = _witness(ctx, step, kind, actor, following)
    _script(ctx, scenes)
    site = validate_site(ctx, kind, actor, instance, zone, pos, scenes)
    return dict(seq=seq, op=op, sites=[site], block="")


def make_steps(ctx):
    """Return each intermediate objective in order, closed on missing evidence."""
    definition, data, story = ctx["definition"], ctx["dispatch"], ctx["story"]
    rows = definition["steps"]
    seqs = [row["seq"] for row in rows]
    _need(all(type(n) is int and 0 <= n <= 255 for n in seqs) and seqs == sorted(set(seqs))
          and len(seqs) >= 2 and seqs[0] == 0 and seqs[-1] == 255, "invalid-steps")
    _need(definition["questId"] == ctx["id"] == story["id"] == ctx["raw"]["questId"] and
          definition["nativeId"] == story["nativeId"] == ctx["raw"]["nativeId"] and
          (not data or (data["questId"] == ctx["id"] and data["nativeId"] == story["nativeId"])),
          "source-id")
    result = []
    for step, following in zip(rows[1:-1], seqs[2:], strict=True):
        try:
            result.append(_compile(ctx, step, following))
        except _Stop as exc:
            result.append(_blocked(step["seq"], str(exc)))
        except (ValueError, TypeError, KeyError, AttributeError, OSError, IndexError, OverflowError) as exc:
            # Propagate a stable, non-sensitive validator code, never path data.
            code = str(exc) if re.fullmatch("site-[a-z-]+", str(exc)) else "objective-data"
            result.append(_blocked(step["seq"], code))
    return result
