"""Reviewed TC deliveries with independent objectives sharing one event item.

tradeCount is the number of units consumed by one confirmed hand-over, from
getNpcTradeItemInfo. The ToDo quantity of one counts a recipient, not units.
heldFrom is the first GetEventItems sequence (UI8BH before the first trade).
tradeCounter is the quantity field for the current delivery sequence. Its
remaining amount includes later sequences. For 69176 the three recipients
take five each (15 -> 10 -> 5 -> 0). For 69918 five take one each and the
last unit belongs to Maxima in the next sequence (6 -> 1 -> 0). These initial
totals are inferred from the required trades. Rebuild the quantity from
outstanding recipients. A flag marks only that recipient's completed reply.
"""
import json
import math
from typing import NamedTuple

import msq_batch as batch
import msq_sites as sites
from msq_delivery import _branch, _check, _one, _reply, _LOOP, _MODE, _SEQ
from msq_landing import _digest, review_pops


# Raw script, story, definition, dispatch and the unmodified route. This also
# pins the exceptional displaced scene runs and cosmetic dialogue conditions.
_SOURCE = {
    69176: "15943c3c73441cde5e5a520b3e18dd565ddee8136465d9e95d3069a77fa2c860",
    69918: "174f0899b6641b94ff11916a75b8bb87d700ea87e72ca2f4d1656f6a6d030cd6",
}
_ERRORS = (ValueError, TypeError, KeyError, IndexError, AttributeError, OSError, OverflowError)


class Recipient(NamedTuple):
    define: str
    actor: int
    instance: int
    flag: str
    scene: int
    speaker: str


# The phase key is the native sequence, not the automatic scene alignment.
_PHASES = {
    69176: {3: (
        Recipient("ACTOR7", 1030240, 7943559, "UI8BL", 35, "MAGNUS"),
        Recipient("ACTOR10", 1030243, 7943562, "UI8AL", 37, "RHONRON"),
        Recipient("ACTOR11", 1030244, 7943563, "UI8BH", 39, "KAISHIRR"))},
    69918: {3: (
        Recipient("ACTOR10", 1038811, 8949622, "UI8CL", 26, "ARUHNSENNA"),
        Recipient("ACTOR11", 1038812, 8949623, "UI8AL", 29, "SICARD"),
        Recipient("ACTOR12", 1038813, 8949624, "UI8BH", 32, "LYSE"),
        Recipient("ACTOR13", 1038814, 8949626, "UI8BL", 35, "LUCIA"),
        Recipient("ACTOR14", 1038815, 8949627, "UI8CH", 38, "CIRINA")),
        4: (Recipient("ACTOR15", 1038816, 8949628, "UI8AL", 44, "MAXIMA"),)},
}
# Item, units per hand-over, quantity field in every inventory-visible phase.
_ITEMS = {
    69176: (2002611, 5, {1: "UI8BH", 2: "UI8BH", 3: "UI8CH"}),
    69918: (2003226, 1, {2: "UI8BH", 3: "UI8DH", 4: "UI8BH"}),
}


def _inventory(ctx, phases):
    q = ctx["id"]
    item, units, fields = _ITEMS[q]
    raw, story, data = ctx["raw"], ctx["story"], ctx["definition"]["items"]
    hooks = raw["hooks"]
    source = _one(story["itemsUsed"])
    _check(raw["defines"]["ITEM0"]["value"] == item == source["eventItemId"]
           and source["instruction"] == "ITEM0" and source["name"]
           and _one(v["value"] for v in story["questParams"] if v["instruction"] == "ITEM0") == item
           and all(_one(data["eventItems"])[k] == v for k, v in source.items()))
    *rows, end = hooks["GetEventItems"]["steps"]
    recorded = []
    for call, (seq, var) in zip(rows, fields.items(), strict=True):
        _reply(call, [{"define": "ITEM0"}, {"expr": f"p1:GetQuest{var}(p0:GetQuestId())"}, False],
               _branch(_SEQ, seq))
        recorded.append(dict(sequence=seq, label="client-lua-static",
                             items=[dict(define="ITEM0", eventItemId=item, var=var)]))
    _reply(end, [])
    _check(data["eventItemVars"] == ctx["dispatch"]["eventItemVars"] == recorded)
    # Both game hooks bind the sequence and receiver. This excludes the
    # ambient NPCs the monotone alignment assigned to scenes 35/37/39.
    entries = [(seq, t) for seq, targets in phases.items() for t in targets]
    _check(data["tradeScenes"] == [t.scene for _, t in entries])
    *info, end = hooks["getNpcTradeItemInfo"]["steps"]
    _reply(end, [])
    *calls, result, end = hooks["GetNpcTradeItems"]["steps"]
    _check(len(calls) == 2 * len(entries))
    table = "{1={1=ITEM0, 2=" + str(units) + ", 3=false, 4=0, 5=0, 6=0, 7=0, 8=0}}[p1]"
    for i, (row, (seq, target)) in enumerate(zip(info, entries, strict=True)):
        _reply(row, [{"expr": table}], _branch("p2", seq) + " and p3 == " + target.define)
        for n in (2*i, 2*i+1):
            call = calls[n]
            _check(call["id"] == n and call["method"] == "getNpcTradeItemInfo"
                   and call["args"] == [_LOOP, {"param": 1}, {"param": 2}]
                   and call["condition"] == _branch("p1", seq) + " and p2 == " + target.define
                   + " and for loop" * (n % 2 + 1))
    _reply(result, [{"expr": "{1=ret#" + str(len(calls)-1) + "[?loop-var]}"}])
    _reply(end, [])


def _guards(ctx, seq, targets):
    hooks = ctx["raw"]["hooks"]
    prefix = _branch(_SEQ, seq)
    for target in targets:
        guard = prefix + " and p3 == " + target.define
        for name in ("IsAcceptEvent", "IsAnnounce"):
            ops = [op for op in hooks[name]["steps"] if op.get("condition", "").startswith(guard + " ")
                   or op.get("condition") == guard]
            # 69918 has separate repeat lines at 28, 31, 34, 37, 40.
            # Only IsAnnounce hides these five markers after the first visit.
            if name == "IsAnnounce" or ctx["id"] == 69176 or seq == 4:
                _reply(ops.pop(0), [False], guard + f" and 1 <= p1:GetQuest{target.flag}(p0:GetQuestId())")
            _reply(_one(ops), [True], guard)
        prefix += " and not (p3 == " + target.define + ")"


def _scene(ctx, script, seq, target):
    n, voice = target.scene, target.speaker
    dispatch = ctx["dispatch"]
    entry = _one(v for v in dispatch["interactions"] if v["headScene"] == n)
    head, tail = entry["scenes"]
    _check(entry["handsOverItems"] and [head["scene"], tail["scene"]] == [n, n+1]
           and (head["role"], tail["role"]) == ("item-hand-over", "talk")
           and head["speakers"] == [voice] and voice in tail["speakers"]
           and _one(entry["tradeItems"])["eventItemId"] == _ITEMS[ctx["id"]][0])
    first, second = entry["playPlan"]
    when = second["when"]
    _check(first == dict(scene=n, playAfter=None, when=None)
           and (second["playAfter"], second["scene"]) == (n, n+1)
           and (when["returnIndex"], when["op"], when["value"]) == (0, "==", 1))
    if ctx["id"] == 69176:
        _check(entry["sequence"] == 2 and entry["confidence"] == "order-dp"
               and entry["actor"]["id"] != target.actor
               and any(v["sequence"] == seq and v["actor"]["id"] == target.actor
                       for v in dispatch["noScene"]))
    else:
        _check(entry["sequence"] == seq and entry["actor"]["id"] == target.actor)
    # The earlier ambient line identifies the speaker independently of the
    # displaced offer. Both the trade and its successful reply use this voice.
    earlier = _one(v for v in dispatch["interactions"]
                   if v["sequence"] == 2 and v["actor"]["id"] == target.actor)
    _check(earlier["scenes"][0]["speakers"] == [voice])
    for body in (script[n], script[n+1]):
        lines = [op for op in body if op["method"] == "Talk" and op["actor"] == "target"]
        _check(lines and all(op["speakerKey"] == voice and op["text"] for op in lines))
    trade = _one(op for op in script[n] if op["method"] == "NpcTrade")
    _check(trade["args"] == [_MODE, None, None, 1] and not trade.get("condition")
           and _one(op for op in script[n] if op["method"] == "getNpcTradeItemInfo")["args"]
           == [_LOOP, {"expr": _SEQ}, {"expr": "p2:GetBaseId()"}])
    success, cancel = [op for op in script[n] if op["method"] == "return"]
    _reply(success, [{"result": trade["id"]}], f"ret#{trade['id']} == 1")
    _reply(cancel, [])
    _reply(_one(op for op in script[n+1] if op["method"] == "return"), [])
    _check(not any(op["kind"] in ("move", "trade", "cutscene", "ui") for op in script[n+1]))


def _delivery(ctx, script, table, seq, targets):
    from msq_steps import _qualification

    _qualification(ctx, seq)
    q, sheet, raw = ctx["id"], ctx["story"]["objectives"], ctx["raw"]
    item, units, fields = _ITEMS[q]
    step = ctx["definition"]["steps"][seq]
    _check(step["type"] == "deliver-item" and step["kinds"] == ["talk"]
           and not any(step.get(k) for k in ("alsoTypes", "kills", "targetEobj", "emotes", "eventActionId")))
    _guards(ctx, seq, targets)
    cross = ctx["dispatch"]["e28"]["crossCheck"]
    listeners = _one(v["listeners"] for v in sheet["sequences"] if v["seq"] == seq)
    names = [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq]
    _check(cross["readable"] and not cross.get("conflicts") and not cross["violations"]
           and names[:len(targets)] == [t.define for t in targets]
           and [v["id"] for v in listeners if v["role"] in ("area-target", "target")]
           == [t.actor for t in targets])
    todos = [t for t in sheet["todos"] if t["completesSeq"] == seq]
    stage = dict(seq=seq, op="deliver", sites=[], block="")
    if len(targets) > 1:
        stage["counter"] = ""  # Separate one-bit objectives, no shared progress field.
    rows = zip(targets, todos, step["todos"], step["counters"], step["targetEnpc"], strict=True)
    for index, (target, todo, local, count, actor) in enumerate(rows):
        i, var = todo["index"], target.flag
        listener, dest = listeners[index], _one(todo["targets"])
        _check(i == local["index"] == actor["todoIndex"] == listener["todoIndex"]
               and count == dict(todoIndex=i, var=var, max=0, label="client-lua-static")
               and var != fields[seq] and todo["qty"] == local["qty"] == listener["uint8A"] == 1
               and _one(local["textMacros"])["id"] == item and todo["text"] == local["text"]
               and actor["name"] == dest["name"] == raw["defines"][target.define]["name"]
               and actor["name"] in todo["text"] and actor["role"] == listener["role"] == dest["role"]
               and actor["enpcBaseId"] == dest["id"] == listener["id"]
               == raw["defines"][target.define]["value"] == target.actor)
        for hook, args in (("GetTodoArgs", [{"expr": f"p1:GetQuest{var}(p0:GetQuestId())"}, 0]),
                           ("IsTodoChecked", [True])):
            _reply(raw["hooks"][hook]["steps"][i+1], args, _branch("p2", i, prefix=""))
        zone, position = actor["territoryId"], actor["position"]
        hint = _one(todo["levelDetails"])
        npc = _one(v for v in table["npcs"] if v["instanceId"] == target.instance)
        _check(zone == table["territory"] == hint["territoryId"] == actor["npcTable"]["territory"]
               and target.instance == actor["levelRow"] == actor["npcTable"]["instanceId"]
               and npc["enpcBaseId"] == target.actor and npc["name"] == actor["name"]
               and npc["layer"] == actor["npcTable"]["layer"] == "QST_" + raw["nativeId"].split("_")[0]
               and _one(h for h in npc["handlers"] if h["kind"] == "Quest"
                        and h["handlerId"] == h["questId"] == q)["role"] == "involved")
        if q == 69176:
            _check(hint["levelType"] == 51 and hint["object"] == 0
                   and actor["areaRows"] == [hint["levelId"]] == [7943583]
                   and math.dist(position, hint["position"]) < hint["radius"])
        else:
            _check(hint["levelType"] == 8 and hint["object"] == target.actor
                   and hint["levelId"] == target.instance and hint["position"] == position)
        _scene(ctx, script, seq, target)
        pair = [target.scene, target.scene+1]
        site = sites.validate_site(ctx, "npc", target.actor, target.instance, zone, position, pair)
        _check(site["scenes"] == pair and not site["clips"] and site["fade"] is (q == 69176 or seq == 4))
        site.update(eventItem=item, tradeCount=units, tradeCounter=fields[seq], heldFrom=min(fields))
        if len(targets) > 1:
            site["flag"] = var
        stage["sites"].append(site)
    return stage


def _palace(ctx, script, result):
    """Pin the one movie and two palace endpoints. The transit timing is inferred
    from the next required territory and the last trade's fade, not a move opcode.
    """
    from msq_steps import _qualification, _target

    _qualification(ctx, 1)
    raw, story, step = ctx["raw"], ctx["story"], ctx["definition"]["steps"][1]
    actor, instance, zone, pos = _target(ctx, step, "npc")
    anchor = _one(v for v in step["interactions"] if v["completesStep"])
    _check((actor, instance, zone) == (1024065, 7074874, 621) and anchor["actorId"] == actor
           and anchor["scenes"] == [10] and anchor["nextSequenceOnComplete"] == 2)
    # Three client-side presentation arguments. All branches keep clip 2624.
    params = {v["instruction"]: v["value"] for v in story["questParams"]}
    for key, value in (("CUT_SCENE_00", 2624), ("QST_COMP_CHK_00", 66617),
                       ("QST_COMP_CHK_01", 68761), ("QST_COMP_CHK_03", 69568),
                       ("LOC_QST_CHECK_JOBWHM_01", 67261), ("TERRITORYTYPE0", 737)):
        _check(raw["defines"][key]["value"] == params[key] == value)
    clip = _one(op for op in script[10] if op["method"] == "PlayCutScene")
    _check(clip["cutsceneIds"] == [2624] and clip["cutsceneFiles"] == ["data/story/cutscenes/2624.json"]
           and not clip.get("condition") and clip["args"] == [
               {"define": "CUT_SCENE_00"}, None,
               {"select": {"if": "p1:IsQuestCompleted(QST_COMP_CHK_00) == true", "then": 1, "else": 0}},
               {"select": {"if": "not p1:IsQuestCompleted(QST_COMP_CHK_01)", "then": 0, "else": 1}},
               {"select": {"if": "p1:IsQuestCompleted(QST_COMP_CHK_03) == true", "then": 1, "else": 0}}])
    _reply(_one(op for op in script[10] if op["method"] == "return"), [])
    point = sites._placement(ctx, "npc", actor, instance, zone, pos)
    gate = dict(kind="npc", actor=actor, instance=instance, territory=zone, position=point,
                scenes=[10], clips=[10], fade=False)
    result[1] = dict(seq=1, op="talk", sites=[gate], block="")
    markers = review_pops(ctx)
    for seq, pop, dest, xyz, yaw in (
        (1, 8949637, 737, (249.564, 122.0, -361.009), -3.10845218),
        (4, 8949642, 621, (752.802, 70.0, 534.5), 1.8789933),
    ):
        current, following = (_one(result[i]["sites"]) for i in (seq, seq+1))
        _check(markers[pop]["pin"] == (dest, pop, "QST_AktKmb103", xyz, yaw)
               and following["territory"] == dest != current["territory"]
               and math.dist(xyz, following["position"]) < 5)
        current["move"] = dict(territory=dest, pop=pop, position=list(xyz), yaw=yaw)


def bind(ctx, route):
    """Return a fresh, fully evidenced projection or leave the whole route closed."""
    try:
        q = ctx["id"]
        if type(q) is not int or q not in _SOURCE or type(route) is not list:
            return None
        docs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
        _check(ctx["root"] == batch.ROOT and _digest(docs + [route]) == _SOURCE[q])
        phases = _PHASES[q]
        script = sites._script(ctx)
        _inventory(ctx, phases)
        zone = 814 if q == 69176 else 737
        table = json.loads(sites._zone_file(ctx, zone)[0].read_bytes())
        result = list(route)
        for seq, targets in phases.items():
            _check(route[seq] == batch.blocked(seq, "deliver-item"))
            result[seq] = _delivery(ctx, script, table, seq, targets)
        if q == 69918:
            _palace(ctx, script, result)
        _check(not any(v["block"] for v in result) and not batch.unbound_content(ctx, result))
        return result
    except _ERRORS:
        return None


def matches(ctx, stage):
    """Attest changed stages only, never untouched or partly substituted sites."""
    from msq_steps import make_steps

    try:
        q, seq = ctx["id"], stage["seq"]
        if type(q) is int and q in _SOURCE and type(seq) is int and (
                seq in _PHASES[q] or q == 69918 and seq == 1):
            original = [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)]
            route = bind(ctx, original)
            return route is not None and stage == route[seq] and _digest(stage) == _digest(route[seq])
    except _ERRORS:
        pass
    return False
