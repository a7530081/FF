"""Compile unordered TC objectives with one shared counter and one site per target."""

import json
import math
import re

from msq_area_evidence import _check, _one
from msq_sites import _zone_file, validate_site


def _counter(ctx, step, todo):
    local = _one(step["todos"])
    index, qty = todo["index"], todo["qty"]
    if "counters" in step:
        count = _one(step["counters"])
        _check(count["todoIndex"] == index and count["label"] == "client-lua-static")
        key, limit = count["var"], count["max"]
    else:
        # The older HW table stores the counter and placement on the ToDo.
        _check(ctx["lane"] == "hw-2" and len(local["levels"]) == qty and all(
            all(row[k] == hint[k] for k in ("levelId", "levelType", "territoryId", "object", "position"))
            for row, hint in zip(local["levels"], todo["levelDetails"])))
        key, limit = local["counter"], local["counterMax"]
    _check(type(index) is int and 0 <= index < ctx["story"]["objectives"]["todoCount"]
           and index == local["index"] and type(qty) is type(local["qty"]) is type(limit) is int
           and 2 <= qty <= 5 and qty == local["qty"] == limit
           and qty == len(todo["targets"]) == len(todo["levelDetails"])
           and todo["levels"] == [v["levelId"] for v in todo["levelDetails"]]
           and todo["countableNum"] == 255 and not todo["standingBy"]
           and re.fullmatch(r"UI8[A-F][HL]", key))
    # Check the raw ToDo result as well as the definition's copy.
    test = " and ".join([f"not (p2 == {i})" for i in range(index)] + [f"p2 == {index}"])
    hooks = ctx["raw"]["hooks"]
    for method, args in (("GetTodoArgs", [{"expr": f"p1:GetQuest{key}(p0:GetQuestId())"}, qty]),
                         ("IsTodoChecked", [True])):
        call = _one(v for v in hooks[method]["steps"] if v.get("condition") == test)
        _check(call["method"] == "return" and call["args"] == args)
    return key


def _branches(raw, seq, names, qty, counter):
    """Require every target to be available in any order until the shared limit."""
    from msq_steps import _NEGATED, _SEQUENCES

    guard = f"{qty} <= p1:GetQuest{counter}(p0:GetQuestId())"
    repeat_from = qty
    for hook in ("IsAcceptEvent", "IsAnnounce"):
        expected, actual = [], []
        for i, name in enumerate(names):
            branch = [f"not (p3 == {prev})" for prev in names[:i]] + ["p3 == " + name]
            if i < qty:
                expected.append((False, branch + [guard]))
            expected.append((i < qty or hook == "IsAcceptEvent", branch))
        for call in raw["hooks"][hook]["steps"]:
            condition = call.get("condition") or ""
            positive = _NEGATED.sub("", condition)
            labels = _SEQUENCES.findall(positive)
            if not labels:
                _check(not condition and call["method"] == "return" and call["args"] in ([], [False]))
                continue
            if str(seq) not in labels:
                continue
            _check(labels == [str(seq)] and _SEQUENCES.findall(condition).count(str(seq)) == 1)
            terms = [v for v in positive.split(" and ") if v]
            _check(terms and _SEQUENCES.fullmatch(terms[0]) and call["method"] == "return"
                   and len(call["args"]) == 1 and type(call["args"][0]) is bool)
            actual.append((call["args"][0], terms[1:]))
        if hook == "IsAcceptEvent" and actual != expected:
            # Only an initial run may leave after credit. Everyone else
            # must have a matching repeat speech in the next sequence.
            repeat_from = _one(j for j in range(qty)
                               if actual == expected[:2*j] + [v for v in expected[2*j:] if v[0]])
        else:
            _check(actual == expected)
    return repeat_from


def _group(ctx, step, todo, previous, following, counter):
    """Bind the whole listener run, including incidental actors, between steps."""
    raw, dispatch, seq = ctx["raw"], ctx["dispatch"], step["seq"]
    cross = dispatch.get("e28", {}).get("crossCheck")
    sequences = ctx["story"]["objectives"]["sequences"]
    listeners = _one(v["listeners"] for v in sequences if v["seq"] == seq)
    offset = sum(len(v["listeners"]) for v in sequences if v["seq"] < seq)
    group = sorted((v for v in dispatch["interactions"] if v["sequence"] == seq),
                   key=lambda v: v["headScene"])
    qty = todo["qty"]
    if cross:
        names = [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq]
        _check(cross["readable"] is True and not cross.get("conflicts")
               and cross["orderConsistent"] is (not cross["violations"]))
    else:
        _check(ctx["lane"] == "hw-2" and not dispatch["unassignedBranches"] and "counters" not in step)
        names = [v["actor"]["define"] for v in group]
    _check(not dispatch.get("override") and not dispatch.get("previousBuildDisagreements")
           and not any(v["sequence"] == seq for v in dispatch["noScene"])
           and len(set(names)) == len(names) == len(group) == len(step["interactions"])
           == len(listeners) == len({v["id"] for v in listeners}) >= qty)
    for i, (listener, entry, name) in enumerate(zip(listeners, group, names)):
        actor = entry["actor"]
        binding = _one(v for v in step["interactions"] if v["actorId"] == actor["id"])
        _check(actor["listenerRow"] == (offset + i if cross else None) and actor["define"] == name == binding["actorDefine"]
               and raw["defines"][name]["value"] == listener["id"] == actor["id"]
               and raw["defines"][name]["kind"] == listener["kind"] and actor["condition"] == [0, 0]
               and not binding.get("isAcceptConflict") and not entry.get("isAcceptConflict")
               and entry["headScene"] == binding["headScene"] == _one(entry["scenes"])["scene"])
        if i < qty:
            _check(entry["trigger"] == binding["trigger"] and entry["stepType"] == step["type"]
                   and actor["listenerKind"] == ("npc" if step["type"] == "talk" else "eobj")
                   and all(v.get("nextSequenceOnComplete") in (None, following) for v in (entry, binding))
                   and binding.get("scenes", [entry["headScene"]]) == [entry["headScene"]]
                   and entry["completesStep"] is binding["completesStep"] is (not bool(step["areaRows"]))
                   and entry["playPlan"] == binding["playPlan"]
                   == [dict(scene=entry["headScene"], playAfter=None, when=None)]
                   and not any(v.get(k) for v in (entry, binding, entry["scenes"][0])
                               for k in ("offer", "accepted", "reward", "completed", "needsFadeOrZoneMove",
                                         "hasCutscene", "handsOverItems", "tradeItems", "startsQuestBattle")))
            target = todo["targets"][i]
            _check(target["id"] == listener["id"] and target["kind"] == listener["kind"]
                   and target["role"] == listener["role"] and listener["todoIndex"] == todo["index"]
                   and listener["uint8A"] == 1 and target["name"] == listener["name"] == actor["name"]
                   == binding["actorName"] == raw["defines"][name]["name"])
        else:
            _check(listener["role"] == "present" and listener["todoIndex"] == 255
                   and not entry["completesStep"] and not binding["completesStep"])
    repeat_from = _branches(raw, seq, names, qty, counter)

    # Nonempty unassigned handlers may be alternate dialogue or repeat scenes.
    # Accept only proven empty gaps, never consume them as extra interactions.
    earlier = [s["scene"] for v in dispatch["interactions"] if v["sequence"] < seq for s in v["scenes"]]
    later = [s["scene"] for v in dispatch["interactions"] if v["sequence"] > seq for s in v["scenes"]]
    lo, hi = max(earlier), min(later)
    for n, adjacent in ((lo, previous), (hi, following)):
        owner = _one(v for v in dispatch["interactions"] if any(s["scene"] == n for s in v["scenes"]))
        _check(owner["sequence"] == adjacent)
    _check(not cross or not any(v["sequence"] == seq or lo <= v["scene"] <= hi for v in cross["violations"]))
    calls = [v["headScene"] for v in group]
    _check(lo < calls[0] <= calls[-1] < hi and len(set(calls)) == len(calls))
    if repeat_from < qty:
        _check(step["type"] == "talk")
        return _paired(ctx, step, group, qty, following, hi, repeat_from)
    _check(cross)
    for n in range(lo + 1, hi):
        handler = _one(v for v in raw["scenes"] if v["scene"] == n)
        _check(handler["handler"] == f"OnScene{n:05d}")
        if n in calls:
            if not any(v["method"] != "return" for v in handler["steps"]):
                _check(calls.index(n) >= qty and group[calls.index(n)]["scenes"][0]["empty"]
                       and handler["steps"] == [dict(kind="return", method="return", args=[], i=0)])
        else:
            _check(handler["steps"] == [dict(kind="return", method="return", args=[], i=0)]
                   and dict(scene=n, role="empty-handler") in dispatch["unusedScenes"])
    return _single(ctx, step, group, qty, following)


def _single(ctx, step, group, qty, following):
    """Unpinned objects must have identical, unconditional system messages."""
    from msq_steps import _script, _witness
    npc = step["type"] == "talk"
    scenes, messages, speakers = [], [], set()

    def same_message(ctx, seq, entry, binding):
        _check(not npc and binding["pinned"] is False and entry["confidence"] == "order-dp"
               and entry["alignCost"] <= 0 and len(group) > qty and group[qty]["confidence"] == "join")

    for v in group[:qty]:
        actor = v["actor"]["id"]
        n = _one(_witness(ctx, step, "npc" if npc else "eobj", actor, following,
                          area=True, pin_check=same_message))
        _script(ctx, [n])
        calls = _one(h["steps"] for h in ctx["raw"]["scenes"] if h["scene"] == n)
        _check(not any(w.get("condition") for w in calls))
        if npc:
            _check(v["confidence"] in ("order-exact", "join", "speaker-pair"))
            key = _one({w["speakerKey"] for w in calls if w["kind"] == "talk"})
            _check(key and key not in speakers and all(w["actor"] == "target" for w in calls if w["kind"] == "talk"))
            speakers.add(key)
        else:
            _check(len(calls) == 2 and calls[0]["method"] == "SystemTalk" and calls[0]["actor"] == "quest"
                   and calls[0]["args"] == [{"define": calls[0]["textKey"]}, True])
            messages.append(calls)
        scenes.append(n)
    _check(npc or all(row == messages[0] for row in messages))
    return scenes


def _dialogue(ctx, n):
    """Only a single speaking target and unconditional presentation commands."""
    from msq_steps import _script
    _script(ctx, [n])
    calls = _one(v["steps"] for v in ctx["raw"]["scenes"] if v["scene"] == n)
    _check(all(not v.get("condition") and v["kind"] in
               ("talk", "animation", "wait", "turn", "bind", "return") for v in calls))
    return _speech(calls)


def _lead_dialogue(ctx, n, departing=False):
    """Only the client may choose an alternate line for a completed quest."""
    from msq_steps import _script
    _script(ctx, [n])
    raw = ctx["raw"]
    calls = _one(v["steps"] for v in raw["scenes"] if v["scene"] == n)
    if departing:
        walk, pause, fade, end = calls[-5:-1]
        _check([v["method"] for v in (walk, pause, fade, end)] ==
               ["WalkOut", "Wait", "Transparency", "WaitForTransparency"]
               and all(v["actor"] == "target" for v in (walk, fade, end))
               and walk["args"] in ([0, 5, {"define": "MOVE_WALK"}], [0, 6, {"define": "MOVE_RUN"}])
               and pause["actor"] == "quest" and pause["args"] == [10]
               and fade["args"] == [{"define": "TRANS_TYPE_FADE_OUT"}, 30] and not end["args"]
               and not any(v.get("condition") for v in calls))
        calls = calls[:-5] + calls[-1:]
    conditions = {v["condition"] for v in calls if v.get("condition")}
    if conditions:
        guard = _one(v for v in conditions if not v.startswith("not "))
        name, = re.fullmatch(r"p1:IsQuestCompleted\((QST_CHK_\w+)\) == true", guard).groups()
        _check(conditions == {guard, f"not ({guard})"} and raw["defines"][name]["value"] > 0
               and [v["value"] for v in ctx["story"]["questParams"] if v["instruction"] == name]
               == [raw["defines"][name]["value"]]
               and {v.get("condition") for v in calls if v["kind"] == "talk" and v.get("condition")} == conditions
               and all(v["method"] in ("Talk", "PlayActionTimeline", "CancelActionTimeline", "WaitForActionTimeline")
                       for v in calls if v.get("condition")))
    _check(all(v["kind"] in ("talk", "animation", "wait", "turn", "bind", "return") or
               (v["kind"], v["method"], v.get("actor"), v["args"]) == ("camera", "AutoShake", "target", [False])
               for v in calls))
    return _speech(calls)


def _speech(calls):
    lines = [v for v in calls if v["kind"] == "talk"]
    speaker = _one({v["speakerKey"] for v in lines})
    _check(speaker and all(v["method"] == "Talk" and v["actor"] == "target" and v["text"]
                          and v["args"][2] == {"define": v["textKey"]} and f"_{speaker}_" in v["textKey"]
                          for v in lines))
    return speaker, [v["text"] for v in lines], [int(v["textKey"].split("_")[-1]) for v in lines]


def _paired(ctx, step, group, qty, following, hi, repeat_from):
    """Prove the second speech from the same ambient actor on the next sequence.

    The DP table allocates one slot per actor and can misassign these pairs.
    Only a unique ordered run is eligible. Never play both halves consecutively.
    """
    seq, dispatch = step["seq"], ctx["dispatch"]
    listeners = _one(v["listeners"] for v in ctx["story"]["objectives"]["sequences"] if v["seq"] == following)
    later = [v for v in dispatch["interactions"] if v["sequence"] == following]
    later_step = _one(v for v in ctx["definition"]["steps"] if v["seq"] == following)
    joined = any(v["confidence"] == "join" for v in group[:qty])
    if joined or repeat_from:
        _check(not any(v["instruction"].startswith(("EVENTACTION", "EVENT_ACTION"))
                       for v in ctx["story"]["questParams"]))
        for entry in group[:qty]:
            binding = _one(x for x in step["interactions"] if x["actorId"] == entry["actor"]["id"])
            _check(not binding.get("isAcceptPin") and binding["pinned"] is (entry["confidence"] == "join"))
    expected = []
    for entry in group[repeat_from:qty]:
        a = entry["actor"]
        witness = _one(v for v in later if v["actor"]["id"] == a["id"])
        listener = _one(v for v in listeners if v["id"] == a["id"])
        binding = _one(v for v in later_step["interactions"] if v["actorId"] == a["id"])
        _check(entry["confidence"] in ("order-dp", "join") and entry["trigger"] == "talk"
               and entry.get("nextSequenceOnComplete") in (None, following)
               and listener["role"] == "present" and listener["todoIndex"] == 255
               and witness["actor"]["define"] == a["define"] == binding["actorDefine"]
               and witness["actor"]["condition"] == [0, 0] and not binding.get("isAcceptConflict")
               and witness["trigger"] == binding["trigger"] == "talk"
               and witness["completesStep"] is binding["completesStep"] is False
               and witness["headScene"] == binding["headScene"] == _one(witness["scenes"])["scene"])
        key, lines, _ = _dialogue(ctx, witness["headScene"])
        _check(witness["scenes"][0]["speakers"] == [key])
        expected.append((key, lines, witness["headScene"]))
    _check(len({key for key, _, _ in expected}) == qty - repeat_from)
    # Every target head stays inside the same unique run. A speaker join
    # may identify the repeat, but cannot be moved to a different actor.
    first, last = group[0]["headScene"], group[qty - 1]["headScene"]
    handlers = {v["scene"]: v for v in ctx["raw"]["scenes"]}
    candidates = []
    size = 2 * qty - repeat_from
    for start in range(max(0, last - size + 1), min(first, hi - size) + 1):
        window = range(start + repeat_from, start + size)
        if all({op.get("speakerKey") for op in handlers[n]["steps"] if op["kind"] == "talk"}
               == {expected[i // 2][0]} for i, n in enumerate(window)):
            candidates.append(start)
    start = _one(candidates)
    window = range(start, start + size)
    pairs = window[repeat_from::2]
    if repeat_from:
        _departures(ctx, group, listeners, start, repeat_from, window.stop)
    for v in dispatch["interactions"]:
        if any(s["scene"] in window for s in v["scenes"]):
            _check(v["trigger"] == "talk" and len(v["scenes"]) == 1
                   and (v["sequence"] == seq or not v["completesStep"] and
                        (v["sequence"] == 0 or joined and v["sequence"] == seq-1)))
            if v["confidence"] == "join":
                from msq_steps import _hw_speaks
                j = group.index(v)
                _check(repeat_from <= j < qty and v["sequence"] == seq)
                n = pairs[j-repeat_from]
                _check(v["basis"] == ["join:speaker-name"] and v["headScene"] == n+1 and all(
                    _hw_speaks(ctx["raw"], handlers[k], v["actor"]["name"]) for k in (n, n+1)))
            else:
                _check(v["confidence"] == "order-dp")
                if v["sequence"] != seq:
                    owner = _one(s for s in ctx["definition"]["steps"] if s["seq"] == v["sequence"])
                    prior = _one(x for x in owner["interactions"] if x["actorId"] == v["actor"]["id"])
                    _check(not prior.get("pinned") and not prior["completesStep"]
                           and prior["headScene"] == v["headScene"])
    for i, (speaker, repeat, witness) in enumerate(expected):
        n = pairs[i]
        if joined or repeat_from:
            _check(handlers[n+1]["steps"] == handlers[witness]["steps"])
        a, first_lines, left = (_lead_dialogue if joined else _dialogue)(ctx, n)
        b, second_lines, right = _dialogue(ctx, n + 1)
        _check(a == b == speaker and second_lines == repeat and max(left) < min(right))
        # If even the text is the same, the two handlers must agree on all
        # commands except the localized text key. There is no branch to guess.
        if first_lines == second_lines:
            for x, y in zip(handlers[n]["steps"], handlers[n+1]["steps"], strict=True):
                if x["kind"] == "talk":
                    x = dict(x, textKey=y["textKey"], args=[*x["args"][:2], y["args"][2], *x["args"][3:]])
                _check(x == y)
    return [*window[:repeat_from], *pairs]


def _departures(ctx, group, later, start, count, stop):
    """A contiguous series of departing targets bounded by the same pinned bystander."""
    from msq_steps import _hw_speaks
    raw, dispatch = ctx["raw"], ctx["dispatch"]
    before, after = [_one(v for v in dispatch["interactions"] if v["headScene"] == n)
                     for n in (start-1, stop)]
    _check(before["actor"]["id"] == after["actor"]["id"] and after in group
           and before["sequence"] + 1 == after["sequence"]
           and all(not v["completesStep"] and v["confidence"] == "join"
                   and _hw_speaks(raw, raw["scenes"][v["headScene"]], v["actor"]["name"])
                   for v in (before, after)))
    suffix = raw["nativeId"].split("_")[-1]
    keys = [_lead_dialogue(ctx, start+j, departing=True)[0] for j in range(count)]
    stem, = re.fullmatch(r"([A-Z]+)A" + re.escape(suffix), keys[0]).groups()
    _check(count >= 2 and keys == [stem + chr(65+j) + suffix for j in range(count)]
           and all(v["confidence"] == "order-dp" and v["actor"]["id"] not in {x["id"] for x in later}
                   for v in group[:count]))


def _npc_location(ctx, source, row, zone, layer):
    """Check the exact instance even when XDEF only copied a list of candidates."""
    actor, instance, pos = row["enpcBaseId"], row["instanceId"], row["position"]
    script = _one(v for v in ctx["story"]["scriptActors"] if v["id"] == actor)
    point = _one(script["placementCandidates"])
    handler = _one(v for v in row["handlers"] if v["kind"] == "Quest" and v["questId"] == ctx["id"])
    spawn = row["spawn"]
    _check(handler["handlerId"] == ctx["id"] and handler["evidence"] == "client-sheet"
           and source["name"] == row["name"] == script["name"] and source["territoryId"] == zone
           and point["object"] == actor and point["levelType"] == 8
           and point["levelId"] == row["levelRow"]["row"] == instance
           and point["territoryId"] == row["levelRow"]["territory"] == zone
           and math.dist(point["position"], pos) < .01)
    if spawn["policy"] == "standing":
        _check(not spawn["questIds"] and re.fullmatch(r"(QST|PUB)_ENPC_\d{3}(_HANDLER)?", row["layer"]))
    else:
        _check(spawn["policy"] == "quest-gated" and ctx["id"] in spawn["questIds"]
               and re.fullmatch(re.escape(layer) + r"(_\d{3})?", row["layer"]))
    if "table" in source:
        proof = source["table"]
        _check(proof["present"] and proof["listsThisQuest"] and ctx["id"] in proof["questIds"])
    else:
        proof = source["npcTable"]
        _check(proof["status"] == "ok" and proof["territory"] == zone)
        if "instances" in proof:
            _check(proof["ambiguous"] is False and source["levelRow"] is source["position"] is None)
            proof = _one(proof["instances"])
            _check(math.dist(proof["position"], pos) < .01 and proof["instanceId"] == instance
                   and proof["policy"] == spawn["policy"])
            return
    _check(proof["layer"] == row["layer"] and proof["policy"] == spawn["policy"]
           and proof["instanceId"] == source["levelRow"] == instance and math.dist(source["position"], pos) < .01)


def _sites(ctx, step, todo, scenes):
    npc, area = step["type"] == "talk", bool(step["areaRows"])
    kind, sheet = ("npc", "ENpcResident") if npc else ("eobj", "EObj")
    targets = step["targetEnpc" if npc else "targetEobj"]
    _check(not step["targetEobj" if npc else "targetEnpc"] and len(targets) == todo["qty"]
           and (len(step["areaRows"]) == todo["qty"] if area else npc))
    zone = _one({v["territoryId"] for v in todo["levelDetails"]})
    table = json.loads(_zone_file(ctx, zone)[0].read_bytes())
    _check(table["territory"] == zone)
    layer = "QST_" + ctx["story"]["nativeId"].split("_")[0]
    result = []
    for i, (target, hint, scene) in enumerate(zip(todo["targets"], todo["levelDetails"], scenes, strict=True)):
        actor = target["id"]
        source = _one(v for v in targets if v["enpcBaseId" if npc else "eobjId"] == actor)
        row = _one(v for v in table["npcs" if npc else "eobjs"] if v["enpcBaseId" if npc else "eobjBaseId"] == actor)
        instance, pos = row["instanceId"], row["position"]
        _check(target["kind"] == sheet and target["role"] == ("area-target" if area else "target")
               and source.get("role", "target") == target["role"] and source["name"] == target["name"] == row["name"]
               and source.get("todoIndex", todo["index"]) == todo["index"]
               and row["evidence"]["position"] == "client-layout")
        if area:
            link = step["areaRows"][i]
            _check(link["todoIndex"] == todo["index"] and link["territoryId"] == zone
                   and link["levelRow"] == hint["levelId"] != instance and link["position"] == hint["position"]
                   and link["levelType"] == hint["levelType"] == 51 and hint["object"] == 0
                   and math.isfinite(hint["radius"]) and link["radius"] == hint["radius"] > 0
                   and math.dist(pos, hint["position"]) <= hint["radius"])
        else:
            _check(hint["levelType"] == 8 and hint["object"] == actor and hint["levelId"] == instance
                   and math.dist(pos, hint["position"]) < .01)
        if npc:
            _npc_location(ctx, source, row, zone, layer)
        else:
            script = _one(v for v in ctx["story"]["scriptEventObjects"] if v["id"] == actor)
            _check(row["layer"] == layer and script["name"] == row["name"]
                   and ctx["raw"]["defines"][script["instruction"]]["value"] == actor
                   and len(source["levelRows"]) == len(todo["levelDetails"])
                   and all(v["levelRow"] == h["levelId"] and v["levelType"] == 51 and v["eobjObject"] == 0
                           and v["territoryId"] == zone and v["position"] == h["position"] and v["radius"] == h["radius"]
                           for v, h in zip(source["levelRows"], todo["levelDetails"])))
        site = validate_site(ctx, kind, actor, instance, zone, pos, [scene])
        _check(site["scenes"] == [scene] and not site["clips"] and not site["fade"])
        result.append(site)
    _check(len({s["instance"] for s in result}) == len({s["actor"] for s in result}) == todo["qty"])
    return result


def _resolve(ctx, step, following, reason):
    from msq_steps import _qualification

    seq, typ, story = step["seq"], step["type"], ctx["story"]
    definition, dispatch = ctx["definition"], ctx["dispatch"]
    steps = definition["steps"]
    index = _one(i for i, row in enumerate(steps) if row == step)
    items = definition.get("items", definition)
    _check(0 < index < len(steps)-1 and steps[index+1]["seq"] == following and 0 < seq < following <= 255
           and ctx["id"] == story["id"] == definition["questId"] == dispatch["questId"] == ctx["raw"]["questId"]
           and story["nativeId"] == definition["nativeId"] == dispatch["nativeId"] == ctx["raw"]["nativeId"]
           and typ in ("talk", "interact-eobj") and step["kinds"] == [typ]
           and bool(step["areaRows"]) == (reason == "special-objective")
           and not any(step.get(k) for k in ("alsoTypes", "kills", "followAreas", "attunes", "emotes",
               "eventRanges", "eventActionId", "actionIds", "emoteIds", "tradeItems", "questBattleId",
               "standingBy", "eventItem", "dutyClearCfcId", "special"))
           and not story["itemsUsed"] and not story["content"]["questBattles"]
           and not dispatch["eventItemVars"] and not dispatch["questBattleIds"]
           and not items["eventItems"] and not items["eventItemVars"] and not items.get("trade"))
    _qualification(ctx, seq)
    todo = _one(v for v in story["objectives"]["todos"] if v["completesSeq"] == seq)
    counter = _counter(ctx, step, todo)
    scenes = _group(ctx, step, todo, steps[index-1]["seq"], following, counter)
    sites = _sites(ctx, step, todo, scenes)
    return dict(seq=seq, op="talk" if typ == "talk" else "interact", sites=sites, block="", counter=counter)


def resolve(ctx, step, following, reason):
    """Keep uncertain placements, per-target guards and branching scripts closed."""
    if reason in ("objective-quantity", "special-objective") and ctx.get("id") != 66726:
        try:
            return _resolve(ctx, step, following, reason)
        except (ValueError, TypeError, KeyError, AttributeError, IndexError, OSError, OverflowError):
            pass
    return None
