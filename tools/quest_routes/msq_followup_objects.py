"""TC searches with timed objects, repeated NPC dialogue, or an aiming result."""
import json
import math

import msq_area_evidence as area
import msq_batch as batch
from msq_area_evidence import _check, _one
from msq_landing import _digest
from msq_multi import _counter
from msq_object_evidence import _guards
from msq_sites import _zone_file, make_offer, make_report, validate_site


# All four source documents plus the unchanged route. In particular the
# scene guesses alone miss first-time conversations and empty action heads.
_SOURCE = {
    68859: "3e8ff1a1d39b425c2020cbebe0a214d652d115365ac6b88ac3b58bfbbff6b1e5",
    68016: "b4516f291f89e19a1e40a1d22ae6e9ed2a27295fa7a5f3a5444cd7c35f1162b1",
    69905: "ecfff85b32c51186726f4ece47c8c6d32e44d22bebaafc4e3728d80796b33a9f",
    69925: "16a0b339c40397c1905cdda818996f139492685174b53c3bba8c7fcb54a6ceff",
}

# TC EventAction_0_tc.exd column 2. Seconds by row:
# 2=2, 31=2, 41=10, 50=5, 54=5, 72=5. Header matches
# work/codex/lookups/05-event-actions.json. The host enforces time.
_ACTIONS = {68859: [50], 68016: [54], 69905: [2, 41], 69925: [31, 72]}

# Order is Quest listener order after removing ambient actors. Any target
# may be chosen first. Each flag is credited once against GetTodoArgs.
# Base, instance, flag, first scene, event action, speaker/text, later repeat.
_MIXED = {
    68016: (4, 613, (
        (2007852, 6829418, "UI8BL", 14, 54, "武器", None),
        (2007854, 6829420, "UI8BH", 16, 54, "箱子", None),
        (1021508, 6861872, "UI8AL", 22, None, "NAWASHIRO", None))),
    69905: (1, 957, (
        (1037622, 8865403, "UI8BH", 4, None, "QEFIRAZ", 14),
        (2011948, 8945946, "UI8BL", 6, 2, "木箱", None),
        (2011949, 8945947, "UI8CH", 8, 41, "棧橋", None),
        (1037623, 8865404, "UI8AL", 10, None, "DJINALEEL", 15))),
    69925: (1, 958, (
        (1037715, 8865484, "UI8CH", 4, None, "SABINIANUS", 20),
        (1037716, 8865485, "UI8AL", 6, None, "CAESO", 21),
        (1037717, 8865487, "UI8BH", 8, None, "MARCELLINUS", 22),
        (1037718, 8865488, "UI8BL", 10, None, "OCTAVIA", 23),
        (2012062, 9036683, "UI8CL", 12, 31, "收音機", None))),
}


def _empty(calls, n):
    _check(_one(calls[n]) == dict(kind="return", method="return", args=[], i=0))


def _aim(ctx, stages, calls):
    from msq_steps import _objective_listeners, _qualification, _script, _target

    raw, steps, dispatch = ctx["raw"], ctx["definition"]["steps"], ctx["dispatch"]
    _check([s["block"] for s in stages] == ["", "special-objective", "scene-role", ""]
           and [(v["scene"], v["role"]) for v in dispatch["unusedScenes"]] ==
           [(4, "empty-handler"), (9, "system-message"), (11, "talk")])
    for seq in (1, 2):
        _guards(raw, seq, [v["actorDefine"] for v in steps[seq]["interactions"]], ["UI8AL"])
    first = area.resolve(ctx, steps[1], 2, "special-objective")
    a = _one(first["sites"])
    _empty(calls, 4)
    _check(first["op"] == "interact" and (a["actor"], a["instance"], a["scenes"]) == (2009861, 7926539, [5])
           and a["fade"] and not a["clips"] and raw["defines"]["EOBJECT0"]["value"] == a["actor"])
    _qualification(ctx, 2)
    target = _target(ctx, steps[2], "eobj")
    entry = _one(v for v in dispatch["interactions"] if v["sequence"] == 2 and v["completesStep"])
    listeners = _objective_listeners(ctx, 2, entry)
    _check(target[:3] == (2010512, 7980652, 813) and entry["headScene"] == 10
           and listeners[0]["id"] == target[0] and entry["nextSequenceOnComplete"] == 255
           and _one(v["value"] for v in ctx["story"]["questParams"] if v["instruction"] == "SNP0") ==
           raw["defines"]["SNP0"]["value"] == 28)
    # Snipe's result is local. A failed shot cancels. Only the normal
    # zero-argument reply can continue into Urianger's discovery.
    _script(ctx, [9, 11])
    _check([n for n, body in calls.items() for v in body if v["method"] == "Snipe"] == [10]
           and all(any("石板" in v.get("text", "") for v in calls[n]) for n in (9, 11, 15))
           and [v["method"] for v in calls[10]] == ["Visible", "Snipe", "CancelEventScene", "Skip", "return"])
    hide, aim, cancel, skip, done = calls[10]
    failure = "not ret#1 == SNIPE_RESULT_SUCCESS"
    _check(hide["actor"] == "target" and hide["args"] == [{"define": "VISIBLE_HIDE"}]
           and aim["id"] == 1 and aim["kind"] == "minigame"
           and aim["args"] == [{"define": "SNP0"}, {"define": "SNIPE_OPTION_DISABLE_FADE_IN"}]
           and cancel["condition"] == failure and cancel["args"] == done["args"] == []
           and skip["condition"] == f"not ({failure})" and skip["args"] == [{"define": "SKIP_FINALIZE_AUTO_FADEIN"}]
           and not any(v.get("condition") for v in (hide, aim, done)))
    second = validate_site(ctx, "eobj", *target, [9, 10, 11])
    _check(second["fade"] and not second["clips"])
    stages[1] = dict(first, op="wait", sites=[dict(a, scenes=[4, 5], eventAction=50)])
    stages[2] = dict(seq=2, op="interact", block="", sites=[dict(second, snipeScene=10)])


def _listeners(ctx, seq, specs):
    from msq_steps import _NEGATED, _SEQUENCES

    raw = ctx["raw"]
    cross = ctx["dispatch"]["e28"]["crossCheck"]
    group = _one(t["listeners"] for t in ctx["story"]["objectives"]["sequences"] if t["seq"] == seq)
    names = [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq]
    flags = {v[0]: v[2] for v in specs}
    _check(cross["readable"] and not cross["violations"] and not cross.get("conflicts")
           and [v["id"] for v in group] == [raw["defines"][k]["value"] for k in names]
           and [v["id"] for v in group if v["role"] == "area-target"] == list(flags)
           and all(v["todoIndex"] == seq-1 if v["id"] in flags else
                   v["role"] == "present" and v["todoIndex"] == 255 for v in group))
    # NPCs with a repeat speech remain clickable after credit. In both cases
    # IsAnnounce suppresses the marker when this exact target's flag is set.
    repeatable = {v[0] for v in specs if v[-1]}
    for hook in ("IsAcceptEvent", "IsAnnounce"):
        expected, actual = [], []
        for i, (k, v) in enumerate(zip(names, group, strict=True)):
            terms = [f"not (p3 == {p})" for p in names[:i]] + ["p3 == " + k]
            flag = flags.get(v["id"])
            if flag and (hook == "IsAnnounce" or v["id"] not in repeatable):
                expected.append(([False], terms + [f"1 <= p1:GetQuest{flag}(p0:GetQuestId())"]))
            expected.append(([bool(flag) or hook == "IsAcceptEvent"], terms))
        for call in raw["hooks"][hook]["steps"]:
            cond = _NEGATED.sub("", call.get("condition") or "")
            if str(seq) in _SEQUENCES.findall(cond):
                terms = [v for v in cond.split(" and ") if v]
                _check(_SEQUENCES.fullmatch(terms[0]) and call["method"] == "return")
                actual.append((call["args"], terms[1:]))
        _check(actual == expected)


def _mixed(ctx, stages, calls):
    from msq_steps import _qualification, _script

    q = ctx["id"]
    seq, zone, specs = _MIXED[q]
    _qualification(ctx, seq)
    step = ctx["definition"]["steps"][seq]
    todo = _one(t for t in ctx["story"]["objectives"]["todos"] if t["completesSeq"] == seq)
    _check(stages[seq]["block"] == "mixed-objective" and step["kinds"] == ["interact-eobj", "talk"]
           and _counter(ctx, step, todo) == "UI8AH" and todo["qty"] == len(specs))
    _listeners(ctx, seq, specs)
    layer = "QST_" + ctx["story"]["nativeId"].split("_")[0]
    table = json.loads(_zone_file(ctx, zone)[0].read_bytes())
    sites = []
    for spec, target, hint in zip(specs, todo["targets"], todo["levelDetails"], strict=True):
        actor, instance, flag, head, action, key, repeat = spec
        npc = action is None
        base = "enpcBaseId" if npc else "eobjBaseId"
        row = _one(v for v in table["npcs" if npc else "eobjs"] if v[base] == actor)
        src = _one(v for v in step["targetEnpc" if npc else "targetEobj"] if v["enpcBaseId" if npc else "eobjId"] == actor)
        _check(table["territory"] == zone == hint["territoryId"] and row["instanceId"] == instance
               and row["evidence"]["position"] == "client-layout" and target["id"] == actor
               and hint["levelType"] == 51 and hint["object"] == 0 and hint["levelId"] != instance
               and math.dist(row["position"], hint["position"]) <= hint["radius"]
               and target["role"] == src["role"] == "area-target" and src["todoIndex"] == todo["index"]
               and target["name"] == row["name"] == src["name"])
        if npc:
            area._npc(ctx, src, row, layer, zone)
            scenes = [head]
            _check({v["speakerKey"] for v in calls[head] if v["kind"] == "talk" and v["actor"] == "target"} == {key})
            if repeat:
                # Match every line of the later ambient speech. The first
                # encounter is its preceding, longer conversation.
                def keys(n):
                    return [v["textKey"] for v in calls[n] if "textKey" in v]
                _check(keys(head+1) == keys(repeat) and keys(repeat) and keys(head) != keys(repeat))
        else:
            _empty(calls, head)
            scenes = [head, head+1]
            _check(row["layer"] == layer and [v["levelRow"] for v in src["levelRows"]] == todo["levels"]
                   and any(v["kind"] == "system_talk" and key in v["text"] for v in calls[head+1]))
        _script(ctx, [scenes[-1]])
        site = validate_site(ctx, "npc" if npc else "eobj", actor, instance, zone, row["position"], scenes)
        _check(not site["fade"] and not site["clips"] and site["scenes"] == scenes)
        if action:
            site["eventAction"] = action
        sites.append(dict(site, flag=flag))
    stages[seq] = dict(seq=seq, op="mixed", counter="UI8AH", sites=sites, block="")
    if q == 68016:
        # Alisaie asks to wait for Lyse in 23. Lyse returns in 24.
        _script(ctx, [23])
        report = _one(stages[-1]["sites"])
        _check(report["actor"] == ctx["story"]["target"]["id"] == 1019939 and report["scenes"] == [24]
               and _one(v for v in calls[23] if v["kind"] == "talk")["speakerKey"] == "ALISAIE"
               and next(v for v in calls[24] if v["kind"] == "talk")["speakerKey"] == "LYSE")
        stages[-1] = dict(stages[-1], sites=[dict(report, scenes=[23, 24], rewardScene=24)])
    if q == 69925:
        # The second action is care for Flavius, not the radio.
        _empty(calls, 24)
        _script(ctx, [25])
        site = _one(stages[3]["sites"])
        _check((site["kind"], site["actor"], site["instance"], site["scenes"]) == ("npc", 1037719, 8865489, [25])
               and _one(ctx["definition"]["steps"][3]["todos"])["text"] == "照顧弗拉維烏斯"
               and next(v for v in calls[25] if v["kind"] == "talk")["speakerKey"] == "FLAVIUS")
        stages[3] = dict(stages[3], op="wait", sites=[dict(site, scenes=[24, 25], eventAction=72)])


_ERRORS = (ValueError, KeyError, TypeError, AttributeError, IndexError, StopIteration, OSError, OverflowError)


def bind(ctx, stages):
    try:
        q = ctx["id"]
        if q not in _SOURCE:
            return None
        docs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
        raw, story, definition, dispatch = docs
        _check(q == raw["questId"] == story["id"] == definition["questId"] == dispatch["questId"]
               and "xdef-" + ctx["lane"] == definition["lane"] and _digest(docs + [stages]) == _SOURCE[q])
        acts = [v for v in story["questParams"] if v["instruction"].startswith("EVENTACTION")]
        _check(acts == [dict(instruction=f"EVENTACTION{i}", value=n) for i, n in enumerate(_ACTIONS[q])]
               and [raw["defines"][v["instruction"]]["value"] for v in acts] == _ACTIONS[q])
        route = list(stages)
        calls = {v["scene"]: v["steps"] for v in raw["scenes"]}
        (_aim if q == 68859 else _mixed)(ctx, route, calls)
        _check(not any(v["block"] for v in route) and not batch.unbound_content(ctx, route))
        return route
    except _ERRORS:
        return None


def _matches(ctx, stage, op, index):
    from msq_steps import make_steps

    try:
        if stage.get("op") == op and stage.get("seq") == index:
            route = bind(ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)])
            return route is not None and json.dumps(route[index], sort_keys=True) == json.dumps(stage, sort_keys=True, allow_nan=False)
    except _ERRORS:
        pass
    return False


def matches_snipe(ctx, stage):
    return ctx.get("id") == 68859 and _matches(ctx, stage, "interact", 2)


def matches_wait(ctx, stage):
    index = {68859: 1, 69925: 3}.get(ctx.get("id"))
    return index is not None and _matches(ctx, stage, "wait", index)


def matches_mixed(ctx, stage):
    q = ctx.get("id")
    return q in _MIXED and _matches(ctx, stage, "mixed", _MIXED[q][0])
