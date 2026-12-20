"""Compile reviewed TC field hunts. A range can announce enemies, never grant a kill."""
from functools import lru_cache
import math

from msq_area_evidence import _check, _one
from msq_batch import read
from msq_landing import _digest

# BNpcBase -> independently checked BNpcName and TC label. The local Level
# export resolves layout and model, not names. Do not use string candidates.
_NAMES = {
    4483: (3903, "發怒的古恐龍"), 5053: (4027, "莽撞古恐龍"),
    4487: (3904, "埋伏中的冰龍"), 4488: (3904, "埋伏中的冰龍"),
    4490: (3905, "埋伏中的苔龍"), 4491: (3905, "埋伏中的苔龍"),
    4481: (3906, "埋伏中的盾龍"), 4479: (3907, "埋伏中的安菲瑟龍"),
    5054: (4028, "遊蕩安菲瑟龍"), 4015: (4052, "枯樹妖主母"),
}

# Pin complete hooks (including visibility and owner conditions), range
# geometry and the independent Level/BNpcBase records for these TC revisions.
_REVIEW = {
    67157: "59c628f3116d8436804a79687830cf5b9430d838e38de5d2eab27b14801f243a",
    67161: "425d1f4dc95df47cac0ea8cc14f5b34ed1d90291d22ffa26c09f7b9f5245da4f",
    67162: "da6dd9bb9baef4f46d90af75e47f918fcc70ec37bb48ff23358c236632100712",
    67164: "16415f56d9b8ef59c587d16e6d5041e7833a73c966826af23ce00b7c27359062",
}

# Encounter order inferred from walkthroughs, not an explicit wave field
# in the native hooks. Only these two named final spawns are deferred.
_SECOND = {(67157, 1, 5053, 5937954), (67164, 3, 5054, 5937955)}
_EMPTY = [dict(kind="return", method="return", args=[], i=0)]
_POP = [dict(kind="log_message", method="LogMessage", actor="quest",
             args=[{"define": "LOG_MSG_EVENT_POP_MESSAGE"}],
             condition="not p0:IsBattleNpcOwner(p1, true) == true and "
                       "not (p0:IsBattleNpcTriggerOwner(p1, p2, false) == true)", i=0),
        dict(kind="return", method="return", args=[], i=1)]


@lru_cache(maxsize=1)
def _bindings(root):
    data = read(root, "data/story/msq/enemy-bindings.json")
    _check(data["schemaVersion"] == 1)
    return data["quests"]


def _counter(raw, todo):
    # A literal [0, 0] exposes no UI work byte. Only the actual deaths count.
    index, counter = todo["index"], todo["counter"]
    _check((counter, todo["counterMax"]) in ((None, None), ("UI8BH", 0), ("UI8AL", 0)))
    args = [{"expr": f"p1:GetQuest{counter}(p0:GetQuestId())"}, 0] if counter else [0, 0]
    cond = " and ".join([f"not (p2 == {i})" for i in range(index)] + [f"p2 == {index}"])
    for key, expected in (("GetTodoArgs", args), ("IsTodoChecked", [True])):
        op = _one(x for x in raw["hooks"][key]["steps"] if x.get("condition") == cond)
        _check(op["method"] == "return" and op["args"] == expected)
    return counter or ""


def _branches(raw, step):
    from msq_steps import _NEGATED, _SEQUENCES
    active = str(step["seq"])
    links = step["interactions"]
    terms = [("p4" if v["actorKind"] in ("range", "enemy") else "p3") + " == " + v["actorDefine"]
             for v in links]
    for hook in ("IsAcceptEvent", "IsAnnounce", "GetConditionId"):
        expected, actual = [], []
        for j, term in enumerate(terms):
            if hook == "GetConditionId":
                if links[j]["actorKind"] == "range":
                    expected.append(([term], [{"define": "EVENT_STATE_MOUNT_LIGHT"}]))
            else:
                conditions = [f"not ({s})" for s in terms[:j]] + [term]
                expected.append((conditions, [hook == "IsAcceptEvent" or term.startswith("p4")]))
        for call in raw["hooks"][hook]["steps"]:
            cond = _NEGATED.sub("", call.get("condition", ""))
            if active in _SEQUENCES.findall(cond):
                test, *rest = [v for v in cond.split(" and ") if v]
                _check(_SEQUENCES.fullmatch(test) and call["method"] == "return")
                actual.append((rest, call["args"]))
        _check(actual == expected)


def _triggers(ctx, step):
    """Pair each log message with only contiguous, empty enemy-pop handlers."""
    raw, dispatch, seq = ctx["raw"], ctx["dispatch"], step["seq"]
    _branches(raw, step)
    message = raw["defines"]["LOG_MSG_EVENT_POP_MESSAGE"]
    _check(message["value"] == 3240 and message["kind"] == "log message")
    scenes = raw["scenes"]
    _check(all(h["scene"] == n and h["handler"] == f"OnScene{n:05d}" for n, h in enumerate(scenes)))
    group = [v for v in dispatch["interactions"] if v["sequence"] == seq]
    heads = [v["headScene"] for v in step["interactions"] if v["actorKind"] in ("range", "enemy")]
    logs = [h["scene"] for h in scenes if h["steps"] == _POP]
    names = [v["instruction"] for v in ctx["story"]["questParams"] if v["instruction"].startswith("EVENTRANGE")]
    _check(heads == list(range(heads[0], heads[0] + len(heads)))
           and names == [f"EVENTRANGE{j}" for j in range(len(logs))]
           and [s["scene"] for v in dispatch["interactions"] for s in v["scenes"]
                if s["scene"] in heads] == heads)
    messages = []
    for source, entry in zip(step["interactions"], group, strict=True):
        kind = source["actorKind"]
        if kind not in ("enemy", "range"):
            _check(kind in ("npc", "eobj") and not source["completesStep"])
            continue
        actor, head = entry["actor"], entry["headScene"]
        slot, = entry["scenes"]
        symbol = actor["define"]
        trigger = "enter-range" if kind == "range" else "enemy-pop"
        param = _one(v["value"] for v in ctx["story"]["questParams"] if v["instruction"] == symbol)
        _check(actor["listenerKind"] == kind and actor["condition"] == [0, 0]
               and source["actorDefine"] == symbol == raw["defines"][symbol]["define"]
               and source["actorId"] == actor["id"] == param == raw["defines"][symbol]["value"]
               and entry["trigger"] == source["trigger"] == trigger and slot["scene"] == source["headScene"] == head
               and entry["playPlan"] == source["playPlan"] == [dict(scene=head, playAfter=None, when=None)]
               and entry["confidence"] == source["confidence"] in ("order-exact", "order-dp")
               and slot["returns"] == [dict(cond=None, args="[]")]
               and not any(v.get(k) for v in (entry, source, slot) for k in (
                   "completesStep", "nextSequenceOnComplete", "hasCutscene", "cutscenes", "hasFade",
                   "needsFadeOrZoneMove", "handsOverItems", "tradeItems", "startsQuestBattle")))
        if kind == "range":
            log = head
            if scenes[head]["steps"] == _EMPTY:
                # A one-slot DP displacement is safe only if the unowned
                # preceding slot is the exact native pop message.
                log -= 1
                _check(log in dispatch["unusedScenes"] and not slot["popMessage"] and slot["empty"]
                       and not any(x["scene"] == log for v in dispatch["interactions"] for x in v["scenes"]))
            else:
                _check(slot["popMessage"] and not slot["empty"])
            _check(log == logs[names.index(symbol)] and scenes[log]["steps"] == _POP)
            messages.append((param, log, []))
        else:
            _check(slot["empty"] and not slot["popMessage"] and scenes[head]["steps"] == _EMPTY)
            messages[-1][2].append((symbol, param))
    return messages


def _site(ctx, seq, kill, record, todo, target, trigger, counter, log):
    base, level, pos = kill["bnpcBaseId"], kill["levelRow"], kill["position"]
    model, proof = record["identityEvidence"], record["placementEvidence"]
    name_id, name = _NAMES[base]
    _check(type(name_id) is int and name_id > 0 and isinstance(name, str) and name.strip()
           and record["instruction"] == kill["enemy"] and record["levelRowType"] == 9
           and record["layoutInstanceId"] == proof["levelRow"] == target["layoutInstanceId"] == level
           and model["bnpcBaseRow"] == record["bNpcBaseId"] == target["id"] == base
           and record["territory"]["id"] == kill["territoryId"] == trigger["territoryId"] == 400
           and record["position"] == pos and record["radius"] == kill["radius"]
           and target["name"] in ("", name) and kill["bnpcNameId"] in (None, name_id)
           and kill["bnpcName"] in (None, name)
           and record.get("bnpcNameId") in (None, name_id)
           and _one(v["layoutInstanceId"] for v in ctx["story"]["enemies"]
                    if v["instruction"] == kill["enemy"]) == level)
    # XDEF associates duplicate bases with their first textual ToDo.
    # Two one-enemy ranges require independent listener, trigger and position evidence.
    if len(todo["targets"]) > 2 and todo["qty"] == 1:
        _check(math.dist(pos, trigger["position"]) <= trigger["radius"])
    wave = 2 if (ctx["id"], seq, base, level) in _SECOND else 1
    enemy = dict(nameId=name_id, name=name, model=model["modelCharaId"], scale=float(model["scale"]),
                 yaw=float(record["yaw"]), range=trigger["levelId"], center=list(trigger["position"]),
                 radius=float(trigger["radius"]), counter=counter, scene=log, wave=wave)
    return dict(kind="enemy", actor=base, instance=level, territory=400, position=list(pos),
                scenes=[], clips=[], fade=False, enemy=enemy)


def _resolve(ctx, step, following):
    from msq_steps import _qualification
    q, seq, raw = ctx["id"], step["seq"], ctx["raw"]
    story, definition, dispatch = ctx["story"], ctx["definition"], ctx["dispatch"]
    rows = definition["steps"]
    binding = _bindings(ctx["root"])[str(q)]
    records = binding["enemies"]
    _check(q == raw["questId"] == story["id"] == definition["questId"] == dispatch["questId"]
           and raw["nativeId"] == story["nativeId"] == definition["nativeId"] == dispatch["nativeId"]
           and binding["name"] == story["name"] and binding["order"] == story["order"]
           and definition["schema"] == "e28-xdef-hw-2-quest/1"
           and type(seq) is int and type(following) is int and 0 < seq < following <= 255
           and rows[seq] is step and rows[seq+1]["seq"] == following and step["kinds"] == ["kill"]
           and not any(step.get(k) for k in ("alsoTypes", "targetEnpc", "targetEobj", "eventActionId",
               "eventActions", "tradeItems", "eventItem", "questBattleId", "dutyClearCfcId", "special",
               "attunes", "emotes", "followAreas", "actionIds", "emoteIds", "standingBy"))
           and not any((story["itemsUsed"], any(story["content"].values()), definition["eventItems"],
                        definition["questBattles"], dispatch["eventItemVars"],
                        dispatch["questBattleIds"], dispatch.get("override"))))
    _qualification(ctx, seq)
    stats = raw["decode"]["stats"]
    _check(stats["instructions"] == stats["visited"] and stats["args"] == stats["args_resolved"]
           and stats["unknown_ops"] == stats["conds_complex"] == 0)
    ranges = [v["eventRanges"] for v in rows if v["type"] == "kill"]
    _check(_digest([raw["hooks"], ranges, records]) == _REVIEW[q])
    objectives = story["objectives"]
    listeners = _one(v["listeners"] for v in objectives["sequences"] if v["seq"] == seq)
    todos = [v for v in objectives["todos"] if v["completesSeq"] == seq]
    messages = _triggers(ctx, step)
    kills = step["kills"]
    _check(1 <= len(todos) <= 2 and sum(t["qty"] for t in todos) == len(kills)
           and len({x["levelRow"] for x in kills}) == len(kills)
           and [(v["enemy"], v["levelRow"]) for v in kills] == [p for _, _, group in messages for p in group])
    cursor, sites = 0, []
    for todo, local, area, trigger, msg in zip(todos, step["todos"], step["areaRows"],
                                               step["eventRanges"], messages, strict=True):
        marker, log, members = msg
        detail, = todo["levelDetails"]
        group = listeners[cursor]
        cursor += 1
        _check(group["id"] == trigger["object"] == 5000000 and group["role"] == "enemy-group"
               and group["uint8A"] == 10 and group["todoIndex"] == todo["index"] == local["index"]
               and todo["qty"] == local["qty"] == len(members) and todo["text"] == local["text"]
               and todo["countableNum"] == 255 and not todo["standingBy"]
               and trigger["levelType"] == 49 and trigger["levelId"] == marker and trigger["radius"] > 0
               and local["levels"] == [area] and todo["levels"] == [area["levelId"]]
               and area["levelType"] == 51 and area["territoryId"] == 400
               and all(detail[k] == area[k] for k in ("levelId","territoryId","levelType","position","radius","object"))
               and math.dist(area["position"], trigger["position"]) < area["radius"])
        counter = _counter(raw, local)
        # Each story target must be accounted for. In a split same-base
        # hunt the export repeats both Level IDs under both objectives.
        targets = [v for v in todo["targets"] if v["role"] == "enemy"]
        placeholder = _one(v for v in todo["targets"] if v["role"] != "enemy")
        _check(placeholder["id"] == 5000000 and placeholder["role"] == group["role"]
               and placeholder["kind"] == group["kind"] == "special"
               and [(v["id"], v["layoutInstanceId"]) for v in targets] ==
                   [(v["bnpcBaseId"], v["levelRow"]) for v in kills])
        if len(todos) > 1:
            _check(len(members) == 1 and len({k["bnpcBaseId"] for k in kills}) == 1
                   and _one(r for r in step["eventRanges"] if
                            math.dist(r["position"][::2], area["position"][::2]) <= r["radius"]) is trigger)
        for symbol, level in members:
            kill, listener = kills[len(sites)], listeners[cursor]
            cursor += 1
            target = _one(v for v in targets if v["layoutInstanceId"] == level)
            record = records[symbol]
            ref = step["todos"][0]
            _check(listener["role"] == "enemy" and listener["kind"] == target["kind"] == "BNpcBase"
                   and listener["id"] == target["id"] and listener["uint8A"] == 5 and listener["todoIndex"] == 255
                   and listener["layoutInstanceId"] == level and raw["defines"][symbol]["kind"] == "enemy slot"
                   and kill["todoIndex"] == ref["index"] and kill["todoQty"] == ref["qty"]
                   and kill["todoText"] == ref["text"] and kill["counter"] == ref["counter"]
                   and kill["counterMax"] == ref["counterMax"]
                   and record["todo"] == {k: ref[k] for k in ("index", "text", "qty")})
            sites.append(_site(ctx, seq, kill, record, todo, target, trigger, counter, log))
    _check(all(v["role"] == "present" and v["todoIndex"] == 255 for v in listeners[cursor:]))
    return dict(seq=seq, op="kill", block="", sites=sites)


# The dispatch projection attaches the film to the preceding ambient actor.
# The target listener, receiver and FadeOut -> FadeIn transition instead agree
# on a continuous report. Pin both the dialogue prefix and the reward branch.
_REPORTS = {
    67162: (1012757, 5862296, [19, 20, 21], [824, 996],
            "23de4fe8123026e1486a7dfd82a1419510865f19d7b08dc68aa6a0c317992ebe"),
    67164: (1012698, 5859101, [21, 22], [829],
            "8dae6dcb349bab3c704d938ae3381108d8a63b37589b16168d283028a50c285d"),
}


def bind_report(ctx, stages):
    from msq_sites import validate_site
    if ctx["id"] not in _REPORTS:
        return None
    try:
        actor, row, order, clips, seal = _REPORTS[ctx["id"]]
        report = stages[-1]
        site, = report["sites"]
        tail = [s for s in ctx["raw"]["scenes"] if s["scene"] >= order[0]]
        _check(stages[-2]["op"] == "kill" and report["op"] == "complete" and report["seq"] == 255
               and not any(s["block"] for s in stages) and _digest(tail) == seal
               and site["actor"] == actor and site["instance"] == row and site["territory"] == 400
               and site["kind"] == "npc" and site["scenes"] == order[-1:] and not site["clips"]
               and "move" not in site and "eventItem" not in site)
        targets = ctx["story"]["objectives"]["sequences"][-1]
        _check(targets["seq"] == 255 and [v["id"] for v in targets["listeners"]
                                          if v["role"] == "target"] == [actor])
        film, reward = [_one(s["steps"] for s in tail if s["scene"] == n) for n in order[-2:]]
        _check([v["cutsceneIds"][0] for v in film if v["method"] == "PlayCutScene"] == clips
               and [v["method"] for v in film[-4:]] == ["FadeOut", "WaitForFade", "Skip", "return"]
               and [v["method"] for v in reward[:3]] == ["FadeIn", "WaitForFade", "QuestReward"])
        prelude = validate_site(ctx, "npc", actor, row, 400, site["position"], order)
        _check(not prelude["fade"] and prelude["clips"] == order[-2:-1])
        return [*stages[:-1], dict(report, sites=[dict(prelude, rewardScene=order[-1])])]
    except (KeyError, ValueError, TypeError, AttributeError, IndexError, OSError, OverflowError):
        return None


def resolve(ctx, step, following):
    """Return no stage if a required target, name, branch or range cannot be proved."""
    if ctx.get("id") not in _REVIEW or step.get("type") != "kill":
        return None
    try:
        return _resolve(ctx, step, following)
    except (ValueError, KeyError, TypeError, AttributeError, IndexError, OSError, OverflowError):
        return None
