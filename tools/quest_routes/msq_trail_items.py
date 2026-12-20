"""Offline source projection for 68009. This is deliberately not a route binder.

GetEventItems reads the quantity, and NpcTrade requests one copy. Neither
writes the inventory. The same portrait remains usable at FINISH. In seq 5
UI8BH changes meaning from quantity to the third recipient's flag. A host
cannot simply carry that byte over or grant five copies from the trade count.
"""
import msq_batch as batch
from msq_delivery import _branch, _check, _one, _reply, _LOOP, _MODE, _SEQ
from msq_landing import _digest


# Pin the reviewed script, quest, XDEF and dispatch, including the unassigned
# trade scenes. The XDEF's seq 5 talk heads (27/30/33) never call NpcTrade.
_SOURCE = "443e2b3221c43ed4ac88f3e268536349e7df81553f2969d4379cdd33107ef841"
_MARKERS = "work/codex/cache/territories/e3t1/scene/markers.json"
_PICTURE = "EVENT_PICTRUE_MAIN_QUEST_400_2"
# Sequence, base, instance, trade scene, reply speaker, IsAnnounce flag.
_TRADES = (
    (3, 1018982, 6654180, 14, "KARAKU", None),
    (4, 1019002, 6654205, 20, "KOTOKAZE", None),
    (5, 1020469, 6843840, 25, "KUGANEFERRYMAN", "UI8BL"),
    (5, 1020470, 6843841, 28, "KUGANECAPTAIN", "UI8AL"),
    (5, 1020471, 6843842, 31, "RADZATHANMERCHANT", "UI8BH"),
)


def _locations(root):
    table = batch.read(root, "data/original-client/npcs/628.json", 32_000_000)
    _check(table["territory"] == 628 and table["bg"] == "e3t1")
    positions = {}
    for base, instance in [(1022086, 7005898), (1020472, 6843843),
                           *((t[1], t[2]) for t in _TRADES)]:
        npc = _one(x for x in table["npcs"] if x["instanceId"] == instance)
        _check(npc["enpcBaseId"] == base and npc["levelRow"]["row"] == instance
               and npc["levelRow"]["territory"] == 628
               and any(h.get("questId") == 68009 for h in npc["handlers"]))
        positions[base] = npc["position"]
    _check(_digest(positions) == "e0bf1c4443cbb6db29ebad36d3be04ac9d62ca4e049f62927abfd958bf9f16cf")
    markers = batch.read(root, _MARKERS, 4_000_000)["markers"]
    zone = _one(x for x in markers["eventRanges"] if x["InstanceId"] == 7005899)
    _check(zone["layer"] == "QST_StmBda204" and zone["layerId"] == 132083
           and zone["position"] == zone["transform"]["translation"] == [144.0066, 14.77572, 91.80325]
           and zone["transform"]["scale"] == [5, 5, 5]
           and zone["trigger"]["shape"] == "TriggerBoxShapeCylinder"
           and zone["trigger"]["enabled"] is False)
    return positions, zone


def _inventory(ctx, script):
    hooks, items = ctx["raw"]["hooks"], ctx["definition"]["items"]
    item = _one(ctx["story"]["itemsUsed"])
    _check(item == dict(instruction="ITEM0", eventItemId=2002099, name="尋人畫像")
           and ctx["dispatch"]["eventItemVars"] == items["eventItemVars"])
    *rows, end = hooks["GetEventItems"]["steps"]
    _reply(end, [])
    *uses, deny, end = hooks["IsEventItemUsable"]["steps"]
    _reply(deny, [False])
    _reply(end, [])
    fields = {}
    for i, (row, entry) in enumerate(zip(rows, items["eventItemVars"], strict=True), 1):
        seq, var = (255 if i == 6 else i), ("UI8CH" if i == 5 else "UI8BH")
        _reply(row, [{"define": "ITEM0"}, {"expr": f"p1:GetQuest{var}(p0:GetQuestId())"}, i > 1],
               _branch(_SEQ, i, finish=i == 6))
        _check(entry["sequence"] == seq and _one(entry["items"]) ==
               dict(define="ITEM0", eventItemId=2002099, var=var))
        fields[seq] = var
        if i > 1:
            tests = [f"not ({_SEQ} == SEQ_{j})" for j in range(2, i)]
            tests += [f"{_SEQ} == SEQ_{'FINISH' if i == 6 else i}", "p2:GetBaseId() == ACTOR6", "p3 == ITEM0"]
            _reply(uses[i-2], [True], " and ".join(tests))
    _check([n for n, ops in script.items() for op in ops if op["method"] == "LoadEventPicture"
            and op["args"] == [{"define": _PICTURE}]] == [1, 9, 10, 18, 23, 35, 41])
    line = _one(x for x in ctx["story"]["text"]["dialogue"] if x["row"] == 56)
    _check("也給你們一份" in line["text"] and any(x.get("speakerKey") == "ALPHINAUD"
           and x["text"] == line["text"] for x in script[1]))
    _check(any(x["method"] == "BindCharacter" and x["args"] == [{"define": "BIND_ACTOR_6"}]
               for x in script[9]) and any(x["method"] == "SystemTalk" for x in script[10]))
    return fields


def _handoffs(ctx, script, positions):
    hooks = ctx["raw"]["hooks"]
    *info, end = hooks["getNpcTradeItemInfo"]["steps"]
    _reply(end, [])
    _reply(hooks["GetTodoArgs"]["steps"][5], [{"expr": f"p1:GetQuestUI8AH(p0:GetQuestId())"}, 3],
           _branch("p2", 4, prefix=""))
    result = []
    for i, (row, (seq, base, instance, head, voice, flag)) in enumerate(zip(info, _TRADES, strict=True)):
        actor = f"ACTOR{i+7}"
        _check(ctx["raw"]["defines"][actor]["value"] == base
               and base in [x["id"] for x in ctx["story"]["objectives"]["todos"][seq-1]["targets"]])
        _reply(row, [{"expr": "{1={1=ITEM0, 2=1, 3=false, 4=0, 5=0, 6=0, 7=0, 8=0}}[p1]"}],
               _branch("p2", seq) + " and p3 == " + actor)
        body = script[head]
        lookup = _one(x for x in body if x["method"] == "getNpcTradeItemInfo")
        trade = _one(x for x in body if x["method"] == "NpcTrade")
        _check(lookup["args"] == [_LOOP, {"expr": _SEQ}, {"expr": "p2:GetBaseId()"}]
               and trade["args"] == [_MODE, None, None, 1] and not trade.get("condition"))
        yes, cancel = [x for x in body if x["method"] == "return"]
        _reply(yes, [{"result": trade["id"]}], f"ret#{trade['id']} == 1")
        _reply(cancel, [])
        _check(any(x["method"] == "Talk" and x.get("speakerKey") == voice and x["actor"] == "target"
                   for x in script[head+1]))
        if flag:
            guard = _branch(_SEQ, 5) + "".join(f" and not (p3 == ACTOR{k})" for k in range(9, i+7))
            guard += " and p3 == " + actor
            pair = [x for x in hooks["IsAnnounce"]["steps"] if x.get("condition", "").startswith(guard)]
            _check(len(pair) == 2)
            _reply(pair[0], [False], guard + f" and 1 <= p1:GetQuest{flag}(p0:GetQuestId())")
            _reply(pair[1], [True], guard)
        dispatch = _one(x for x in ctx["dispatch"]["interactions"]
                        if x["sequence"] == seq and x["actor"]["id"] == base)
        _check(dispatch["headScene"] == (head+2 if flag else head)
               and dispatch["handsOverItems"] is (flag is None))
        # Seq 5 has no dispatch edge from trade to reply. The ordered pair
        # and the speaker are evidence for review, not a host instruction.
        if flag:
            _check([x["role"] for x in ctx["dispatch"]["unusedScenes"]
                    if x["scene"] in (head, head+1)] == ["item-hand-over", "talk"]
                   and any(x.get("speakerKey") == voice for x in script[head+2]))
        else:
            first, second = dispatch["playPlan"]
            _check(first["scene"] == second["playAfter"] == head and second["scene"] == head+1
                   and second["when"]["value"] == 1)
        result.append(dict(seq=seq, actor=base, instance=instance, position=positions[base], units=1,
                           trade=head, reply=head+1, flag=flag, dispatchHead=dispatch["headScene"],
                           replyEvidence="order-and-speaker" if flag else "dispatch"))
    return result


def project(ctx):
    """Return read-only observations or None. Never emit operations or enable a step."""
    try:
        _check(type(ctx["id"]) is int and ctx["id"] == 68009 and ctx["lane"] == "sb-1" and ctx["root"] == batch.ROOT)
        _check(_digest([ctx[k] for k in ("raw", "story", "definition", "dispatch")]) == _SOURCE)
        script = {v["scene"]: v["steps"] for v in ctx["raw"]["scenes"]}
        for key, value in (("ITEM0", 2002099), ("ACTOR6", 5010000), ("BIND_ACTOR_6", 7005898),
                           ("EVENTRANGE0", 7005899), (_PICTURE, 531)):
            _check(ctx["raw"]["defines"][key]["value"] == value ==
                   _one(p["value"] for p in ctx["story"]["questParams"] if p["instruction"] == key))
        positions, zone = _locations(ctx["root"])
        return dict(id=68009, territory=628, item=2002099, offerScene=1, dialogueRow=56,
                    quantityFields=_inventory(ctx, script),
                    use=dict(seq=2, listener=5010000, picture=531, lyse=7005898, nearScene=9, hintScene=10,
                             previews={3: 18, 4: 23, 5: 35, 255: 41}, rangeId=zone["InstanceId"],
                             center=zone["position"], scale=zone["transform"]["scale"],
                             enabled=zone["trigger"]["enabled"]),
                    trades=_handoffs(ctx, script, positions), counter="UI8AH", maximum=3,
                    unresolved=["range-activation", "initial-quantity", "trade-consumption", "counter-reset"])
    except (ValueError, TypeError, KeyError, IndexError, AttributeError, OSError, OverflowError):
        return None
