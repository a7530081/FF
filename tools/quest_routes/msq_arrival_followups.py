"""Review the companion objective of two native territory arrivals as one route."""
import msq_arrival as arrival
import msq_delivery as trade
import msq_landing as landing
import msq_sites as sites
from msq_area_evidence import _check, _one


# The TC script, journal, definition and dispatch are reviewed as a set.
_SOURCES = {
    67877: "1634484873e34a4bab7a3e2f2dfbd7fe620951c5aee5b5c101bbcb29aceed9b1",
    68838: "ab4705232bb42c898ac0342832657227d8837754a99f7fd94430eda4de86eaa0",
}
_ERRORS = (ValueError, TypeError, KeyError, AttributeError, OSError, IndexError, OverflowError)


def _review(ctx):
    _check(landing._digest([ctx[k] for k in ("raw", "story", "definition", "dispatch")]) == _SOURCES[ctx["id"]])


def _steward_pin(ctx, seq, entry, source):
    """The two adjacent speakers at 2 and 4 distinguish the steward from the knight."""
    import msq_steps as st

    raw, d = ctx["raw"], ctx["dispatch"]
    listeners = st._objective_listeners(ctx, seq, entry)
    cross = d["e28"]["crossCheck"]
    names = [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq]
    knight = _one(v for v in d["interactions"] if v["headScene"] == 4)
    _check(seq == 1 and names == ["ACTOR1", "ACTOR0"] and cross["readable"] and cross["orderConsistent"]
           and not cross["violations"] and not cross.get("conflicts") and not d["noScene"]
           and [raw["defines"][k]["value"] for k in names] == [v["id"] for v in listeners] == [1017719, 1015596]
           and entry["actor"]["id"] == 1017719 and entry["actor"]["name"] == listeners[0]["name"]
           and entry["completesStep"] and entry["confidence"] == "order-dp" and entry["alignCost"] == 0
           and not source["pinned"] and not entry["needsFadeOrZoneMove"] and not source["needsFadeOrZoneMove"]
           and knight["sequence"] == 1 and knight["actor"]["id"] == ctx["story"]["issuer"]["id"] == 1015596
           and not knight["completesStep"] and d["unusedScenes"] == [dict(scene=2, role="talk")])
    st._verify_hook(raw, seq, names)
    for n, key in ((1, "HOUSEFORTEMPSKNIGHT02242"), (2, "BORELSTEWARD"), (4, "HOUSEFORTEMPSKNIGHT02242")):
        lines = [v for v in raw["scenes"][n]["steps"] if v["kind"] == "talk"]
        _check(lines and all(v["speakerKey"] == key and v["text"] for v in lines))
        if n == 2:
            _check(len(lines) == 4 and all(v["actor"] == "target" for v in lines)
                   and "總管" in lines[1]["text"])


def _steward(ctx):
    import msq_steps as st

    raw, step = ctx["raw"], ctx["definition"]["steps"][1]
    st._qualification(ctx, 1)
    target = st._target(ctx, step, "npc")
    _check(target[:3] == (1017719, 6432902, 419)
           and st._witness(ctx, step, "npc", target[0], 2, pin_check=_steward_pin) == [3])
    st._script(ctx, [2, 3])
    pair = raw["scenes"][3]["steps"]
    _check([v["method"] for v in pair] == ["BeginCutScene", "PlayCutScene", "PlayBGM", "PlayCutScene",
           "EndCutScene", "Skip", "return"] and not any(v.get("condition") for v in pair))
    # Keep the original optional quest check inside the arrival film.
    films = [(n, v) for n in (3, 5) for v in raw["scenes"][n]["steps"] if v["method"] == "PlayCutScene"]
    _check([(n, v["cutsceneIds"]) for n, v in films] == [(3, [1253]), (3, [1254]), (5, [1255])]
           and [(v["args"][0]["define"], v["cutsceneIds"][0]) for _, v in films]
           == [(v["instruction"], v["cutsceneId"]) for v in ctx["story"]["cutscenes"]]
           and films[-1][1]["args"][1:] == [None, {"select": {"if": "p1:IsQuestCompleted(QUEST0) == true",
                                                              "then": 1, "else": 0}}]
           and raw["defines"]["QUEST0"]["value"] == 65580)
    site = sites.validate_site(ctx, "npc", *target, [2, 3])
    _check(site["clips"] == [3] and site["fade"] is False)
    return dict(seq=1, op="talk", sites=[site], block="")


def _book(ctx):
    """The item is obtained only at the correct shelf. Other shelf messages are decoys."""
    import msq_steps as st

    raw = ctx["raw"]
    step = ctx["definition"]["steps"][3]
    shelf = st._search_area(ctx, step, 4)
    site = _one(shelf["sites"])
    obj, item = _one(step["todos"])["textMacros"]
    _check(shelf["op"] == "interact" and site["scenes"] == [9] and not site["clips"]
           and site["actor"] == obj["id"] == 2009809 and site["instance"] == 7926353 and site["territory"] == 819
           and obj["sheet"] == "EObj" and item["sheet"] == "EventItem" and item["id"] == 2002530
           and item["name"] == _one(ctx["story"]["itemsUsed"])["name"])
    for n in (9, 11, 13):
        line, reply = raw["scenes"][n]["steps"]
        _check(line["method"] == "SystemTalk" and not line.get("condition")
               and line["text"] == ("找到了《" + item["name"] + "》！" if n == 9 else "這裡沒有要找的書。"))
        trade._reply(reply, [])
    return shelf


def _handover(ctx, step, following):
    import msq_steps as st

    _check(step == ctx["definition"]["steps"][4] and step["type"] == "deliver-item"
           and step["seq"] == 4 and following == 255 and _one(step["todos"])["qty"] == 1)
    st._qualification(ctx, 4)
    raw = ctx["raw"]
    target = st._target(ctx, step, "npc")
    group = [v for v in ctx["dispatch"]["interactions"] if v["sequence"] == 4]
    entry = _one(v for v in group if v["completesStep"])
    binding = _one(v for v in step["interactions"] if v["completesStep"])
    _check(target[:3] == (1027226, 7788917, 819) and group[0] is entry
           and entry["confidence"] == binding["confidence"] == "order-exact" and binding["pinned"]
           and entry["actor"]["id"] == binding["actorId"] == target[0] and entry["playPlan"] == binding["playPlan"]
           and [v["scene"] for v in entry["scenes"]] == binding["scenes"] == [18, 19]
           and all(v["headScene"] == 18 and v["nextSequenceOnComplete"] == following and v["trigger"] == "talk"
                   and v["handsOverItems"] and not v["hasCutscene"] and not v["needsFadeOrZoneMove"]
                   and not v["startsQuestBattle"] for v in (entry, binding)))
    trade._listener(ctx, step, group, target, False)
    item = trade._item(ctx, step, following, entry, binding, False)
    first, second = entry["playPlan"]
    gate = second["when"]
    _check(item == 2002530 and first == dict(scene=18, playAfter=None, when=None)
           and second["scene"] == 19 and second["playAfter"] == 18 and gate["op"] == "=="
           and type(gate["returnIndex"]) is type(gate["value"]) is int and (gate["returnIndex"], gate["value"]) == (0, 1))
    calls = raw["scenes"][18]["steps"]
    info, unpack, setup, choice = calls[6:10]
    _check([v["method"] for v in calls[6:10]] == ["getNpcTradeItemInfo", "unpack", "SetNpcTradeItem", "NpcTrade"]
           and info["id"] == 9 and info["args"] == [trade._LOOP, {"expr": trade._SEQ}, {"expr": "p2:GetBaseId()"}]
           and unpack["args"] == [{"result": 9}] and setup["args"] == [trade._LOOP, {"expr": "unpack(ret#9)"}]
           and all(v["condition"] == "for loop" for v in (info, unpack, setup))
           and not choice.get("condition") and choice["id"] == 12 and choice["args"] == [trade._MODE, None, None, 1])
    cond = "ret#12 == 1"
    _check(all(not v.get("condition") and v["kind"] in st._PRESENTATION for v in calls[:6])
           and all(v.get("condition") == cond and v["kind"] in ("animation", "wait", "talk") for v in calls[10:-2])
           and [v["i"] for v in calls if v["kind"] == "talk"] == [4, 15, 16]
           and all(v["speakerKey"] == "MOREN" and v["actor"] == "target" for v in calls if v["kind"] == "talk"))
    trade._reply(calls[-2], [{"result": 12}], cond)
    trade._reply(calls[-1], [])
    head, tail = entry["scenes"]
    _check(head["returns"] == [dict(cond=cond, args='[{"result": 12}]'), trade._EMPTY]
           and tail["returns"] == [trade._EMPTY] and tail["hasFade"] and tail["role"] == "talk")
    st._script(ctx, [19])
    after = raw["scenes"][19]["steps"]
    _check(all(v["method"] == "UpdownDolly" for v in after if v.get("condition"))
           and {v["speakerKey"] for v in after if v["kind"] == "talk"} == {"MOREN", "ALISAIE", "ALPHINAUD"})
    site = sites.validate_site(ctx, "npc", *target, [18, 19])
    _check(site["fade"] is True and not site["clips"])
    return dict(seq=4, op="deliver", sites=[dict(site, eventItem=item)], block="")


def delivery(ctx, step, following):
    """Independently recheck the extended delivery shape for the shared validator."""
    try:
        if ctx["id"] == 68838:
            _review(ctx)
            _book(ctx)
            return _handover(ctx, step, following)
    except _ERRORS:
        pass
    return None


def bind(ctx, stages):
    """Recover both gaps or keep the exact input. Entry into the territory remains mandatory."""
    import msq_steps as st
    import msq_batch as batch

    try:
        q = ctx["id"]
        if q not in _SOURCES:
            return stages
        _review(ctx)
        gaps = {v["seq"]: v["block"] for v in stages if v["block"]}
        plan = ({1: "scene-gap", 2: "objective-unknown"} if q == 67877
                else {1: "objective-unknown", 4: "deliver-item"})
        _check(gaps == plan and stages == [sites.make_offer(ctx), *st.make_steps(ctx), sites.make_report(ctx)])
        result = list(stages)
        seq, marker, zone, scene = (2, 6433928, 433, 5) if q == 67877 else (1, 7929608, 844, 2)
        if q == 67877:
            result[1] = _steward(ctx)
        else:
            _check(result[3] == _book(ctx))
            result[4] = _handover(ctx, ctx["definition"]["steps"][4], 255)
        step = ctx["definition"]["steps"][seq]
        result[seq] = arrival.resolve(ctx, step, stages[seq + 1]["seq"], gaps[seq])
        site = _one(result[seq]["sites"])
        _check(result[seq]["op"] == "arrival" and result[seq]["seq"] == seq and site["actor"] == 5020000
               and site["instance"] == marker and site["territory"] == zone != _one(result[seq - 1]["sites"])["territory"]
               and site["scenes"] == site["clips"] == [scene] and not site["fade"]
               and all(not v["block"] and "move" not in _one(v["sites"]) for v in result)
               and not batch.unbound_content(ctx, result))
        return result
    except _ERRORS:
        return stages
