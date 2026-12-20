"""Reviewed TC collections with a single native report trade.

collectSeq counts distinct successful field interactions. Each adds one unit
to UI8BH. collectStart is the quantity already held on entering that stage,
and tradeCount is the exact stack requested by the report NPC. Multi-contact
interviews can instead carry one notebook for their entire duration (68171).
For 68870 only collectInstance grants a topic in collectField. The report
reads the same topic from UI8BH, independent of the other interview flags.
"""
import json
import math
from typing import NamedTuple

import msq_batch as batch
import msq_sites as sites
from msq_delivery import _branch, _check, _one, _reply, _LOOP, _MODE, _SEQ
from msq_landing import _digest
from msq_multi import _branches, _counter
from msq_report_trade import _hooks as _single_hooks


# Parsed script, story, XDEF, dispatch and unmodified route. Includes all
# ambient listeners, ignored alternatives, menus and empty scene handlers.
_SOURCE = {
    67141: "210db6327dea1ee09989cd14c5020c9b635c929b2fa1b8c2a090a8cf30d9c3c8",
    68000: "a9be031dacd64aeda76a08b00cf182a705da4b2ce351c05965c8824f45f4936a",
    68001: "a0757dc498ed6010043af8911a2194e00412f53bbec70f15368af7fecc19d698",
    68058: "3b4df817b73b5b7a1e4b85992ad708310936068a25bea181c9e42b51fdbef8d0",
    68171: "c9e1b39af2385ea644b31e50c33445ac696aefe820cbe3ad729ea755be62772a",
    68172: "180997e2e29cd65a65375fb99c76e71f90e7760de5535ea7250d7ff22c811b4c",
    68842: "5ca29223c82001556e9ada4583011cbc0611df4c0d5eb847bb6cf07685236e27",
    68870: "c0d239e8f86a16c03e85f381b29b915798796f80ed0d8102461f92aae4bf8dd9",
    69303: "790e367cf7a800025bd70ff8a95adb74b0ae2e52ae8e6a269594ee3e80ca65f5",
}
_ERRORS = (ValueError, KeyError, TypeError, IndexError, AttributeError, OSError, OverflowError)


class Report(NamedTuple):
    item: int
    first: int            # First sequence exposing the quantity, possibly zero
    actor: int
    instance: int
    define: str
    speaker: str
    trade: int
    units: int = 1
    initial: int = 0


_REPORTS = {
    67141: Report(2001578, 1, 1012601, 5853406, "ACTOR5", "KIGHTLEADER01605", 15, 3),
    68000: Report(2002109, 1, 1020416, 6844545, "ACTOR7", "CONRAD", 20),
    68001: Report(2002110, 2, 1020422, 6844551, "ACTOR7", "FLAMECOURIER", 37, 3),
    68058: Report(2002178, 5, 1020239, 6850073, "ACTOR11", "HIEN", 42),
    68171: Report(2002076, 0, 1019470, 6865819, "ACTOR0", "BEVES", 7),
    68172: Report(2002077, 1, 1019476, 6865846, "ACTOR0", "AHELISSA", 14, 6, 2),
    68842: Report(2002533, 2, 1028970, 7921497, "ACTOR4", "THANCRED", 19),
    68870: Report(2002551, 2, 1029231, 7945484, "ACTOR1", "ALMET", 20),
    69303: Report(2002971, 2, 1027757, 7823472, "ACTOR6", "TOLSHSAATH", 43),
}

# Sequence, zone, EventAction, first empty scene, and quest-layer placements
# in native listener order. TC EventAction column 2 in seconds: 1=2, 3=5,
# 7=5, 23=1. The host times each visit separately.
_OBJECTS = {
    67141: (1, 397, 1, 5, ((2005432, 5853416), (2005433, 5853417), (2005434, 5853418))),
    68001: (2, 635, 23, 19, ((2008158, 6844548), (2008159, 6844549), (2008160, 6844550))),
    68058: (5, 614, 1, 35, ((2007931, 6850077),)),
    68172: (2, 635, 7, 4, ((2007951, 6869657), (2007952, 6869658),
                           (2007953, 6869659), (2007954, 6869662))),
    68842: (2, 816, 3, 9, ((2009816, 7926100),)),
}

# Actor, layout, first dialogue, voice, individual flag if required.
_CONTACTS = {
    68000: ((1020411, 6844540, 10, "WISCAR", None),),
    68058: ((1019285, 6844069, 6, "HANAME", "UI8BL"),
            (1019286, 6844070, 8, "KAIDATE", "UI8AL"),
            (1019287, 6844072, 10, "MOTOJIRO", "UI8BH")),
    68171: ((1019473, 6865831, 2, "HROTMAR", None),
            (1019490, 6866845, 3, "HUGHOC", None),
            (1019476, 6865846, 4, "AHELISSA", None),
            (1019486, 6866736, 5, "ORELLA", None)),
    68870: ((1027717, 7819206, 9, "KORILLE", "UI8CH"),
            (1027711, 7819200, 11, "NYMET", "UI8AL"),
            (1027712, 7819201, 13, "LOYMET", "UI8BH"),
            (1027719, 7819208, 15, "SHOINA", "UI8BL")),
}


def _objective(ctx, seq, actors, kind, flags=()):
    from msq_steps import _qualification

    _qualification(ctx, seq)
    step = ctx["definition"]["steps"][seq]
    sheet, raw = ctx["story"]["objectives"], ctx["raw"]
    todo = _one(t for t in sheet["todos"] if t["completesSeq"] == seq)
    local = _one(step["todos"])
    listeners = _one(t["listeners"] for t in sheet["sequences"] if t["seq"] == seq)
    names = [v["actorDefine"] for v in ctx["dispatch"]["e28"]["crossCheck"]["listenerOrder"]
             if v["sequence"] == seq]
    targets = [t for t in listeners if t["role"] in ("target", "area-target")]
    _check(step["seq"] == seq and step["type"] == kind and step["kinds"] == [kind]
           and not any(step.get(k) for k in ("kills", "emotes", "alsoTypes", "questBattleId"))
           and local["index"] == todo["index"] and local["text"] == todo["text"]
           and local["qty"] == todo["qty"] == len(actors) == len(todo["levelDetails"])
           and actors == [v["id"] for v in targets] == [v["id"] for v in todo["targets"]]
           and targets == listeners[:len(actors)] and all(v["uint8A"] == 1
               and v["todoIndex"] == todo["index"] for v in targets)
           and [raw["defines"][name]["value"] for name in names] == [v["id"] for v in listeners])
    counter = None
    if len(actors) > 1:
        counter = _counter(ctx, step, todo)
        _check(counter == ("UI8AH" if flags else "UI8AL"))
    else:
        _check(step["counters"] == [dict(todoIndex=todo["index"], var="UI8AL", max=0,
                                        label="client-lua-static")])
    if flags:
        # The offer has no listener branch when the issuer is alone.
        prior = sorted({v["sequence"] for v in ctx["dispatch"]["e28"]["crossCheck"]["listenerOrder"]
                        if v["sequence"] < seq})
        prefix = " and ".join([f"not ({_SEQ} == SEQ_{i})" for i in prior] + [f"{_SEQ} == SEQ_{seq}"])
        for name, flag in zip(names[:len(flags)], flags, strict=True):
            branch = prefix + " and p3 == " + name
            for key in ("IsAcceptEvent", "IsAnnounce"):
                rows = raw["hooks"][key]["steps"]
                _reply(_one(v for v in rows if v.get("condition") == branch), [True], branch)
            guard = branch + f" and 1 <= p1:GetQuest{flag}(p0:GetQuestId())"
            _reply(_one(v for v in raw["hooks"]["IsAnnounce"]["steps"] if v.get("condition") == guard),
                   [False], guard)
            prefix += " and not (p3 == " + name + ")"
    else:
        _check(_branches(raw, seq, names, len(actors), "UI8AL") == len(actors))
    return step, todo, counter


def _contacts(ctx, script):
    from msq_steps import _script

    q = ctx["id"]
    pins = _CONTACTS[q]
    flags = [row[4] for row in pins if row[4]]
    seq = 2 if q == 68870 else 1
    step, todo, counter = _objective(ctx, seq, [row[0] for row in pins], "talk", flags)
    stage = dict(seq=seq, op="talk", sites=[], block="")
    if counter:
        stage["counter"] = counter
    actors = step["targetEnpc"]
    if q == 68870:
        # This XDEF has no direct targetEnpc rows. Join all four native
        # listeners to their quest handlers and the four map circles.
        _check(not actors)
        table = json.loads(sites._zone_file(ctx, 817)[0].read_bytes())
        actors = [_one(v for v in ctx["definition"]["sceneActors"] if v["enpcBaseId"] == t["id"])
                  for t in todo["targets"]]
    for i, (pin, actor, level) in enumerate(zip(pins, actors, todo["levelDetails"], strict=True)):
        base, instance, n, voice, flag = pin
        zone, point = actor["territoryId"], actor["position"]
        _check(actor["enpcBaseId"] == base and actor["levelRow"] == instance == actor["npcTable"]["instanceId"]
               and (q == 68870 or actor["todoIndex"] == todo["index"]) and zone == level["territoryId"])
        if q == 68870:
            npc = _one(v for v in table["npcs"] if v["enpcBaseId"] == base)
            _check(zone == 817 and level["levelType"] == 51 and level["object"] == 0
                   and math.dist(point, level["position"]) < level["radius"]
                   and npc["instanceId"] == instance and npc["name"] == actor["name"] == todo["targets"][i]["name"]
                   and _one(v for v in npc["handlers"] if v["kind"] == "Quest"
                            and v["questId"] == v["handlerId"] == q)["role"] == "involved")
        elif q == 68000:
            # Meffrid's keepsake. Wiscar speaks as a bound bystander. The next
            # scene is his own talk, not a second objective or a timed search.
            _check(level["levelType"] == 51 and math.dist(level["position"], point) < level["radius"]
                   and any(v["method"] == "SystemTalk" and "梅弗里德" in v["text"] and "<28>" in v["text"]
                           for v in script[n]) and not any(p["instruction"].startswith("EVENT")
                           for p in ctx["story"]["questParams"]))
        else:
            _check(level["levelType"] == 8 and level["object"] == base
                   and level["levelId"] == instance and math.dist(level["position"], point) < .01)
        _script(ctx, [n])
        _check({v["speakerKey"] for v in script[n] if v["method"] == "Talk"} == {voice})
        site = sites.validate_site(ctx, "npc", base, instance, zone, point, [n])
        _check(site["scenes"] == [n] and not site["clips"] and not site["fade"])
        if flag:
            # 68058 gives each contact a separate repeat and later ambient line.
            for other in ((n+1, 18+i) if q == 68058 else (n+1,)):
                _check({v["speakerKey"] for v in script[other] if v["method"] == "Talk"} == {voice})
            site["flag"] = flag
        stage["sites"].append(site)
    if q == 68171:
        _check(any("記在上面" in v.get("text", "") and "<28>" in v["text"] for v in script[1])
               and any("記在<28>" in v.get("text", "") for v in script[7]))
    if q == 68870:
        scene, line = _one((n, op) for n, ops in script.items() for op in ops if op["method"] == "SystemTalk")
        _check(scene == 9 and not line.get("condition") and "和寇櫟的對話" in line["text"]
               and "獲得了話題——「關於靈光衛的所在地」" in line["text"])
    return stage


def _voices(script, n):
    return {v["speakerKey"] for v in script[n] if v["method"] == "Talk"}


def _objects(ctx, script):
    q = ctx["id"]
    seq, zone, action, first, pins = _OBJECTS[q]
    step, todo, counter = _objective(ctx, seq, [row[0] for row in pins], "interact-eobj")
    key = "EVENT_ACTION_SEARCH" if q == 67141 else "EVENTACTION0"
    _check(ctx["raw"]["defines"][key]["value"] == action and not step["targetEnpc"]
           and [(p["instruction"], p["value"]) for p in ctx["story"]["questParams"]
                if p["instruction"].startswith("EVENT")] == [(key, action)])
    # The acceptance occupies two scenes. Every earlier listener accounts
    # for one more, plus 68058's three independently checked repeat lines.
    # The report must start exactly after these pairs and the ambient lines.
    sequences = ctx["story"]["objectives"]["sequences"]
    before = sum(len(v["listeners"]) for v in sequences if v["seq"] < seq)
    active = _one(v["listeners"] for v in sequences if v["seq"] == seq)
    objects = [v for v in active if v["kind"] == "EObj"]
    _check(first == 2 + before + (3 if q == 68058 else 0)
           and first + len(active) + len(objects) == _REPORTS[q].trade
           and active[:len(objects)] == objects
           and len(objects) == (3 if q == 68842 else len(pins)))
    # Empty handlers are meaningful. The last incidental NPC before these
    # two runs has its own empty scene (4 or 18). The six that follow are
    # the three first/continuation pairs, ending just before the next speaker.
    if q in (67141, 68001):
        boundary = "ALPHINAUD" if q == 67141 else "FLAMECOURIER"
        _reply(_one(script[first-1]), [])
        _check(_voices(script, first+6) == {boundary})
    if q == 68172:
        lines = [v["text"] for v in script[2] if v["method"] == "Talk"]
        _check(any("6束<28>" in t and "只有2束" in t for t in lines)
               and any("剩下的4束" in t for t in lines)
               and _voices(script, 3) == _voices(script, 12) == {"AHELISSA"})
    table = json.loads(sites._zone_file(ctx, zone)[0].read_bytes())
    stage = dict(seq=seq, op="wait", sites=[], block="")
    if counter:
        stage["counter"] = counter
    for i, (pin, obj, level) in enumerate(zip(pins, step["targetEobj"], todo["levelDetails"], strict=True)):
        base, instance = pin
        row = _one(v for v in table["eobjs"] if v["eobjBaseId"] == base)
        point = row["position"]
        _check(obj["eobjId"] == ctx["raw"]["defines"][f"EOBJECT{i}"]["value"] == base
               and row["instanceId"] == instance and row["name"] == obj["name"]
               and row["layer"] == "QST_" + ctx["raw"]["nativeId"].split("_")[0]
               and table["territory"] == level["territoryId"] == zone)
        if level["levelType"] == 51:
            _check(level["object"] == 0 and math.dist(level["position"], point) < level["radius"])
        else:
            _check(level["levelType"] == 45 and level["object"] == base
                   and level["levelId"] == instance and math.dist(level["position"], point) < .01)
        n = first + 2*i
        _reply(_one(script[n]), [])
        if q == 68842:
            # Only 10 announces a find. The later menus affect presentation,
            # all branches have the same unconditional empty return.
            for j, text in ((10, "找到<28>了！"), (12, "沒有找到"), (14, "沒有找到")):
                msg = next((v for v in script[j] if v["method"] == "SystemTalk"), None)
                _check(msg and not msg.get("condition") and msg["text"].startswith(text))
            _check([(v["id"], v.get("condition")) for v in script[10] if v["method"] == "Menu"]
                   == [(5, None), (17, "not (ret#5 == 1)")]
                   and {v["method"] for v in script[10]} <= {"Menu", "Talk", "SystemTalk", "Wait",
                       "LookAt", "WaitForActionTimeline", "PlayActionTimeline", "CancelActionTimeline", "return"})
            _reply(_one(v for v in script[10] if v["method"] == "return"), [])
        else:
            _reply(_one(script[n+1]), [])
        site = sites.validate_site(ctx, "eobj", base, instance, zone, point, [n, n+1])
        _check(site["scenes"] == [n, n+1] and not site["fade"] and not site["clips"])
        stage["sites"].append(dict(site, eventAction=action))
    return stage


def _orella(ctx, route, script):
    from msq_steps import _qualification, _script, _target

    # The order-only dispatch assigned the courier's ambient line 8 to
    # Orella. Her explicit instruction to obtain the medicine is in 7.
    _qualification(ctx, 1)
    target = _target(ctx, ctx["definition"]["steps"][1], "npc")
    _check(target[:3] == (1019486, 6866736, 635) and _one(route[1]["sites"])["scenes"] == [8]
           and _voices(script, 7) == _voices(script, 36) == {"ORELLA"}
           and _voices(script, 8) == _voices(script, 25) == {"FLAMECOURIER"}
           and any("醫院" in op.get("text", "") and "<28>" in op["text"] for op in script[7]))
    _script(ctx, [7])
    return dict(seq=1, op="talk", sites=[sites.validate_site(ctx, "npc", *target, [7])], block="")


def _bag(ctx, script, result):
    """69303. Distinguish the staged actor equipment from the field search."""
    from msq_steps import _qualification, _script, _target

    _qualification(ctx, 1)
    first = ctx["definition"]["steps"][1]
    target = _target(ctx, first, "npc")
    binding = _one(v for v in first["interactions"] if v["completesStep"])
    _check(target[:3] == (1027757, 7823472, 818) and binding["actorId"] == target[0]
           and binding["scenes"] == [8] and binding["nextSequenceOnComplete"] == 2
           and "TOLSHSAATH" in _voices(script, 8))
    # Neither equipment change acts on the player or the field target.
    for n, actor in ((8, 7), (44, 8)):
        equip = _one(v for v in script[n] if v["method"] == "Equip")
        spawn = _one(v for v in script[n] if v["method"] == "CreateCharacter" and v["id"] == actor)
        _check(spawn["args"][0] == {"define": "LOC_ACTOR_TOLSHSAATH"}
               and equip["actor"] == f"${actor} (LOC_ACTOR_TOLSHSAATH)"
               and equip["args"][0] == {"define": "EQUIP_TYPE_WEAPON"})
    _reply(_one(v for v in script[8] if v["method"] == "return"), [])
    contact = sites.validate_site(ctx, "npc", *target, [8])
    _check(contact["fade"] and not contact["clips"])
    result[1] = dict(seq=1, op="talk", sites=[contact], block="")

    step, todo, _ = _objective(ctx, 2, [2010814], "interact-eobj")
    # Action 53 is inferred from the sole action parameter between EOBJECT0
    # and ITEM0 plus four matching empty headers. Only the first yields loot.
    params = [(v["instruction"], v["value"]) for v in ctx["story"]["questParams"]]
    index = params.index(("EOBJECT0", 2010814))
    _check(params[index+1:index+3] == [("EVENTACTION0", 53), ("ITEM0", 2002971)]
           and [n for k, n in params if k.startswith("EVENTACTION")] == [53]
           and ctx["raw"]["defines"]["EVENTACTION0"]["value"] == 53
           and _one(step["targetEobj"])["eobjId"] == 2010814)
    for n in (15, 18, 20, 22):
        _reply(_one(script[n]), [])
        text = _one(v["text"] for v in script[n+1] if v["method"] == "SystemTalk")
        _check(("發現<28>了！" if n == 15 else "沒有找到") in text)
    _script(ctx, [16, 17])
    _check("THANCRED" in _voices(script, 17))
    hint = _one(todo["levelDetails"])
    table = json.loads(sites._zone_file(ctx, 818)[0].read_bytes())
    row = _one(v for v in table["eobjs"] if v["eobjBaseId"] == 2010814)
    _check(row["layer"] == "QST_LucKmh107_002" and row["instanceId"] == 8260230
           and hint["territoryId"] == 818 and hint["levelId"] == 8260291 and hint["levelType"] == 51
           and math.dist(row["position"], hint["position"]) < hint["radius"])
    site = sites.validate_site(ctx, "eobj", 2010814, 8260230, 818, row["position"], [15, 16, 17])
    _check(site["fade"] and not site["clips"])
    result[2] = dict(seq=2, op="wait", sites=[dict(site, eventAction=53)], block="")


def _stack(ctx, spec, collection):
    hooks, items = ctx["raw"]["hooks"], ctx["definition"]["items"]
    seq = collection["seq"]
    topic = ctx["id"] == 68870
    if topic:
        source = _one(v for v in collection["sites"] if v["instance"] == 7819206)
        _check(collection["counter"] == "UI8AH" and collection["op"] == "talk" and seq == 2
               and source["scenes"] == [9] and source["actor"] == 1027717 and spec.units == 1
               and all(v["flag"] != "UI8CL" for v in collection["sites"]))
    else:
        _check(collection["counter"] == "UI8AL" and collection["op"] == "wait"
               and spec.units == spec.initial + len(collection["sites"]))
    end = seq + 1
    window = [*range(spec.first, end), 255]
    fields = {n: "UI8CL" if topic and n == seq else "UI8BH" for n in window}
    _check(items["eventItemVars"] == ctx["dispatch"]["eventItemVars"] == [
        dict(sequence=n, label="client-lua-static", items=[dict(define="ITEM0", eventItemId=spec.item, var=fields[n])])
        for n in window])
    *calls, last = hooks["GetEventItems"]["steps"]
    for n, call in zip(window, calls, strict=True):
        _reply(call, [{"define": "ITEM0"}, {"expr": f"p1:GetQuest{fields[n]}(p0:GetQuestId())"}, False],
               _branch(_SEQ, end if n == 255 else n, finish=n == 255))
    _reply(last, [])
    info, last = hooks["getNpcTradeItemInfo"]["steps"]
    pattern = "{1={1=ITEM0, 2=" + str(spec.units) + ", 3=false, 4=0, 5=0, 6=0, 7=0, 8=0}}[p1]"
    _reply(info, [{"expr": pattern}], _branch("p2", end, finish=True) + " and p3 == " + spec.define)
    _reply(last, [])
    one, two, result, last = hooks["GetNpcTradeItems"]["steps"]
    for i, op in enumerate((one, two)):
        _check(op["method"] == "getNpcTradeItemInfo" and op["id"] == i
               and op["args"] == [_LOOP, {"param": 1}, {"param": 2}]
               and op["condition"] == _branch("p1", end, finish=True) + " and p2 == " + spec.define
               + " and for loop" * (i+1))
    _reply(result, [{"expr": "{1=ret#1[?loop-var]}"}])
    _reply(last, [])
    values = dict(heldFrom=seq, collectSeq=seq, collectStart=spec.initial, tradeCount=spec.units)
    if topic:
        values.update(collectInstance=source["instance"], collectField=fields[seq])
    return values


def _transaction(ctx, script, spec, reward):
    head, tail = script[spec.trade], script[reward]
    _check(_voices(script, spec.trade) == {spec.speaker}
           and [n for n, ops in script.items() for op in ops if op["method"] == "NpcTrade"] == [spec.trade]
           and [n for n, ops in script.items() for op in ops if op["method"] == "QuestReward"] == [reward])
    info = _one(v for v in head if v["method"] == "getNpcTradeItemInfo")
    setup = _one(v for v in head if v["method"] == "SetNpcTradeItem")
    trade = _one(v for v in head if v["method"] == "NpcTrade")
    _check(info["args"] == [_LOOP, {"expr": _SEQ}, {"expr": "p2:GetBaseId()"}]
           and setup["args"] == [_LOOP, {"expr": f"unpack(ret#{info['id']})"}]
           and trade["args"] == [_MODE, None, None, 1] and not trade.get("condition"))
    success, empty = [op for op in head if op["method"] == "return"]
    _reply(success, [{"result": trade["id"]}], f"ret#{trade['id']} == 1")
    _reply(empty, [])
    give, done, cancel = [op for op in tail if op["method"] in ("QuestReward", "QuestCompleted", "CancelNpcTrade")]
    cond = f"ret#{give['id']}"
    _check(give["method"] == "QuestReward" and give["args"] == [{"param": 2}, {"param": 1}]
           and not give.get("condition") and done["method"] == "QuestCompleted" and done["condition"] == cond
           and cancel["method"] == "CancelNpcTrade" and cancel["condition"] == f"not ({cond})")
    selection, empty = [op for op in tail if op["method"] == "return"]
    _reply(selection, [{"result": give["id"]}, {"expr": cond + "[1]"}])
    _reply(empty, [])
    if ctx["id"] == 68842:
        # The dispatcher recorded scene 21 by itself. Keep the item trade,
        # Thancred's reply and the clip that also opens the reward UI.
        _check(_voices(script, 20) == {"THANCRED"} and any(
            "就是這個" in v.get("text", "") for v in script[20]))
        _reply(_one(v for v in script[20] if v["method"] == "return"), [])
        film = _one(v for v in tail if v["method"] == "PlayCutScene")
        _check(film["i"] < give["i"] and not film.get("condition")
               and film["args"] == [{"define": "CUTSCENE0"}] and film["cutsceneIds"] == [1987]
               and ctx["raw"]["defines"]["CUTSCENE0"]["value"] == 1987)


def _report(ctx, script, collection):
    from msq_steps import _qualification, _target

    _qualification(ctx, 255)
    q, d, raw = ctx["id"], ctx["definition"], ctx["raw"]
    spec = _REPORTS[q]
    step = d["steps"][-1]
    target = _target(ctx, step, "npc")
    local = _one(step["todos"])
    item = _one(ctx["story"]["itemsUsed"])
    if q == 68870:
        _check(not local["textMacros"] and local["text"] == "向奧梅展示話題"
               and item["name"] == "話題「關於靈光衛的所在地」")
    else:
        macro = _one(local["textMacros"])
        _check(macro["sheet"] == "EventItem" and macro["id"] == spec.item and item["name"] == macro["name"])
    entry = _one(v for v in ctx["dispatch"]["interactions"] if v["sequence"] == 255 and v["completesStep"])
    _check(target[:2] == (spec.actor, spec.instance) and ctx["story"]["target"]["id"] == spec.actor
           and entry["actor"]["define"] == spec.define and entry["actor"]["id"] == spec.actor
           and raw["defines"][spec.define]["value"] == spec.actor and entry["confidence"] == "structure"
           and d["items"]["tradeScenes"] == [spec.trade] and item["instruction"] == "ITEM0"
           and item["eventItemId"] == raw["defines"]["ITEM0"]["value"] == spec.item
           and _one(p["value"] for p in ctx["story"]["questParams"] if p["instruction"] == "ITEM0") == spec.item)
    reward = spec.trade + (2 if q == 68842 else 1)
    if q != 68842:
        start, reply = entry["playPlan"]
        when = reply["when"]
        _check(start["scene"] == reply["playAfter"] == spec.trade and reply["scene"] == reward
               and (when["returnIndex"], when["op"], when["value"]) == (0, "==", 1))
    _transaction(ctx, script, spec, reward)
    order = list(range(spec.trade, reward+1))
    site = sites._location(ctx, False, order)
    _check(site == sites.validate_site(ctx, "npc", *target, order)
           and site["clips"] == ([reward] if q == 68842 else [])
           and site["fade"] is (q in (68000, 68001, 68058, 68870, 69303)))
    if spec.units > 1 or q == 68870:
        quantity = _stack(ctx, spec, collection)
    else:
        held = _single_hooks(ctx, spec.item, spec.first, spec.define)
        _check(held == (1 if q == 68171 else 255))
        quantity = dict(heldFrom=held)
    site.update(eventItem=spec.item, rewardScene=reward, **quantity)
    return dict(seq=255, op="complete", sites=[site], block="")


def bind(ctx, route):
    """Only expose pickups and their validated turn-in as one complete route."""
    try:
        q = ctx["id"]
        if type(q) is not int or q not in _SOURCE or type(route) is not list:
            return None
        docs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
        _check(ctx["root"] == batch.ROOT and _digest(docs + [route]) == _SOURCE[q]
               and route[-1] == batch.blocked(255, "site-report-handover"))
        script = sites._script(ctx)
        result = list(route)
        if q in _CONTACTS:
            contact = _contacts(ctx, script)
            result[contact["seq"]] = contact
        if q == 68001:
            result[1] = _orella(ctx, route, script)
        if q in _OBJECTS:
            result[-2] = _objects(ctx, script)
        if q == 69303:
            _bag(ctx, script, result)
        result[-1] = _report(ctx, script, result[-2])
        _check(not any(v["block"] for v in result) and not batch.unbound_content(ctx, result))
        return result
    except _ERRORS:
        return None


def matches(ctx, stage):
    """Do not certify unaffected, reordered, partial or cross-quest sites."""
    from msq_steps import make_steps

    try:
        q, n = ctx["id"], stage["seq"]
        if type(q) is int and q in _SOURCE and type(n) is int and 0 < n <= 255:
            base = [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)]
            result = bind(ctx, base)
            i = -1 if n == 255 else n
            return (result is not None and base[i] != result[i] and result[i] == stage
                    and _digest(stage) == _digest(result[i]))
    except _ERRORS:
        pass
    return False
