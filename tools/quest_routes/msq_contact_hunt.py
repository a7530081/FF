"""TC 69909. Talking to the same NPC after the ambush is a separate step."""
import math

from msq_area_evidence import _check, _one
from msq_batch import read, unbound_content
from msq_hunt import _bindings, _counter, _EMPTY, _POP
from msq_landing import _digest
from msq_object_hunt import _enemy, _listeners
from msq_sites import make_offer, make_report, validate_site

_ERRORS = (ValueError, KeyError, TypeError, AttributeError, IndexError, OSError, OverflowError)
_SEAL = "3ea32a15ebd1658e3f3142d6b87a7ffde94e547ce5752ea28b3e6a971d0d1eff"
_SPAWNS = ((14004, 8946094), (14005, 8946095), (14003, 8946103))


def _evidence(ctx, route):
    root = ctx["root"]
    proof = _one(v for v in read(root, "work/codex/ew-base/relay-proof/verified.json")["proof"] if v["Id"] == 69909)
    t = read(root, "data/original-client/ew-territories/spawns-ew/957.json")
    observed = [v for v in t["candidateClusters"] if v["bnpcName"]["tcName"]["value"] == "被控制的帝國兵"]
    action = _one(v["row"] for v in read(root, "work/codex/lookups/05-event-actions.json")["declared_parameter_ids"]
                  if v["id"] == 50)
    bindings = _bindings(root)
    local, peer = bindings["69909"]["enemies"], bindings["69907"]["enemies"]
    docs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
    return _digest([*docs, route, proof, observed, action, local, peer]), proof["Rows"], local, peer, observed, action


def _display(peer, observed):
    # https://www.thonky.com/final-fantasy-xiv/quests/shadowed-footsteps
    # The guide identifies three Tempered Imperials. The English BNpcName
    # table (xivapi/ffxiv-datamining csv/en/BNpcName.csv) and TC have 29
    # same-label rows including 11041 and 11042. Both level-80 observations
    # in 957 are for 69907, NOT this contact; 14007 looks identical to 14005.
    # Use their shared display ID only. No other encounter or observed
    # position is ever included in the list of valid bases and instances.
    _check([v["bnpcBase"]["value"] for v in observed] == [14007, 14008])
    for sample in observed:
        base, name = sample["bnpcBase"]["value"], sample["bnpcName"]
        other = _one(r for r in peer.values() if r["bNpcBaseId"] == base)
        _check(sample["levelsObserved"] == [80] and name["id"]["value"] == 11041
               and name["tcName"]["value"] == "被控制的帝國兵"
               and sample["groupKey"] == f"obs:957:11041:{base}" and other["territory"]["id"] == 957
               and math.dist(other["position"], _one(sample["clusters"])["centroid"]) < 5)
    return 11041, "被控制的帝國兵"


def _contact(ctx, step, todo, slots, following):
    raw, scenes = ctx["raw"], ctx["raw"]["scenes"]
    npc, hint, target = _one(step["targetEnpc"]), _one(todo["levelDetails"]), _one(following["sites"])
    _check(npc["enpcBaseId"] == hint["object"] == slots[0]["id"] == raw["defines"]["ACTOR1"]["value"] == 1038638
           and slots[0]["kind"] == "ENpcResident" and slots[0]["role"] == "target"
           and npc["levelRow"] == hint["levelId"] == 8931810 and hint["levelType"] == 8
           and npc["territoryId"] == hint["territoryId"] == 957 and npc["position"] == hint["position"])
    trigger = validate_site(ctx, "npc", 1038638, 8931810, 957, hint["position"], [2])
    _check(not trigger["fade"] and not trigger["clips"] and following["op"] == "talk"
           and target == dict(trigger, scenes=[6]))
    # Scene 2 refuses another attempt when the player already owns enemies.
    # Its final announcement precedes the return. Scenes 3-5 belong only to
    # the individual enemy listeners and do not authorize early completion.
    calls = scenes[2]["steps"]
    _check([(v["actorId"], v["headScene"]) for v in step["interactions"]]
           == [(1038638, 2), (14004, 3), (14005, 4), (14003, 5)]
           and all(not v["completesStep"] for v in step["interactions"])
           and calls[0]["args"] == [{"define": "EVENT_NOT_TALK"}] and "IsBattleNpcOwner" in calls[0]["condition"]
           and raw["defines"]["LOG_MSG_EVENT_POP_MESSAGE"]["value"] == 3240
           and calls[-2]["method"] == "LogMessage" and calls[-2]["args"] == [{"define": "LOG_MSG_EVENT_POP_MESSAGE"}]
           and calls[-1]["method"] == "return" and not calls[-1]["args"]
           and [v["scene"] for v in scenes if v["steps"] == _POP] == [3, 4, 5])
    for n in (2, 6):
        _check({v["speakerKey"] for v in scenes[n]["steps"] if v["method"] == "Talk"} == {"NIDHANA"})
    return trigger


def _hunt(ctx, route, rows, records, display):
    step, raw = ctx["definition"]["steps"][1], ctx["raw"]
    todo = _one(v for v in ctx["story"]["objectives"]["todos"] if v["completesSeq"] == 1)
    local, count = _one(step["todos"]), _one(step["counters"])
    slots = _listeners(ctx, 1, todo)
    _check(list(slots) == [0, 1, 2, 3] and step["type"] == route[1]["block"] == "kill"
           and todo["qty"] == local["qty"] == len(records) == 3 and todo["countableNum"] == 255
           and not todo["standingBy"] and todo["index"] == local["index"] == count["todoIndex"] == 0
           and rows[0] == [1, 0, 1, 1038638, 8931810, 8931810, 0, 0, 957])
    trigger = _contact(ctx, step, todo, slots, route[2])
    # The first ToDo has literal [0,0]. Keep deaths scoped to their exact
    # instance. UI8AL belongs to the later lookout, not this conversation.
    counter = _counter(raw, dict(local, counter=count["var"], counterMax=count["max"]))
    _check(counter == "")
    sites = []
    for i, ((base, row), source) in enumerate(zip(_SPAWNS, step["kills"], strict=True)):
        key = f"ENEMY{i}"
        slot, record, point = slots[i+1], records[key], _one(source["placement"]["levelRows"])
        identity = record["identityEvidence"]
        _check(rows[i+1] == [1, i+1, 5, base, row, 8931810, 0, 0, 957]
               and slot["role"] == "enemy" and slot["uint8A"] == 5 and slot["todoIndex"] == 255
               and slot["id"] == source["bnpcBaseId"] == base and source["qty"] == 3
               and slot["layoutInstanceId"] == point["levelRow"] == raw["defines"][key]["value"] == row
               and point["levelType"] == 9 and point["territoryId"] == 957
               and point["position"] == record["position"] and point["radius"] == record["radius"] == 6
               and record["instruction"] == key and identity["modelType"] == 1 and identity["modelCharaId"] == 0)
        site = _enemy(record, todo, base, row, trigger, counter, *display)
        site["enemy"]["human"] = True
        sites.append(site)
    return dict(seq=1, op="kill", sites=sites, triggers=[trigger], block="")


def _lookout(ctx, original, action):
    from msq_steps import _target

    step, raw = ctx["definition"]["steps"][4], ctx["raw"]
    scenes, local, count = raw["scenes"], _one(step["todos"]), _one(step["counters"])
    _check(step["type"] == "interact-eobj" and action["Name"] == "張望" and action["Name"] in local["text"]
           and action["CastTime"] == 5 and raw["defines"]["EVENTACTION0"]["value"] == 50
           and _counter(raw, dict(local, counter=count["var"], counterMax=count["max"])) == "UI8AL"
           and scenes[8]["steps"] == _EMPTY
           and _one(v for v in scenes[9]["steps"] if v["method"] == "PlayCutScene")["cutsceneIds"] == [2608])
    site = validate_site(ctx, "eobj", *_target(ctx, step, "eobj"), [8, 9])
    _check(site["actor"] == 2011954 and site["instance"] == 8951236 and site["clips"] == [9]
           and not site["fade"] and _one(original["sites"]) == dict(site, scenes=[9]))
    return dict(seq=4, op="wait", sites=[dict(site, eventAction=50)], block="")


def _bind(ctx, route):
    from msq_steps import _qualification

    seal, rows, records, peer, observed, action = _evidence(ctx, route)
    _check(seal == _SEAL and ctx["lane"] == "ew-1" and ctx["definition"]["lane"] == "xdef-ew-1")
    for seq in (1, 4):
        _qualification(ctx, seq)
    result = list(route)
    result[1] = _hunt(ctx, route, rows, records, _display(peer, observed))
    result[4] = _lookout(ctx, route[4], action)
    _check(not any(s["block"] for s in result) and not unbound_content(ctx, result))
    return result


def bind(ctx, route):
    try:
        if ctx["id"] == 69909:
            return _bind(ctx, route)
    except _ERRORS:
        return None
    return None


def matches(ctx, stage):
    from msq_steps import make_steps

    try:
        if ctx["id"] != 69909 or type(stage["seq"]) is not int or stage["seq"] not in (1, 4):
            return False
        result = bind(ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)])
        return result is not None and _digest(result[stage["seq"]]) == _digest(stage)
    except _ERRORS:
        return False
