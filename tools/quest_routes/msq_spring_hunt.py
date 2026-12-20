"""69929. Four surveys with two individual IsDying item targets.

TC Level, object layers and native listener evidence give the links below.
https://www.thonky.com/final-fantasy-xiv/quests/strange-bedfellows independently
confirms both kneeling targets use the chain. Neither that walkthrough nor
GetEventItems proves an initial stack size or a decrement per use.
"""
import json
import math

from msq_area_evidence import _check, _one
from msq_hunt import _bindings
from msq_landing import _digest
from msq_object_hunt import _enemy
from msq_sites import _zone_file, make_offer, make_report, validate_site


_ERRORS = (ValueError, TypeError, KeyError, IndexError, AttributeError, OSError, OverflowError)
_SEAL = "929ec048065534a5bffb0d637a6a87ed20d7251378a9cfa49f74e37d02cda848"
# Listener, EObj, instance, first handler, objective field, enemy Level, base.
_GROUPS = (
    (26, 2012108, 8951220, 28, "UI8AL", 0, 0),
    (27, 2012111, 8951218, 30, "UI8BH", 8952541, 14078),
    (30, 2012109, 8951219, 36, "UI8BL", 8952539, 14079),
    (33, 2012110, 8951221, 42, "UI8CH", 8952540, 14080),
)
# TC BNpcName 10987 is unique. 10984/10985/10986 have the same soldier
# label in TC. Use 10984 for display only, never for identity or credit.
_SAIGA = (10987, "野性賽加羚羊")
_SOLDIER = (10984, "被控制的帝國兵")
_CHAIN = 2003231


def _item(ctx, route):
    raw, story = ctx["raw"], ctx["story"]
    _check(_one(story["itemsUsed"]) == dict(instruction="ITEM0", eventItemId=_CHAIN, name="縛魔鎖")
           and raw["defines"]["ITEM0"]["value"] == _CHAIN
           and _one(route[5]["sites"])["scenes"] == [23] and _one(route[7]["sites"])["scenes"] == [49])
    gift = raw["scenes"][23]["steps"]
    _check(gift[29]["args"][0] == {"define": "ACTION_TIMELINE_EVENT_ITEM"}
           and gift[31]["speakerKey"] == "THANCRED" and "縛魔鎖" in gift[31]["text"])
    items = raw["hooks"]["GetEventItems"]["steps"]
    for row, seq in zip(items[:4], ("5", "6", "7", "FINISH"), strict=True):
        active = seq == "6"
        field = "UI8CL" if active else "UI8BH"
        _check(row["condition"].endswith(f" == SEQ_{seq}") and
               row["args"] == [dict(define="ITEM0"), dict(expr=f"p1:GetQuest{field}(p0:GetQuestId())"), active])
    usable = raw["hooks"]["IsEventItemUsable"]["steps"]
    for i in (1, 2):
        row = usable[2*i-1]
        _check(" == SEQ_6 and " in row["condition"]
               and row["condition"].endswith(f"p2:GetLayoutId() == ENEMY{i} and p3 == ITEM0")
               and row["args"] == [dict(expr="p2:IsDying()")])
    _check(usable[4]["args"] == [False])


def _bind(ctx, route):
    from msq_batch import read, unbound_content
    from msq_steps import _qualification

    root, raw, story = ctx["root"], ctx["raw"], ctx["story"]
    _check({v["seq"]: v["block"] for v in route if v["block"]} == {6: "kill"})
    sources = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
    binding = _bindings(root)["69929"]
    table = json.loads(_zone_file(ctx, 958)[0].read_bytes())
    objects = [v for v in table["eobjs"] if 2012108 <= v["eobjBaseId"] <= 2012111]
    native = read(root, "work/codex/ew-base/69929-field-item/verified.json")["placements"]["69929"]
    actions = [v["row"] for v in read(root, "work/codex/lookups/05-event-actions.json")["declared_parameter_ids"]
               if v["id"] == 50]
    _check(table["territory"] == 958 and _digest([*sources, binding, objects, native, route, actions]) == _SEAL)
    _qualification(ctx, 6)
    _item(ctx, route)
    step = ctx["definition"]["steps"][6]
    todo = _one(v for v in story["objectives"]["todos"] if v["completesSeq"] == 6)
    _check(todo["qty"] == len(objects) == 4 and step["type"] == "kill" and step["seq"] == 6
           and _one(step["counters"]) == dict(todoIndex=5, var="UI8AH", max=4, label="client-lua-static")
           and raw["hooks"]["GetTodoArgs"]["steps"][6]["args"] == [dict(expr="p1:GetQuestUI8AH(p0:GetQuestId())"), 4])
    # The same survey verb is used for all four targets. EVENTACTION1
    # follows ENEMY0 and is not used as a replacement for the item.
    _check(raw["defines"]["EVENTACTION0"]["value"] == 50 and _one(actions)["Name"] == "張望"
           and actions[0]["Name"] in todo["text"] and actions[0]["CastTime"] == 5)
    listeners = [v for seq in story["objectives"]["sequences"] for v in seq["listeners"]]
    triggers, sites = [], []
    for i, (group, proof) in enumerate(zip(_GROUPS, native["groups"], strict=True)):
        slot, actor, instance, head, field, level, base = group
        point = _one(v for v in objects if v["eobjBaseId"] == actor)
        _check([proof[k] for k in ("slot", "actor", "instance", "area", "flag")] == [slot, actor, instance, 958, i+1]
               and raw["defines"][f"EOBJECT{i}"]["value"] == listeners[slot]["id"] == actor
               and point["instanceId"] == instance and point["layer"] == "QST_AktKmb114")
        trigger = validate_site(ctx, "eobj", actor, instance, 958, point["position"], [head, head+1])
        trigger["eventAction"] = 50
        triggers.append(trigger)
        call = raw["scenes"][head+1]["steps"][0]
        if not level:
            _check(not proof["enemies"] and call["method"] == "SystemTalk" and call["textKey"].endswith("_175")
                   and "GetQuestUI8AL" in raw["hooks"]["IsAcceptEvent"]["steps"][33]["condition"])
            trigger.update(searchOnly=True, searchCounter=field)
            continue
        symbol = f"ENEMY{i-1}"
        record, listener = binding["enemies"][symbol], listeners[slot+1]
        _check(_one(proof["enemies"])[:5] == [level, base, slot+1, "GetQuest"+field, 1]
               and listener["uint8A"] == 5 and listener["id"] == base and record["instruction"] == symbol
               and listener["layoutInstanceId"] == raw["defines"][symbol]["value"] == level
               and math.dist(record["position"], point["position"]) < 5)
        if i == 1:
            _check(call["method"] == "LogMessage" and record["identityEvidence"]["modelCharaId"] == 863)
            site = _enemy(record, todo, base, level, trigger, field, *_SAIGA)
        else:
            # Slots 29/32 (layout 0) are not additional spawns. TC bases
            # 14079/14080 use BNpcCustomize 213 and NpcEquip 942/941.
            # Ambient models 4671/4670 share gear only, not customization.
            shadow = listeners[slot-1]
            identity = record["identityEvidence"]
            _check(shadow["id"] == base and shadow["uint8A"] == 8 and shadow["layoutInstanceId"] == 0
                   and identity["modelCharaId"] == 0 and identity["modelType"] == 1
                   and call["method"] == "ScenarioMessage" and _SOLDIER[1] in call["text"] and "縛魔鎖" in call["text"])
            site = _enemy(record, todo, base, level, trigger, "", *_SOLDIER)
            site["enemy"].update(human=True, subdueItem=_CHAIN, subdueCounter=field)
        sites.append(site)
    result = list(route)
    result[6] = dict(seq=6, op="kill", block="", triggers=triggers, sites=sites, huntGroupCounter="UI8AH")
    _check(not unbound_content(ctx, result))
    return result


def bind(ctx, route):
    try:
        if ctx["id"] == 69929:
            return _bind(ctx, route)
    except _ERRORS:
        return None
    return None


def matches(ctx, stage):
    from msq_steps import make_steps

    try:
        if ctx["id"] != 69929 or type(stage["seq"]) is not int or stage["seq"] != 6:
            return False
        result = bind(ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)])
        return result is not None and _digest(result[6]) == _digest(stage)
    except _ERRORS:
        return False
