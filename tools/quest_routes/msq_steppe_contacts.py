"""Reviewed SB inquiries, Cirina's /say answer and the Ruby Sea ship checks.

The generated scene order omits several initial dialogue handlers. Match
each actor to their repeat on the next sequence before admitting a visit.
68046 stays closed: four sheep have four handlers, but only the first two
have adjacent EventAction declarations and the timings are different.
"""
from math import dist

import msq_batch as batch
import msq_multi as multi
import msq_sites as sites
from msq_area_evidence import _check, _npc, _one
from msq_hunt import _EMPTY
from msq_landing import _digest, review_pops


# Raw script, story, XDEF, dispatch (including competing assignments) and
# the unmodified offer, steps and report. Recheck exact layout rows below.
_SOURCE = {
    68036: "29ebddf5da47cd8b6836d32acd522a487807ba39f5866f364b53655f413b0470",
    68048: "53e45115de600f5ba7a80fc7a2a43dc97e7bdda1f10dce3e9cb5f69dc062d709",
    68609: "8af706bd7ae403cea20ecb84bb3230875e4df4a9baff1423ef499c5526082324",
}
_ERRORS = (ValueError, TypeError, KeyError, IndexError, AttributeError, OSError, OverflowError)
# First dialogue of three pairs, then first repeated line on the next step.
_INQUIRIES = {
    68036: (1, 4, 18, ("CHAMBUI", "YESUI", "BAIDUR")),
    68048: (3, 9, 19, ("MERGEN", "KOKO", "QOYAR")),
}


def _talk(ctx, seq, scene, speaker, fade=False):
    from msq_steps import _PRESENTATION, _script, _target

    step = ctx["definition"]["steps"][seq]
    actor, instance, zone, position = _target(ctx, step, "npc")
    calls = ctx["raw"]["scenes"][scene]["steps"]
    if scene == 19:
        # The one extra operation equips the staged Rasho actor.
        extra = _one(v for v in calls if v["kind"] not in _PRESENTATION)
        _check(extra["method"] == "Equip" and extra["actor"] == "$8 (LOC_ENPC_RASYO_01)"
               and calls[-1]["method"] == "return" and not calls[-1]["args"]
               and not any(v["method"] in ("LoadMovePosition", "ContinueEventBGMUntilWarp") for v in calls))
    else:
        _script(ctx, [scene])
    site = sites.validate_site(ctx, "npc", actor, instance, zone, position, [scene])
    _check(step["type"] == "talk" and site["fade"] is fade and site["scenes"] == [scene]
           and (speaker is None and site["clips"] == [scene] or not site["clips"] and
                any(v["method"] == "Talk" and v["actor"] == "target" and v["speakerKey"] == speaker for v in calls)))
    return dict(seq=seq, op="talk", sites=[site], block="")


def _counted(ctx, seq):
    step = ctx["definition"]["steps"][seq]
    goals = ctx["story"]["objectives"]
    todo = _one(v for v in goals["todos"] if v["completesSeq"] == seq)
    listeners = _one(v["listeners"] for v in goals["sequences"] if v["seq"] == seq)
    qty = todo["qty"]
    names = [_one(k for k, ref in ctx["raw"]["defines"].items()
                  if k.startswith(("ACTOR", "EOBJECT")) and ref["value"] == row["id"]) for row in listeners]
    _check(multi._counter(ctx, step, todo) == "UI8AL"
           and multi._branches(ctx["raw"], seq, names, qty, "UI8AL") == (qty if ctx["id"] == 68609 else 0)
           and all(v["role"] == "present" and v["todoIndex"] == 255 for v in listeners[qty:]))
    for listener, target in zip(listeners[:qty], todo["targets"], strict=True):
        _check(listener["id"] == target["id"] and listener["kind"] == target["kind"]
               and listener["role"] == target["role"] == "area-target"
               and listener["uint8A"] == 1 and listener["todoIndex"] == todo["index"])
    return step, todo


def _inquiry(ctx, calls):
    from msq_steps import _script

    seq, head, repeats, speakers = _INQUIRIES[ctx["id"]]
    step, todo = _counted(ctx, seq)
    table = batch.read(ctx["root"], "data/original-client/npcs/622.json", 32 << 20)
    layer = "QST_" + ctx["story"]["nativeId"].split("_")[0]
    _check(table["territory"] == 622 and step["type"] == "talk")
    result = []
    for i, (speaker, target, hint, source) in enumerate(zip(
            speakers, todo["targets"], todo["levelDetails"], step["targetEnpc"], strict=True)):
        actor = target["id"]
        row = _one(v for v in table["npcs"] if v["enpcBaseId"] == actor)
        _npc(ctx, source, row, layer, 622)
        _check(source["enpcBaseId"] == actor and hint["levelType"] == 51 and hint["territoryId"] == 622
               and hint["levelId"] != row["instanceId"] and dist(hint["position"], row["position"]) < hint["radius"])
        scene = head + i*2
        _script(ctx, [scene, scene+1, repeats+i])
        voice, _, first = multi._speech(calls[scene])
        repeat = multi._speech(calls[scene+1])
        _check(voice == repeat[0] == speaker and repeat == multi._speech(calls[repeats+i])
               and repeat[2] == [max(first)+1])
        result.append(sites.validate_site(ctx, "npc", actor, row["instanceId"], 622, row["position"], [scene]))
    _check(all(not v["fade"] and not v["clips"] for v in result))
    return dict(seq=seq, op="talk", counter="UI8AL", sites=result, block="")


def _cirina(ctx, calls, report):
    from msq_steps import _script

    # Three women answer the same text. Only Cirina confirms the Mol
    # affiliation and owns the report. Do not require or credit decoys.
    phrase = "你是模兒族的嗎"
    goal = _one(v for v in ctx["story"]["objectives"]["todos"] if v["completesSeq"] == 3)
    hook = ctx["raw"]["hooks"]["IsAcceptSayEvent"]
    compare, accept, deny = hook["steps"][:3]
    condition = "p1:GetQuestSequence(p0:GetQuestId()) == SEQ_3 and p2:GetBaseId() == ACTOR7"
    _check(goal["qty"] == 1 and f"「{phrase}」" in goal["text"]
           and phrase in _one(v["text"] for v in calls[13] if v["method"] == "SystemTalk")
           and hook["params"] == 4 and compare["method"] == "CompareString" and compare["condition"] == condition
           and compare["text"] == phrase and compare["args"] == [
               {"param": 3}, {"define": "TEXT_STMBDA401_02500_SAYTODO_000_000"}, {"define": "COMPARE_STRING_INCLUDE"}]
           and accept["condition"] == condition + " and ret#3 == true and p1:GetQuestBitFlag8(p0:GetQuestId(), 1) == false"
           and accept["args"] == [True, {"define": "SAY_SEQ3_ACTOR7_0"}] and deny["args"] == [False, 0])
    owner = _one(report["sites"])
    actor = _one(v for v in ctx["story"]["scriptActors"] if v["id"] == owner["actor"])
    point = _one(actor["placementCandidates"])
    listeners = _one(v["listeners"] for v in ctx["story"]["objectives"]["sequences"] if v["seq"] == 3)
    _check(owner["actor"] == ctx["raw"]["defines"]["ACTOR7"]["value"] == goal["targets"][0]["id"] == 1020281
           and owner["instance"] == point["levelId"] == 6829581 and owner["position"] == point["position"]
           and point["levelType"] == 8 and point["radius"] == 1 and owner["territory"] == 622
           and [(v["id"], v["uint8A"], v["todoIndex"]) for v in listeners[:2]]
           == [(1020281, 1, 255), (1020281, 23, 2)])
    _script(ctx, [21, 22])
    speaker, lines, _ = multi._speech(calls[22])
    _check(speaker == "CIRINA" and "我是模兒族的" in _one(lines)
           and multi._speech(calls[21]) == multi._speech(calls[23]) == multi._speech(calls[11])
           and "烏拉族" in _one(multi._speech(calls[25])[1]) and "奧羅尼族" in _one(multi._speech(calls[28])[1]))
    site = sites.validate_site(ctx, "npc", 1020281, 6829581, 622, point["position"], [22])
    site.update(sayHint=21, sayText=phrase, sayMode="include", sayRadius=point["radius"], sayBit=1)
    return dict(seq=3, op="say", sites=[site], block="")


def _dotharl(ctx, calls, result):
    # Scene 6 repeats the blue-clad man's optional line from scene 2.
    # The sole film at 4 is the first seq-1 listener, Sadu. Scene 8 is
    # Gosetsu's response, before Mergen's initial/repeated pair at 9/10.
    film = calls[4]
    _check([v["method"] for v in film] == ["BeginCutScene", "PlayCutScene", "EndCutScene", "return"]
           and film[1]["cutsceneIds"] == [1442] and ctx["raw"]["defines"]["NCUT_EVENT_04070"]["value"] == 1442
           and _one(ctx["story"]["cutscenes"])["cutsceneId"] == 1442
           and calls[3] == calls[5] == calls[7] == _EMPTY and multi._speech(calls[2]) == multi._speech(calls[6])
           and multi._speech(calls[8])[0] == "GOSETSU")
    result[1] = _talk(ctx, 1, 4, None)
    result[2] = _talk(ctx, 2, 8, "GOSETSU")
    _check(result[1]["sites"][0]["actor"] == 1021611 and result[2]["sites"][0]["actor"] == 1021613)
    result[3] = _inquiry(ctx, calls)


def _ship(ctx, calls):
    from msq_steps import _script

    step, todo = _counted(ctx, 2)
    objects = multi._sites(ctx, step, todo, [8, 10])
    table = batch.read(ctx["root"], "work/codex/lookups/05-event-actions.json")
    params = [(v["instruction"], v["value"]) for v in ctx["story"]["questParams"]]
    # Two consecutive EOBJECT / EVENTACTION pairs in listener order.
    # TC CastTime is 5s for the first inspection and 2s for the second.
    result = []
    for i, (obj, (actor, row, action, duration)) in enumerate(zip(
            objects, ((2009420, 7276308, 3, 5), (2009469, 7344522, 1, 2)), strict=True)):
        scene = _one(obj["scenes"])
        keys = [(f"EOBJECT{i}", actor), (f"EVENTACTION{i}", action)]
        entry = _one(v for v in table["declared_parameter_ids"] if v["id"] == action)
        message = _one(v for v in calls[scene] if v["method"] == "SystemTalk")
        _check(params[8+2*i:10+2*i] == keys and all(ctx["raw"]["defines"][k]["value"] == n for k, n in keys)
               and entry["row"]["CastTime"] == duration and obj["actor"] == actor and obj["instance"] == row
               and obj["territory"] == 613 and calls[scene-1] == _EMPTY and len(calls[scene]) == 2
               and message["textKey"] == f"TEXT_STMBDD104_03073_SYSTEM_000_06{i}"
               and _one(v["headScene"] for v in step["interactions"] if v["actorId"] == actor) == scene)
        _script(ctx, [scene])
        result.append(dict(obj, scenes=[scene-1, scene], eventAction=action))
    return dict(seq=2, op="wait", sites=result, counter="UI8AL", block="")


def _gate(ctx, calls, report):
    # The gate is available again at 255, with a different ENpc from 0.
    # The player returns to the enclave and answers the gatekeeper there.
    pin = _one(review_pops(ctx).values())["pin"]
    _check(pin == (744, 7226900, "QST_WARP", (-0.156, 0.0, 16.242), 3.14159265)
           and _one(report["sites"])["territory"] == pin[0] and _one(report["sites"])["scenes"] == [27]
           and any("我們回歸燕館吧" in v.get("text", "") for v in calls[19]))
    listener = _one(v for seq in ctx["story"]["objectives"]["sequences"] if seq["seq"] == 255
                    for v in seq["listeners"] if v["role"] == "present-indexed")
    actor = _one(v for v in ctx["story"]["scriptActors"] if v["id"] == listener["id"])
    point = _one(actor["placementCandidates"])
    entry = _one(v for v in ctx["dispatch"]["interactions"] if v["headScene"] == 37)
    prompt = _one(v for v in calls[37] if v["method"] == "YesNo")
    _check(entry["sequence"] == 255 and entry["actor"]["id"] == actor["id"] == 1024974
           and point["levelType"] == 8 and point["levelId"] == 7226675 and point["territoryId"] == 759
           and calls[37] == calls[5] and "進入歸燕館" in prompt["text"] and prompt["args"][-1] == {"define": "DEFAULT_NO"}
           and [v["args"] for v in calls[37] if v["method"] == "return"] == [[{"result": prompt["id"]}], []])
    gate = sites.validate_site(ctx, "npc", 1024974, 7226675, 759, point["position"], [37])
    return dict(report, departure=dict(gate, move=dict(territory=pin[0], pop=pin[1], position=list(pin[3]), yaw=pin[4])))


def bind(ctx, route):
    from msq_steps import _qualification

    try:
        q = ctx["id"]
        if type(q) is not int or q not in _SOURCE or type(route) is not list:
            return None
        _check(ctx["root"] == batch.ROOT and _digest([ctx["raw"], ctx["story"], ctx["definition"],
                                                    ctx["dispatch"], route]) == _SOURCE[q])
        calls = sites._script(ctx)
        result = list(route)
        for seq in (1, 2, 3):
            _qualification(ctx, seq)
        if q == 68036:
            result[1] = _inquiry(ctx, calls)
            result[2] = _talk(ctx, 2, 13, "GORO02500")
            result[3] = _cirina(ctx, calls, route[-1])
        elif q == 68048:
            _dotharl(ctx, calls, result)
        else:
            result[1] = _talk(ctx, 1, 6, "RASHO", True)
            result[2] = _ship(ctx, calls)
            result[3] = _talk(ctx, 3, 19, "IHANASHI", True)
            result[-1] = _gate(ctx, calls, route[-1])
        _check(not any(v["block"] for v in result) and not batch.unbound_content(ctx, result))
        return result
    except _ERRORS:
        return None


def matches(ctx, stage):
    from msq_steps import make_steps

    try:
        seq = stage["seq"]
        if ctx["id"] in _SOURCE and type(seq) is int and seq in (1, 2, 3, 255):
            original = [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)]
            result = bind(ctx, original)
            index = -1 if seq == 255 else seq
            return (result is not None and result[index] != original[index] and stage == result[index]
                    and _digest(stage) == _digest(result[index]))
    except _ERRORS:
        pass
    return False
