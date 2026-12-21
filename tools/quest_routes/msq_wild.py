"""Bind reviewed ordinary field enemies to a final kill or EventItem step.

No private spawns or synthesized trade receipts. The host checks the actual
death against its loaded group and persists each proven item across sequence 255.
"""
import json
import math
from pathlib import Path

import msq_batch as batch
from msq_area_evidence import _check, _one
from msq_landing import _digest
from msq_sites import validate_site


# Zone, ordered report handlers, digest of raw script, Quest, XDEF and dispatch.
# Includes the entire handler window so a changed side branch needs review too.
_REVIEW = {
    67144: (397, (7, 8, 9), "5dd428ed3b8aa1a09db748669174b06c3114f97484ab113d58c58a4764e0cbbf"),
    67148: (398, (6, 7), "fcb9a63438c2abc17bc1c2689a1a256da051bfffd69768ed90ba0565d7b11a45"),
    68019: (613, (16, 17), "78aec5c1fb48831d733f4eb52751ca558d6f4e412ad04561d2f3ffbc7241d6d9"),
    68037: (622, (2, 3, 4), "d3eb0a4be8e70927da823ed78ceee4645d5fe7e5960dbb2e2c19314e86b6a73f"),
    68490: (620, (3, 4), "38e5c4659ea3b98212706e7aa1256ed4a05ec12fce35c9d1427246b136338ac4"),
    68850: (816, (13,), "4734a787ffce851ebb10a79c11ecfb2e4c346bc3e9c463235429834c77d70053"),
    69150: (815, (14, 15, 16), "6fc740c926c2e927152934ed59f8da9cfaf652aef71d17d08ec7d3f1d20f49f4"),
    69184: (818, (28,), "b7b69ef7b6e198271dd001cfa1b8b6bdc8cd819dd6e2f3dffe37a70a3d292078"),
}
_FILES = {
    397: "e27-xter-hw/spawns/397.json", 398: "e27-xter-hw/spawns/398.json",
    613: "spawns-sb/613.ambient.json", 620: "spawns-sb/620.ambient.json",
    622: "spawns-sb/622.ambient.json", 815: "spawns-shb/815.json",
    816: "spawns-shb/816.json", 818: "spawns-shb/818.json",
}
_FIELDS = "cd701227f2bbb3e8f01e347ef5d77030332d9e6e080240f01bb94a5b42a6a193"
_ERRORS = (KeyError, ValueError, TypeError, AttributeError, IndexError, StopIteration, OverflowError, OSError)
_SEQ = "p1:GetQuestSequence(p0:GetQuestId())"


def _verified(ctx):
    zone, scenes, expected = _REVIEW[ctx["id"]]
    _check(ctx["root"] == batch.ROOT and
           _digest([ctx[k] for k in ("raw", "story", "definition", "dispatch")]) == expected)
    return zone, list(scenes)


def _field(root, zone):
    data = Path("data/original-client")
    index = batch.read(root, data / "ambient-expansion.json")
    _check(index["version"] == 1 and _digest([[index["zones"][str(z)], index["sources"][str(z)]]
                                              for z in sorted(_FILES)]) == _FIELDS)
    path = root / data / _FILES[zone]
    _check(path.resolve(strict=True) == path and 0 < path.stat().st_size < 2_000_000)
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    _check(batch.digest(raw) == index["sources"][str(zone)])
    field = json.loads(raw)
    _check(field["schemaVersion"] == 1 and field["territory"]["territoryType"] == zone)
    return index["zones"][str(zone)], field["ambient"]


def _levels(field, zone, base, name, label, hint, qty):
    pairs, groups = field
    _check(pairs.count([base, name]) == 1)
    group = _one(g for g in groups if g["bnpcBase"]["value"] == base and g["bnpcName"]["id"]["value"] == name)
    points = group["points"]
    _check(group["groupKey"] == f"{zone}.ambient.{name}.{base}" and
           group["bnpcName"]["tcName"]["value"] == label and
           group["count"] == len(points) == len({p["instanceId"] for p in points}))
    # Type 51 marks the search hint, not a private spawn or kill-credit boundary.
    # Require enough distinct observed anchors inside it. Retain the levels of
    # the exact ambient group, never a range computed from the player's level.
    center = hint["position"][::2]
    _check(sum(math.dist(p["position"][::2], center) <= hint["radius"] for p in points) >= qty)
    return sorted({p["level"] for p in points})


def _counter(key):
    return {"expr": f"p1:GetQuest{key}(p0:GetQuestId())"}


def _ambient_placement(q, kill, listener, name):
    placement = kill["placement"]
    if q in (68019, 68037):
        # SB-2 emits one null Level record for a zero layout listener.
        # An actual Level, even a partial one, needs independent review.
        row = _one(placement["levelRows"])
        fields = {"levelRow", "territoryId", "position", "radius", "levelType"}
        _check(placement["instances"] == 1 and set(row) == fields | {"evidence"}
               and all(row[k] is None for k in fields) and listener["layoutInstanceId"] == 0
               and listener["uint8A"] == 9 and kill["nameStatus"] == "bound-text-macro")
    else:
        _check(placement["levelRows"] == []
               and listener["layoutInstanceId"] == (0 if q == 67148 else name))


def _objectives(ctx, step, zone):
    story, raw, seq = ctx["story"], ctx["raw"], step["seq"]
    _check(step["type"] == "kill" and step["kinds"] == ["kill"] and step["kills"]
           and not any(step.get(k) for k in ("alsoTypes", "targetEnpc", "targetEobj", "emotes", "eventRanges"))
           and not any(v["completesStep"] for v in step["interactions"]))
    quest = story["objectives"]
    todos = [t for t in quest["todos"] if t["completesSeq"] == seq]
    listeners = _one(s for s in quest["sequences"] if s["seq"] == seq)["listeners"]
    enemies = [v for v in listeners if v["role"] == "enemy-target"]
    field = _field(ctx["root"], zone)
    rows = zip(step["kills"], step["todos"], step["counters"], step["areaRows"], todos, enemies, strict=True)
    result = []
    for i, (kill, local, var, area, todo, listener) in enumerate(rows):
        base, qty, idx = kill["bnpcBaseId"], kill["qty"], kill["todoIndex"]
        hint = _one(todo["levelDetails"])
        key = f"ENEMY{i}"
        _check(base == raw["defines"][key]["value"] == listener["id"]
               == _one(p["value"] for p in story["questParams"] if p["instruction"] == key)
               and listener["kind"] == "BNpcBase"
               and idx == todo["index"] == local["index"] == area["todoIndex"] == listener["todoIndex"] == var["todoIndex"]
               and qty == todo["qty"] == local["qty"] > 0
               and todo["levels"] == [area["levelRow"]] == [hint["levelId"]]
               and area["territoryId"] == hint["territoryId"] == zone and hint["levelType"] == area["levelType"] == 51
               and area["position"] == hint["position"] and area["radius"] == hint["radius"] > 0)
        macros = {v["sheet"]: v["id"] for v in local["textMacros"]}
        if ctx["id"] == 68850:
            # No BNpcName macro. The nonzero listener condition, not a fuzzy text
            # match or a reference candidate alone, selects the observed name.
            name = _one(kill["listenerConditionValues"])
            label = _one(v["name"] for v in kill["referenceCandidates"] if v["bnpcNameId"] == name)
        else:
            name = macros["BNpcName"]
            label = _one(v["name"] for v in kill["names"] if v["bnpcNameId"] == name)
        _ambient_placement(ctx["id"], kill, listener, name)
        levels = _levels(field, zone, base, name, label, hint, qty)
        branch = " and ".join([f"not (p2 == {j})" for j in range(idx)] + [f"p2 == {idx}"])
        call = _one(v for v in raw["hooks"]["GetTodoArgs"]["steps"] if v.get("condition") == branch)
        if ctx["id"] == 68019:
            # The one carapace is a checkbox. GetEventItems, checked below
            # at both sequence 3 and FINISH, owns the actual item count.
            checked = _one(v for v in raw["hooks"]["IsTodoChecked"]["steps"] if v.get("condition") == branch)
            _check((seq, idx, qty, macros["EventItem"]) == (3, 2, 1, 2002094)
                   and var["var"] is None and var["max"] is None
                   and call["args"] == [0, 0] and checked["args"] == [True])
            counter = "UI8BH"
        else:
            counter = var["var"]
            _check(var["max"] == qty and call["args"] == [_counter(counter), qty])
        result.append(dict(baseId=base, nameId=name, zone=zone, levels=levels, quantity=qty,
                           counter=counter, item=macros.get("EventItem", 0), reportCounter=""))
    _items(ctx, seq, result)
    return result


def _guard(var, end, final=False):
    tests = [f"not ({var} == SEQ_{j})" for j in range(end)]
    return " and ".join(tests + [f"{var} == SEQ_" + ("FINISH" if final else str(end))])


def _items(ctx, seq, rows):
    raw, story = ctx["raw"], ctx["story"]
    if not story["itemsUsed"]:
        _check(all(not v["item"] for v in rows) and "GetEventItems" not in raw["hooks"])
        return
    held, report, empty = raw["hooks"]["GetEventItems"]["steps"]
    _check(held["condition"] == _guard(_SEQ, seq) and report["condition"] == _guard(_SEQ, seq + 1, True)
           and empty["args"] == [] and len(held["args"]) == len(report["args"]) == 3 * len(rows))
    for i, (row, item) in enumerate(zip(rows, story["itemsUsed"], strict=True)):
        key = f"ITEM{i}"
        _check(item["instruction"] == key and row["item"] == item["eventItemId"] == raw["defines"][key]["value"])
        # EventItem counts change slots at 255 for the two drops of 68490.
        report_var = _one(k for k in ("UI8BH", "UI8BL") if report["args"][3*i+1] == _counter(k))
        if ctx["id"] in (68019, 68037):
            _check(report_var == row["counter"] == "UI8BH")
        for call, counter in ((held, row["counter"]), (report, report_var)):
            _check(call["args"][3*i:3*i+3] == [{"define": key}, _counter(counter), False])
        row["reportCounter"] = report_var


def _npc(ctx, step, scenes):
    from msq_steps import _target

    target = _target(ctx, step, "npc")
    interaction = _one(v for v in step["interactions"] if v["completesStep"])
    entry = _one(v for v in ctx["dispatch"]["interactions"] if v["sequence"] == step["seq"] and v["completesStep"])
    key = interaction["actorDefine"]
    _check(target[0] == interaction["actorId"] == entry["actor"]["id"] == ctx["raw"]["defines"][key]["value"]
           and key == entry["actor"]["define"] and entry["trigger"] == interaction["trigger"] == "talk"
           and interaction["scenes"] == [v["scene"] for v in entry["scenes"]]
           and interaction["scenes"][-1] == scenes[-1])
    site = validate_site(ctx, "npc", *target, scenes)
    _check(site["scenes"] == scenes)
    return site, key


def _report(ctx, stage, scenes, rows):
    wild, step = ctx["definition"]["steps"][-2:]
    site, receiver = _npc(ctx, step, scenes)
    raw, items = ctx["raw"], ctx["definition"]["items"]
    script = {v["scene"]: v["steps"] for v in raw["scenes"]}
    trades = [(n, v) for n, calls in script.items() for v in calls if v["method"] == "NpcTrade"]
    reward = _one(v for v in script[scenes[-1]] if v["method"] == "QuestReward")
    _check(step["type"] == "report" and step["seq"] == 255 and site["actor"] == ctx["story"]["target"]["id"])
    if not trades:
        _check(not items["tradeScenes"] and "GetNpcTradeItems" not in raw["hooks"]
               and stage == dict(seq=255, op="complete", sites=[site], block=""))
        return stage

    _check(stage == batch.blocked(255, "site-report-handover"))
    n, trade = _one(trades)
    info, empty = raw["hooks"]["getNpcTradeItemInfo"]["steps"]
    fields = [f"{i+1}={{1=ITEM{i}, 2={v['quantity']}, 3=false, 4=0, 5=0, 6=0, 7=0, 8=0}}"
              for i, v in enumerate(rows)]
    _check(n == scenes[0] and items["tradeScenes"] == [n] and not empty["args"]
           and info["condition"] == _guard("p2", wild["seq"]+1, True) + " and p3 == " + receiver
           and info["args"] == [{"expr": "{" + ", ".join(fields) + "}[p1]"}]
           and trade["args"] == [{"define": "NPC_TRADE_INVENTORY_MODE_EVENT"}, None, None, len(rows)])
    success, cancel = [v for v in script[n] if v["method"] == "return"]
    undo = _one(v for v in script[scenes[-1]] if v["method"] == "CancelNpcTrade")
    _check(success["condition"] == f"ret#{trade['id']} == 1" and success["args"] == [{"result": trade["id"]}]
           and not cancel["args"] and undo["condition"] == f"not (ret#{reward['id']})")
    if ctx["id"] == 67144:
        _check(site["clips"] == [8] and [v["cutsceneIds"] for v in script[8] if v["method"] == "PlayCutScene"]
               == [[807], [808], [809], [810], [811]])
    elif ctx["id"] == 68037:
        # Dispatch only assigns the reward. The trade and intervening
        # conversation both address Cirina before the final movie.
        _check(scenes == [2, 3, 4] and receiver == "ACTOR0" and site["clips"] == [4] and not site["fade"]
               and [v["cutsceneIds"] for v in script[4] if v["method"] == "PlayCutScene"] == [[1436]]
               and all(any(v["method"] == "Talk" and v["actor"] == "target" and v["speakerKey"] == "CIRINA"
                           for v in script[n]) for n in (2, 3)))
    elif ctx["id"] == 69150:
        _check("謝謝，我收下了" in _one(v["text"] for v in script[15] if v["method"] == "Talk"))
    site["tradeItems"] = [v["item"] for v in rows]
    return dict(seq=255, op="complete", sites=[site], block="")


def _intro(ctx):
    step = ctx["definition"]["steps"][1]
    raw = ctx["raw"]
    script = {s["scene"]: s["steps"] for s in raw["scenes"]}
    talk = ctx["id"] == 67148
    scenes = [4] if talk else [4, 5]
    site, key = _npc(ctx, step, scenes)
    lines = [v for v in script[scenes[-1]] if v["method"] == "Talk"]
    _check(key == "ACTOR3" and step["seq"] == 1 and site["fade"] and not site["clips"]
           and _one(v for v in step["interactions"] if v["completesStep"])["nextSequenceOnComplete"] == 2)
    if talk:
        _check(step["type"] == "talk" and lines[0]["actor"] == "target" and lines[0]["speakerKey"] == "MARCECHAMP"
               and any("收集3份" in v["text"] for v in lines))
    else:
        # As with 69925, this pairing is static: the sole investigation action,
        # empty handler and immediately following dialogue. Never a plain talk.
        params = ctx["story"]["questParams"]
        _check(step["type"] == "investigate" and raw["defines"]["LOC_BIND_ACTOR1"]["value"] == site["instance"]
               and [v["value"] for v in params if v["instruction"].startswith("EVENTACTION")] == [53]
               and raw["defines"]["EVENTACTION0"]["value"] == 53
               and script[4] == [dict(kind="return", method="return", args=[], i=0)]
               and "塔羅斯" in lines[0]["text"] and "收集3袋" in lines[-1]["text"])
        site["eventAction"] = 53
    return dict(seq=1, op="talk" if talk else "wait", sites=[site], block="")


def resolve_intro(ctx, stages):
    """Return the reviewed pre-hunt contact only at the original gap."""
    try:
        reason = {67148: "scene-unbound", 69150: "investigate"}[ctx["id"]]
        _verified(ctx)
        _check(stages[1:] == [batch.blocked(1, reason), batch.blocked(2, "kill"),
                              batch.blocked(255, "site-report-handover")] and not stages[0]["block"])
        return _intro(ctx)
    except _ERRORS:
        return None


def resolve(ctx, stages):
    """Return the wild step and its verified report together, or leave both closed."""
    try:
        zone, scenes = _verified(ctx)
        steps = ctx["definition"]["steps"]
        _check([v["seq"] for v in stages] == [v["seq"] for v in steps]
               and not any(v["block"] for v in stages[:-2]) and stages[0]["op"] == "accept"
               and stages[-2] == batch.blocked(steps[-2]["seq"], "kill"))
        if ctx["id"] in (67148, 69150):
            _check(_digest(stages[1]) == _digest(_intro(ctx)))
        rows = _objectives(ctx, steps[-2], zone)
        wild = dict(seq=steps[-2]["seq"], op="wild", sites=[], block="", objectives=rows)
        return wild, _report(ctx, stages[-1], scenes, rows)
    except _ERRORS:
        return None
