"""Reviewed NPC interactions with a complete listener window or a misaligned ambient talk."""

from msq_area_evidence import _check, _one
from msq_single_contact import _announce
from msq_sites import make_offer, make_report, validate_site


# Native handler, target, Level instance, territory, ordered scenes, movie row
# and, for a displaced contact, reviewed lead-in speaker and text numbers.
_CONTACTS = {
    (67194, 1): ("HeaVna609_01658", 1012419, 5864038, 478, (4,), 1021),
    (67197, 2): ("HeaVna612_01661", 1012380, 5853388, 418, (7,), None),
    (67693, 2): ("HeaVnb102_02157", 1011935, 5810995, 398, (5,), None),
    (69217, 1): ("LucKmg109_03681", 1027549, 7796144, 820, (12, 13), 2193, ("CHADDEN", [70, 71])),
    (69597, 3): ("LucKmk104_04061", 1036351, 8659260, 402, (18, 19), 2481),
}


def _movie(ctx, n, clip):
    raw = ctx["raw"]
    calls = raw["scenes"][n]["steps"]
    _check([v["method"] for v in calls] == ["BeginCutScene", "PlayCutScene", "EndCutScene", "return"])
    play = calls[1]
    key = _one(play["args"])["define"]
    _check(raw["defines"][key]["value"] == clip and play["cutsceneIds"] == [clip]
           and play["cutsceneFiles"] == [f"data/story/cutscenes/{clip}.json"])
    for table in (ctx["story"], ctx["definition"]):
        _check([(v["instruction"], v["cutsceneId"]) for v in table["cutscenes"]] == [(key, clip)])
    return key


def _listeners(ctx, seq, keys):
    from msq_steps import _verify_hook
    raw = ctx["raw"]
    rows = _one(x["listeners"] for x in ctx["story"]["objectives"]["sequences"] if x["seq"] == seq)
    _check(len(rows) == len(keys) == len(set(keys)) == len({v["id"] for v in rows}))
    for key, row in zip(keys, rows):
        value = raw["defines"][key]
        _check(value["value"] == row["id"] and value["kind"] == row["kind"] == "ENpcResident"
               and (value.get("name") or "") == row["name"])
    if seq:
        _check(rows[0]["role"] == "target" and rows[0]["uint8A"] == 1
               and rows[0]["todoIndex"] == _one(ctx["definition"]["steps"][seq]["todos"])["index"])
        _verify_hook(raw, seq, keys)
        _announce(raw, seq, keys)
    _check(all(v["role"] == "present" and v["todoIndex"] == 255 for v in rows[1 if seq else 0:]))
    return rows


def _solo(ctx, step, n):
    """A lone listener has no script branch. Account for every other slot,
    including its second appearance as a bystander after the reward handler.
    """
    from msq_delivery import _branch, _reply, _SEQ
    from msq_steps import _compile, _hw_order, _hw_speaks, _script, _verify_hook
    raw, d, story, seq = ctx["raw"], ctx["definition"], ctx["story"], step["seq"]
    index, hooks, stats = d["sceneDispatch"], raw["hooks"], raw["decode"]["stats"]
    _check(ctx["lane"] == "hw-3" and not ctx["dispatch"] and index["openSteps"] == [seq]
           and not index["warpScenes"] and not d["questBattleEntryScenes"] and not step["scenes"]
           and not any(n in (v["laterTextInEarlierSeq"]["scene"], v["earlierTextInLaterSeq"]["scene"])
                       for v in index["textOrderViolations"])
           and stats["instructions"] == stats["visited"] and stats["args"] == stats["args_resolved"]
           and not stats["unknown_ops"] and not stats["conds_complex"] and not hooks.get("IsQualified")
           and not story["itemsUsed"] and not d["items"]["eventItemsUsed"]
           and all(not table[k] for table in (d, story["content"])
                   for k in ("questBattles", "instanceContent", "popRanges"))
           and not d["cutscenes"] and not story["cutscenes"] and all(
               h["params"] == ["quest", "player", "target"] and not any(
                   v["method"] == "PlayCutScene" for v in h["steps"]) for h in raw["scenes"]))
    groups = story["objectives"]["sequences"]
    _check([s["seq"] for s in groups] == [s["seq"] for s in d["steps"]] == [*range(seq+1), 255])
    actor = _one(groups[seq]["listeners"])
    target = _one(step["interactions"])
    tid = _one(step["todos"])["index"]
    placement = _one(v for v in story["scriptActors"] if v["id"] == actor["id"])
    _check(actor["id"] == target["actorId"] and actor["name"] == target["name"] == placement["name"]
           and actor["kind"] == placement["kind"] == "ENpcResident"
           and placement["placementCandidates"] == story["objectives"]["todos"][tid]["levelDetails"]
           and actor["role"] == target["role"] == "target" and actor["uint8A"] == 1
           and actor["todoIndex"] == target["todoIndex"] == tid == seq-1)
    guard = _branch("p2", tid, prefix="")
    _reply(hooks["IsTodoChecked"]["steps"][tid+1], [True], guard)
    _reply(hooks["GetTodoArgs"]["steps"][tid+1], [{"expr": "p1:GetQuestUI8AL(p0:GetQuestId())"}, 0], guard)

    offer, report = (_one(fn(ctx)["sites"]) for fn in (make_offer, make_report))
    cursor = offer["scenes"][-1] + 1
    order = _hw_order(raw)
    _check(all(j < seq for j, _ in order) and cursor + len(order) == n
           and report["scenes"] == [n+1] and d["turnIn"]["rewardScene"] == n+1)
    ambient = [*range(cursor, n), *range(n+2, len(raw["scenes"]))]
    _script(ctx, ambient)
    _check(all(not v.get("condition") for k in ambient for v in raw["scenes"][k]["steps"]))
    for j in range(seq):
        keys = [k for stage, k in order if j == stage]
        rows = _listeners(ctx, j, keys)
        if not j:
            _verify_hook(raw, 0, ["ACTOR0", *keys])
            _announce(raw, 0, ["ACTOR0", *keys])
        else:
            site = _one(_compile(ctx, d["steps"][j], j+1)["sites"])
            _check(site["scenes"] == [cursor] and site["actor"] == rows[0]["id"])
        for row in rows:
            _check(_hw_speaks(raw, raw["scenes"][cursor], row["name"]))
            cursor += 1

    finish = groups[-1]["listeners"]
    _check(finish[0]["id"] == report["actor"] and finish[0]["role"] == "target"
           and finish[-1]["id"] == actor["id"] and finish[-1]["name"] == actor["name"]
           and len({v["id"] for v in finish}) == len(finish)
           and all(v["role"] == "present" and v["todoIndex"] == 255 for v in finish[1:])
           and len(raw["scenes"]) == n+1+len(finish))
    names = []
    for i, row in enumerate(finish):
        key = _one(v["instruction"] for v in story["questParams"] if v["value"] == row["id"])
        value = raw["defines"][key]
        _check(value["value"] == row["id"] and value["name"] == row["name"]
               and value["kind"] == row["kind"] == "ENpcResident")
        condition = " and ".join([_branch(_SEQ, seq, finish=True),
                                  *(f"not (p3 == {k})" for k in names), "p3 == "+key])
        names.append(key)
        for method in ("IsAcceptEvent", "IsAnnounce"):
            calls = hooks[method]["steps"]
            _check(len(calls) == len(order)+1+seq+len(finish)+2)
            _reply(calls[i-len(finish)-2], [i == 0 or method == "IsAcceptEvent"], condition)
            _reply(calls[-2], [False])
            _reply(calls[-1], [])
        if i < len(finish)-1:
            _check(_hw_speaks(raw, raw["scenes"][n+1+i], row["name"]))

    _unjoined(ctx, n, target, finish[-2]["name"])


def _unjoined(ctx, n, target, other):
    # The prior speaker join identifies a local cast member. Only the target
    # speaks under the same unresolved key in the final ambient handler.
    raw, d = ctx["raw"], ctx["definition"]
    tail = len(raw["scenes"])-1
    candidates = target["candidateScenes"]
    _check([v["scene"] for v in candidates] == [n, tail])
    speaker = _one(candidates[-1]["speakerKeys"])
    old = _one(v for row in d["steps"] for v in row["scenes"] if v["scene"] == n)
    _check(old["confidence"] == "speaker-join" and old["actor"]["name"] == other != target["name"]
           and raw["speakers"][speaker]["name"] is None and
           set(raw["speakers"][speaker]["candidates"]) == {target["name"], other})
    for k, evidence in zip((n, tail), target["candidateScenes"], strict=True):
        info, calls = d["scenes"][str(k)], raw["scenes"][k]["steps"]
        lines = [v for v in calls if v["kind"] == "talk"]
        _check(not any(v.get("actor") == "player" and v["method"] not in
                       ("Position", "Direction", "LookAt") for v in calls)
               and info["hasCameraEvent"] is (k == n) and not evidence["assignedHere"]
               and any(v.get("speaker") == other for v in lines) is (k == n)
               and evidence["match"] == "unjoined-key-candidate"
               and evidence["textKeyNumbers"] == info["textKeyNumbers"]
               and evidence["speakerKeys"] == list(dict.fromkeys(v["speakerKey"] for v in lines))
               and lines[0]["actor"] == "target" and len(lines) == info["textLines"]
               and [v["textKey"] for v in lines] == info["textKeys"] and all(
                   v["args"][2] == {"define": v["textKey"]} and
                   v["textKey"].startswith(f"TEXT_{raw['nativeId'].upper()}_{v['speakerKey']}_000_") and
                   (v["actor"] == "target") == (v["speakerKey"] == speaker) and
                   (v.get("speaker") is None if v["actor"] == "target" else
                    v["speaker"] == raw["speakers"][v["speakerKey"]]["name"] != target["name"])
                   for v in lines))


def _window(ctx, step, n, clip):
    """Each non-report listener consumes exactly one slot, bracketed by journal calls.

    The older inferred assignments include ambient lines and non-target speakers.
    Require all target lines in every slot to agree with the actual receiver.
    A lone movie without dialogue can occupy only the one remaining slot.
    """
    from msq_steps import _hw_order, _hw_speaks, _compile
    raw, definition, seq = ctx["raw"], ctx["definition"], step["seq"]
    index = definition["sceneDispatch"]
    if not clip and seq in index["openSteps"] and len(step["interactions"]) == 1:
        return _solo(ctx, step, n)
    _check(ctx["lane"] == "hw-3" and not ctx["dispatch"] and not index["warpScenes"]
           and not index["textOrderViolations"] and not definition["questBattleEntryScenes"])
    order = _hw_order(raw)
    accept = make_offer(ctx)["sites"][0]["scenes"][-1]
    report = make_report(ctx)["sites"][0]["scenes"][0]
    _check([(h["scene"], v["method"]) for h in raw["scenes"] for v in h["steps"]
            if v["method"] in ("QuestAccepted", "QuestReward")] ==
           [(accept, "QuestAccepted"), (report, "QuestReward")])
    _check(len(order) == report - accept - 1 and report == definition["turnIn"]["rewardScene"])
    cursor = accept + 1
    for j in range(seq + 1):
        keys = [k for stage, k in order if j == stage]
        rows = _listeners(ctx, j, keys)
        if j == seq:
            _check(cursor == n and [(v["actorId"], v["role"]) for v in step["interactions"]] ==
                   [(v["id"], v["role"]) for v in rows])
        elif j:
            prior = _compile(ctx, definition["steps"][j], j+1)
            _check(_one(prior["sites"])["scenes"] == [cursor])
        for row in rows:
            scene = raw["scenes"][cursor]
            if cursor == n and clip:
                _check(cursor in index["unassignedContentScenes"] and
                       definition["scenes"][str(n)]["cutsceneIds"] == [clip])
            else:
                _check(row["name"] and _hw_speaks(raw, scene, row["name"]))
            cursor += 1
    _check(cursor == report)
    if not clip:
        binding = _one(v for v in step["interactions"] if v["role"] == "target")
        evidence = _one(v for v in binding["candidateScenes"] if v["scene"] == n)
        info = definition["scenes"][str(n)]
        lines = [v for v in raw["scenes"][n]["steps"] if v["kind"] == "talk"]
        _check(len(lines) == info["textLines"] == 10 and all(
            v["textKey"] == f"TEXT_{raw['nativeId'].upper()}_{v['speakerKey']}_000_{i:03d}"
            and v["args"][2] == {"define": v["textKey"]}
            and v["speaker"] == raw["speakers"][v["speakerKey"]]["name"]
            and (v["actor"] == "target") == (v["speaker"] == binding["name"])
            for i, v in enumerate(lines, 10)))
        _check(evidence["match"] == "name-join" and evidence["textKeyNumbers"] == info["textKeyNumbers"]
               and info["hasCameraEvent"] and all(v["confidence"] == "speaker-join"
                   for s in definition["steps"] for v in s["scenes"] if v["scene"] == n))


def _displaced(ctx, step, n, key, lead, cross):
    """Recover a missing first contact only when empty listener slots fix both boundaries."""
    from msq_multi import _dialogue
    from msq_steps import _hw_order, _hw_speaks
    raw, d, steps = ctx["raw"], ctx["dispatch"], ctx["definition"]["steps"]
    order = [(j, name) for j, name in _hw_order(raw) if j in (0, 1)]
    _check([(v["sequence"], v["actorDefine"]) for v in cross["listenerOrder"]
            if v["sequence"] in (0, 1)] == [(0, "ACTOR0"), *order])
    prior, rows = [_listeners(ctx, j, [name for s, name in order if s == j]) for j in (0, 1)]
    anchor = _one(v for v in d["interactions"] if v["sequence"] == 1)
    bound = _one(step["interactions"])
    _check(make_offer(ctx)["sites"][0]["scenes"] == [0, 1] and n == len(prior) + 2
           and _one(v["headScene"] for v in d["interactions"] if v["sequence"] == 2
                    and v["completesStep"]) == n + 1 + len(rows)
           and _one(step["counters"]) == dict(todoIndex=rows[0]["todoIndex"], var="UI8AL",
                                              max=0, label="client-lua-static")
           and [(v["actor"]["id"], v["actor"]["define"]) for v in d["noScene"] if v["sequence"] == 1] ==
               [(row["id"], name) for row, (_, name) in zip(rows, order[len(prior):], strict=True)
                if row["id"] != anchor["actor"]["id"]]
           and not anchor["completesStep"] and not bound["completesStep"] and bound["pinned"] is True
           and anchor["confidence"] == "join" and bound["headScene"] == anchor["headScene"])
    empty, pins = [], []
    for start, group in ((2, prior), (n+2, rows[1:])):
        for i, row in enumerate(group, start):
            scene = raw["scenes"][i]
            if not row["name"]:
                _check(scene["steps"] == [dict(kind="return", method="return", args=[], i=0)])
                empty.append(dict(scene=i, role="empty-handler"))
            elif row["id"] == anchor["actor"]["id"]:
                pin = _one(v for s in steps[:2] for v in s["interactions"] if v["headScene"] == i)
                _check(_hw_speaks(raw, scene, row["name"]) and pin["actorId"] == row["id"]
                       and pin["pinned"] is True and not pin["completesStep"] and not pin.get("isAcceptConflict"))
                pins.append(i)
            else:
                _dialogue(ctx, i)
    _check(empty and d["unusedScenes"] == empty and len(pins) == 2 and pins[1] == anchor["headScene"])
    for i in (n, n+1):
        entry = _one(v for v in d["interactions"] if any(x["scene"] == i for x in v["scenes"]))
        old = _one(v for s in steps for v in s["interactions"] if i in v["scenes"])
        a, scene = entry["actor"], _one(entry["scenes"])
        _check(entry["sequence"] == 0 and old in steps[0]["interactions"] and old["pinned"] is False
               and 0 <= a["listenerRow"] < len(prior) and not a["name"] and a["condition"] == [0, 0]
               and not prior[a["listenerRow"]]["name"]
               and prior[a["listenerRow"]]["id"] == a["id"] == old["actorId"]
               and a["define"] == old["actorDefine"] == order[a["listenerRow"]][1]
               and old["scenes"] == [i] and scene["isCutscene"] is (i != n)
               and scene["speakers"] == ([lead[0]] if i == n else [])
               and scene["talkLines"] == (len(lead[1]) if i == n else 0)
               and scene["cutscenes"] == ([dict(define=key, id=raw["defines"][key]["value"])] if i != n else []))
        for record in (entry, old):
            _check(record["confidence"] == "order-dp" and record["trigger"] == "talk"
                   and record["headScene"] == i and record["hasCutscene"] is (i != n)
                   and record["playPlan"] == [dict(scene=i, playAfter=None, when=None)]
                   and not any(record.get(k) for k in ("completesStep", "isAcceptConflict", "tradeItems",
                       "handsOverItems", "startsQuestBattle", "needsFadeOrZoneMove", "nextSequenceOnComplete")))
    speaker, _, numbers = _dialogue(ctx, n)
    _check((speaker, numbers) == lead and all(v.get("speaker") in (None, rows[0]["name"])
           for v in raw["scenes"][n]["steps"] if v["kind"] == "talk")
           and [h["scene"] for h in raw["scenes"] for op in h["steps"] if op["method"] == "PlayCutScene"] == [n+1])


def _paired(ctx, step, following, n, key, lead=None):
    """A named lead-in immediately before a film was attributed to an unnamed bystander."""
    from msq_steps import _hw_speaks, _objective_listeners, _witness
    raw, dispatch, seq = ctx["raw"], ctx["dispatch"], step["seq"]
    cross = dispatch["e28"]["crossCheck"]
    _check(cross["readable"] and cross["orderConsistent"] and not cross["violations"]
           and not cross.get("conflicts") and not dispatch.get("override")
           and not dispatch.get("previousBuildDisagreements"))
    if lead:
        return _displaced(ctx, step, n, key, lead, cross)
    group = {}
    for j in (seq-1, seq):
        keys = [x["actorDefine"] for x in cross["listenerOrder"] if x["sequence"] == j]
        rows = _listeners(ctx, j, keys)
        group[j] = sorted((v for v in dispatch["interactions"] if v["sequence"] == j),
                          key=lambda v: v["headScene"])
        _check(_objective_listeners(ctx, j, group[j][0]) == rows
               and _one(ctx["definition"]["steps"][j]["counters"])["max"] == 0)
        _check([(v["actor"]["define"], v["actor"]["id"]) for v in group[j]] ==
               list(zip(keys, [v["id"] for v in rows]))[:len(rows) - int(j == seq)])
    before, after = group[seq-1], group[seq]
    original, entry = before[-1], after[0]
    source = _one(v for v in step["interactions"] if v["completesStep"])
    _check(source["pinned"] is False and entry["confidence"] == "order-dp"
           and not entry.get("isAcceptConflict") and not original.get("isAcceptConflict")
           and original["alignCost"] == 0
           and [v for v in dispatch["interactions"] if any(x["scene"] == n for x in v["scenes"])] == [original]
           and all(not x.get(k) for v in (entry, original) for x in v["scenes"]
                   for k in ("offer", "accepted", "reward", "completed", "handsOverItems", "startsQuestBattle")))
    bystander = original["actor"]
    absent = _one(dispatch["noScene"])
    _check(absent["sequence"] == seq and absent["actor"]["id"] == bystander["id"]
           and absent["actor"]["define"] == bystander["define"] == keys[-1]
           and not bystander["name"] and not rows[-1]["name"]
           and before[0]["actor"]["id"] == entry["actor"]["id"] == rows[0]["id"]
           and entry["actor"]["name"] == rows[0]["name"]
           and original["headScene"] == n and entry["headScene"] == n+1
           and dispatch["unusedScenes"] == [{"scene": n-1, "role": "empty-handler"},
                                             {"scene": n+6, "role": "empty-handler"}]
           and all(raw["scenes"][i]["steps"] == [dict(kind="return", method="return", args=[], i=0)]
                   for i in (n-1, n+6)))
    _check([v["headScene"] for v in before[-2:]+after[:3]] == [n-2, n, n+1, n+2, n+3])
    for anchor in (before[-2], after[2]):
        _check(anchor["confidence"] == "join" and
               _hw_speaks(raw, raw["scenes"][anchor["headScene"]], anchor["actor"]["name"]))
    old = _one(v for s in ctx["definition"]["steps"] for v in s.get("interactions", [])
               if n in v.get("scenes", []))
    _check(old["actorId"] == bystander["id"] and old["pinned"] is False
           and not old.get("isAcceptConflict") and bystander["condition"] == [0, 0])
    for record in (old, original):
        _check(record["confidence"] == "order-dp" and record["trigger"] == "talk"
               and record["playPlan"] == [dict(scene=n, playAfter=None, when=None)]
               and not any(record.get(k) for k in ("completesStep", "handsOverItems", "tradeItems",
                       "startsQuestBattle", "needsFadeOrZoneMove", "hasCutscene", "nextSequenceOnComplete")))
    talk = _one(original["scenes"])
    lines = [v for v in raw["scenes"][n]["steps"] if v["kind"] == "talk"]
    _check(talk["scene"] == n and talk["role"] == "talk" and len(lines) == talk["talkLines"] == 4
           and _hw_speaks(raw, raw["scenes"][n], rows[0]["name"])
           and [v["actor"] for v in lines] == ["target", "target", "$0", "target"]
           and [v["speakerKey"] for v in lines] == ["ALISAIE", "ALISAIE", "GRAHATIA", "ALISAIE"]
           and [v["textKey"] for v in lines] ==
           [f"TEXT_{raw['nativeId'].upper()}_{k}_000_{i}" for i, k in
            enumerate(("ALISAIE", "ALISAIE", "GRAHATIA", "ALISAIE"), 220)]
           and all(v["args"][2] == {"define": v["textKey"]} for v in lines))

    def pin(context, sequence, item, binding):
        _check(context is ctx and sequence == seq and item is entry and binding is source
               and item["alignCost"] == 0 and not source["needsFadeOrZoneMove"]
               and not item["needsFadeOrZoneMove"] and item["hasCutscene"] and source["hasCutscene"]
               and _one(item["scenes"])["cutscenes"] == [{"define": key, "id": 2481}])

    _check(_witness(ctx, step, "npc", rows[0]["id"], following, pin_check=pin) == [n+1])


def _resolve(ctx, step, following, reason, spec):
    from msq_steps import _qualification, _script, _target
    native, actor, instance, zone, scenes, clip, *lead = spec
    raw, definition, story, seq = ctx["raw"], ctx["definition"], ctx["story"], step["seq"]
    _check(raw["questId"] == definition["questId"] == story["id"] == ctx["id"]
           and native == raw["nativeId"] == story["nativeId"] == definition["nativeId"]
           and definition["steps"][seq] is step and following == definition["steps"][seq+1]["seq"]
           and definition["steps"][-1]["seq"] == 255
           and (seq == 1 and following == 2 if lead else definition["steps"][-2] is step)
           and step["type"] == "talk" and step.get("kinds", ["talk"]) == ["talk"]
           and not any(step.get(k) for k in ("standingBy", "areaRows", "kills", "alsoTypes",
               "followAreas", "attunes", "emotes", "eventRanges", "eventActionId", "actionIds",
               "emoteIds", "tradeItems", "questBattleId", "eventItem", "dutyClearCfcId", "special")))
    _qualification(ctx, seq)
    target = _target(ctx, step, "npc")
    todo = _one(v for v in story["objectives"]["todos"] if v["completesSeq"] == seq)
    listener = _one(v["listeners"] for v in story["objectives"]["sequences"] if v["seq"] == seq)[0]
    _check(target[:3] == (actor, instance, zone) and listener["id"] == actor and not todo["standingBy"]
           and todo["countableNum"] == 255 and definition["steps"][-1]["type"] == "report"
           and listener["name"] == _one(todo["targets"])["name"] == _one(step["targetEnpc"])["name"]
           and all(v["scene"] == i and v["handler"] == f"OnScene{i:05d}"
                   for i, v in enumerate(raw["scenes"])))
    _script(ctx, scenes)
    _check(not any(op.get("condition") for n in scenes for op in raw["scenes"][n]["steps"]))
    key = _movie(ctx, scenes[-1], clip) if clip else None
    if len(scenes) == 1:
        _check(reason == "scene-index")
        _window(ctx, step, scenes[0], clip)
    else:
        _check(reason == ("scene-target-count" if lead else "scene-unbound")
               and ctx["dispatch"]["questId"] == ctx["id"]
               and ctx["dispatch"]["nativeId"] == native)
        _paired(ctx, step, following, scenes[0], key, *lead)
    site = validate_site(ctx, "npc", *target, list(scenes))
    _check(site["clips"] == ([scenes[-1]] if clip else []) and site["fade"] is (clip is None))
    return dict(seq=seq, op="talk", sites=[site], block="")


def resolve(ctx, step, following, reason):
    try:
        spec = _CONTACTS.get((ctx["id"], step["seq"]))
        if spec:
            return _resolve(ctx, step, following, reason, spec)
    except (ValueError, KeyError, TypeError, AttributeError, OSError, IndexError, OverflowError):
        pass
    return None
