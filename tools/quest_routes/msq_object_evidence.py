"""Review the timed lookout and clue objectives against their TC handlers and layouts."""
import hashlib
import json
import math

from msq_area_evidence import _check, _one
from msq_multi import _counter
from msq_sites import _zone_file, validate_site


# work/codex/lookups/05-event-actions.json, declared_parameter_ids[].row
# 41 = LOOKOUT_LONG, CastTime 10. 50 = LOOKOUT_MIDDLE, CastTime 5.
# Both use Start/Loop/EndAnimation 175/176/177. Preserve the empty action
# handler AND its continuation. Do not generalize to other search objectives.
# 21 = EVENTACTION0, CastTime 2. Verified against column 2 of the TC
# named_tables/exd/EventAction_0_tc.exd (same header as the lookup above).
# SHA256 26184c2844d9a14f0e0fc195bedf260bb13944533b4297f6d1cebc404241a956.
_OBJECTS = {
    (67995, 1): (2, "sb-1", 620, "StmBda125_02459", 21, None, 2, 15,
                 "a64aae99fc22c33ad8de076d5f290c644a29984ea77cbdc5a6fd2c6bb006f9a8"),
    (65957, 3): (4, "arr", 134, "GaiUse609_00421", 41, "LONG", 4, 8,
                 "b9d19ea028e26e68d0d6372c2a7147d9dc54d4c4b3ae09ff164d2215d69f591e"),
    (67154, 2): (255, "hw-2", 400, "HeaVna317_01618", 50, "MIDDLE", 6, 13,
                 "601cf3c4866d283c75952b9aa38e925d28a31c27472a13ae942544109e977d80"),
}


# Pin the reviewed dispatch, hook conditions and native scene window including
# both adjacent contacts. The generated order-dp guesses alone omit dialogue.
def _pin(ctx, step, first, last):
    raw, dispatch = ctx["raw"], ctx["dispatch"]
    rows = [step, ctx["story"]["questParams"], raw["hooks"], raw["defines"],
            [h for h in raw["scenes"] if first <= h["scene"] <= last],
            dispatch["interactions"], dispatch["unusedScenes"], dispatch["noScene"]]
    blob = json.dumps(rows, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(blob.encode()).hexdigest()


def _guards(raw, seq, names, flags):
    from msq_steps import _NEGATED, _SEQUENCES

    for hook in ("IsAcceptEvent", "IsAnnounce"):
        expected, actual = [], []
        for i, name in enumerate(names):
            branch = [f"not (p3 == {k})" for k in names[:i]] + ["p3 == " + name]
            if i < len(flags):
                expected.append(([False], branch + [f"1 <= p1:GetQuest{flags[i]}(p0:GetQuestId())"]))
            expected.append(([i < len(flags) or hook == "IsAcceptEvent"], branch))
        for call in raw["hooks"][hook]["steps"]:
            cond = _NEGATED.sub("", call.get("condition") or "")
            if str(seq) in _SEQUENCES.findall(cond):
                terms = [v for v in cond.split(" and ") if v]
                _check(_SEQUENCES.fullmatch(terms[0]) and call["method"] == "return")
                actual.append((call["args"], terms[1:]))
        _check(actual == expected)


def _pair(ctx, table, i, pos):
    # The HW alignment guesses 7/8/9 for three listeners, leaving 10-12
    # unused. The six handlers alternate empty header / dialogue. BindCharacter
    # in 8 and 12 places each speaker within 3 yalms of its corresponding EObj.
    start = 5 if ctx["id"] == 65957 else 7 + 2*i
    scenes = [start, start + 1]
    head, body = [_one(h["steps"] for h in ctx["raw"]["scenes"] if h["scene"] == n) for n in scenes]
    _check(_one(head)["method"] == "return" and head[0]["args"] == []
           and _one(v for v in body if v["method"] == "return") is body[-1] and body[-1]["args"] == []
           and not any(v.get("condition") for v in head + body))
    if start == 5:
        # ARR loads local actor/camera marks inside scene 6. No warp or
        # destination is inferred. Scene 7 is an unused empty handler.
        _check(body[0]["method"] == "PlayQuestGimmickReaction" and body[0]["actor"] == "target"
               and body[1]["method"] == "LoadMovePosition" and body[-3]["method"] == "WaitForFade")
    elif i == 1:
        _check([v["method"] for v in body] == ["SystemTalk", "return"])
    else:
        key, actor = ("LOC_ACTOR10", 1012665) if i == 0 else ("LOC_ACTOR11", 1012666)
        bind = _one(v for v in body if v["method"] == "BindCharacter")
        instance = ctx["raw"]["defines"][key]["value"]
        npc = _one(v for v in table["npcs"] if v["instanceId"] == instance)
        _check(bind["args"] == [{"define": key}] and npc["enpcBaseId"] == actor
               and npc["layer"] == "QST_HeaVna317" and math.dist(pos, npc["position"]) < 3)
    return scenes


def _feather(ctx, step, todo):
    # The alignment incorrectly gives scene 5 to a dirty bag. Both scene 4
    # and scene 5 identify the feather, while 7/9/11 are negative replies.
    # The unnamed EOBJECT4 nearly coincides with the real feather. Never
    # grant progress by proximity or by clicking that alternate instance.
    link = _one(_one(step["targetEobj"])["levelRows"])
    hint = _one(todo["levelDetails"])
    items = ctx["definition"]["items"]
    _check(not any(items[k] for k in ("eventItems", "eventItemVars", "trade"))
           and todo["levels"] == [6840959] and todo["index"] == 0 and todo["countableNum"] == 255
           and not todo["standingBy"] and hint["object"] == 0 and hint["levelType"] == 51
           and hint["levelId"] == link["levelRow"] and hint["position"] == link["position"]
           and hint["radius"] == link["radius"] and _one(step["counters"])["var"] == "UI8AL")
    scenes = {h["scene"]: h["steps"] for h in ctx["raw"]["scenes"]}
    name = _one(todo["targets"])["name"]
    _check(name == "陸行鳥的羽毛" and _one(scenes[3])["method"] == "return"
           and name in scenes[4][0]["text"] and any(name in v.get("text", "") for v in scenes[5])
           and all(scenes[n][-1]["method"] == "return" and scenes[n][-1]["args"] == []
                   for n in (3, 4, 5)) and scenes[14][1]["cutsceneIds"] == [1389])
    return [3, 4, 5]


def _resolve(ctx, step, following):
    from msq_steps import _qualification

    q, seq = ctx["id"], step["seq"]
    nxt, lane, zone, native, action, suffix, lo, hi, pin = _OBJECTS[q, seq]
    story, raw, definition, dispatch = (ctx[k] for k in ("story", "raw", "definition", "dispatch"))
    steps, stats = definition["steps"], raw["decode"]["stats"]
    _check(type(following) is int and following == nxt == _one(b["seq"] for a, b in zip(steps, steps[1:]) if a == step)
           and ctx["lane"] == lane and q == story["id"] == definition["questId"] == dispatch["questId"] == raw["questId"]
           and native == story["nativeId"] == definition["nativeId"] == dispatch["nativeId"] == raw["nativeId"]
           and stats["visited"] == stats["instructions"] and stats["args"] == stats["args_resolved"]
           and stats["unknown_ops"] == stats["conds_complex"] == 0 and step["type"] == "interact-eobj"
           and not story["itemsUsed"] and not story["content"]["questBattles"]
           and not any(src.get(k) for src in (definition, dispatch) for k in
                       ("eventItems", "eventItemVars", "questBattleIds", "questBattles", "unassignedBranches"))
           and dispatch.get("override") == ("Offline fork trial. Watchpoints trigger via server only." if q == 65957 else None)
           and _pin(ctx, step, lo, hi) == pin)
    _qualification(ctx, seq)
    obj = story["objectives"]
    todo = _one(v for v in obj["todos"] if v["completesSeq"] == seq)
    group = _one(v["listeners"] for v in obj["sequences"] if v["seq"] == seq)
    multi, clue = q == 67154, q == 67995
    flags = ["UI8BL", "UI8AL", "UI8BH"] if multi else ["UI8AL"]
    names = ["EOBJECT0", "EOBJECT1", "EOBJECT2", "ACTOR6", "ACTOR4", "ACTOR5"] if multi else ["EOBJECT0", "EOBJECT1"]
    if clue:
        names = [f"EOBJECT{i}" for i in range(5)]
    key = "EVENTACTION0" if clue else "EVENT_ACTION_LOOKOUT_" + suffix
    _check(_one(p for p in story["questParams"] if p["instruction"].startswith("EVENT")) ==
           {"instruction": key, "value": action} and raw["defines"][key]["value"] == action
           and [v["id"] for v in group] == [raw["defines"][name]["value"] for name in names]
           and all(v["role"] == "present" and v["todoIndex"] == 255 for v in group[len(flags):])
           and len(flags) == todo["qty"] == len(todo["targets"]) == len(step["targetEobj"]))
    _guards(raw, seq, names, flags)
    if multi:
        _check(_counter(ctx, step, todo) == "UI8AH" and step["areaRows"] == step["todos"][0]["levels"]
               and todo["levels"] == [5858220]*3)
    elif not clue:
        _check(step["eventActionId"] == action and step["eventAction"]["CastTime"] == 10
               and todo["levels"] == [5583562] and todo["index"] == 2 and todo["countableNum"] == 255
               and not todo["standingBy"] and step["targetEobj"][0]["layoutInstanceId"] == 5583562)
    table = json.loads(_zone_file(ctx, zone)[0].read_bytes())
    _check(table["territory"] == zone)
    sites = []
    for i, (target, hint, source, flag) in enumerate(zip(todo["targets"], todo["levelDetails"],
                                                        step["targetEobj"], flags, strict=True)):
        actor = target["id"]
        script = _one(v for v in story["scriptEventObjects"] if v["id"] == actor)
        row = _one(r for r in table["eobjs"] if r["eobjBaseId"] == actor)
        instance, pos = row["instanceId"], row["position"]
        _check(actor == source["eobjId"] == group[i]["id"] and script["instruction"] == names[i]
               and target["name"] == script["name"] == source["name"] == row["name"] == group[i]["name"]
               and target["role"] == group[i]["role"] == ("area-target" if multi or clue else "target")
               and target["kind"] == group[i]["kind"] == "EObj" and group[i]["uint8A"] == 1
               and group[i]["todoIndex"] == todo["index"] and hint["territoryId"] == zone
               and row["evidence"]["position"] == "client-layout" and row["layer"] == "QST_" + native.split("_")[0])
        if multi:
            layout = _one(source["rows"])
            _check(layout["instanceId"] == instance and layout["position"] == pos and layout["territoryId"] == zone
                   and hint["levelType"] == 51 and hint["object"] == 0 and hint["radius"] == step["areaRows"][i]["radius"]
                   and math.dist(pos, hint["position"]) <= hint["radius"])
        elif clue:
            _check(actor == 2008684 and instance == 6943715 and math.dist(pos, hint["position"]) <= hint["radius"])
        else:
            _check(hint["levelType"] == 45 and hint["object"] == actor and hint["levelId"] == instance == 5583562
                   and source["position"] == pos and math.dist(pos, hint["position"]) < .01
                   and dict(questId=q, seq=seq, role="target") in row["questUses"])
        scenes = _feather(ctx, step, todo) if clue else _pair(ctx, table, i, pos)
        site = validate_site(ctx, "eobj", actor, instance, zone, pos, scenes)
        _check(not site["clips"] and site["fade"] is (not multi))
        if multi:
            site["flag"] = flag
        sites.append(dict(site, eventAction=action))
    result = dict(seq=seq, op="wait", block="", sites=sites)
    if multi:
        result["counter"] = "UI8AH"
    return result


def resolve(ctx, step, following, reason):
    """Fail closed on unbound actions, inventories, minigames or incomplete handler pairs."""
    if reason == "special-objective":
        try:
            if (ctx["id"], step["seq"]) in _OBJECTS:
                return _resolve(ctx, step, following)
        except (ValueError, KeyError, TypeError, AttributeError, IndexError, OSError, OverflowError):
            pass
    return None
