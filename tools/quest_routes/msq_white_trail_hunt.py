"""65954 Crossroads. The two range events announce enemies, never a win.

TC Quest listeners and Type 9 Level rows own the twelve distinct positions.
E27 gap-cap-1 can repeat the first placement for a shared base. Use only its
display candidates (legacy / Garland), as in RunService.WhiteTrail.Crossroads.
"""
import math

from msq_area_evidence import _check, _one
from msq_batch import read, unbound_content
from msq_hunt import _bindings, _branches, _counter, _EMPTY, _POP
from msq_landing import _digest
from msq_object_hunt import _enemy
from msq_sites import make_offer, make_report, validate_site

_ERRORS = (ValueError, KeyError, TypeError, AttributeError, IndexError, OSError, OverflowError)
# Pin both dispatch exports, Quest/Lua, trial, baseline route, name evidence,
# enemy bindings and the matching territory Level rows, not unrelated spawns.
_REVIEW = "9d77a662ea239f2e170f8f8bf6957d8d33504c059a146f7b35ce6eec79fd5a14"


def _conference(ctx, stage, original):
    # Static inference, not a captured scene transition. Both exports orphan
    # 3. The invitation (ALPHINAUD_000_012) ends 2, 4 belongs to ACTOR0,
    # and SEQ_02 already describes the meeting as over. No player move.
    raw, story = ctx["raw"], ctx["story"]
    site, = stage["sites"]
    _check([(v["actor"]["define"], [s["scene"] for s in v["scenes"]])
            for v in original["interactions"] if v["sequence"] == 1]
           == [("ACTOR1", [2]), ("ACTOR0", [4]), ("ACTOR2", [5])])
    film = raw["scenes"][3]["steps"]
    _check(all(dict(scene=3, role="cutscene") in v["unusedScenes"]
               for v in (original, ctx["dispatch"]))
           and [s["method"] for s in film] == ["BeginCutScene", "PlayCutScene", "EndCutScene", "return"]
           and film[1]["cutsceneIds"] == [709] and raw["defines"]["CUT_SCENE_N_01"]["value"] == 709
           and _one(story["cutscenes"])["cutsceneId"] == 709
           and raw["scenes"][2]["steps"][-2]["args"][2]["define"].endswith("ALPHINAUD_000_012")
           and story["text"]["journal"][2]["text"].startswith("與阿爾菲諾一同參加了會議")
           and site["actor"] == raw["defines"]["ACTOR1"]["value"] == 1009057 and site["scenes"] == [2])
    joined = validate_site(ctx, "npc", 1009057, 4852225, 131, site["position"], [2, 3])
    _check(joined["clips"] == [3] and not joined["fade"])
    return dict(stage, sites=[joined])


def _hunt(ctx, seq, records, levels, names):
    raw, objectives = ctx["raw"], ctx["story"]["objectives"]
    step = _one(s for s in ctx["definition"]["steps"] if s["seq"] == seq)
    todo = _one(t for t in objectives["todos"] if t["completesSeq"] == seq)
    listeners = _one(s["listeners"] for s in objectives["sequences"] if s["seq"] == seq)
    local, = step["todos"]
    area, = todo["levelDetails"]
    event, group = step["eventRange"], listeners[0]
    symbol, row, warning = {4: ("EVENTRANGE0", 5607357, 10), 5: ("EVENTRANGE1", 5607356, 28)}[seq]
    _check(step["type"] == "station-proof" and not step["kills"]
           and event["seq"] == seq and event["despawnSeq"] == seq - 1
           and event["define"] == symbol and event["levelRow"] == raw["defines"][symbol]["value"] == row
           and event["shape"] == "cylinder" and event["gateClass"] == "accept-no-counter"
           and event["layer"] == "QST_GaiUse606" and event["levelRadius"] == 6
           and event["territory"] == area["territoryId"] == 155 and area["levelType"] == 51
           and math.dist(area["position"], event["centre"]) < area["radius"]
           and group["uint8A"] == event["eventType"] == 10 and group["role"] == "enemy-group"
           and group["id"] == todo["targets"][0]["id"] == 5000000
           and group["todoIndex"] == local["index"] == todo["index"] == seq - 1
           and local["qty"] == todo["qty"] == len(names) == 6 and not _counter(raw, local)
           and raw["defines"]["LOG_MSG_EVENT_POP_MESSAGE"]["value"] == 3240
           and raw["scenes"][warning]["steps"] == _POP)
    trigger = dict(territory=155, instance=row, position=event["centre"], scenes=[warning])
    links = [dict(actorKind="range", actorDefine=symbol)]
    sites = []
    for j, (listener, target, label) in enumerate(zip(listeners[1:7], todo["targets"][1:], names, strict=True)):
        key = f"ENEMY{(seq - 4) * 6 + j}"
        rec = records[key]
        level = raw["defines"][key]["value"]
        point = levels[level]
        base = point["bnpcBase"]["value"]
        _check(listener["role"] == target["role"] == "enemy"
               and listener["kind"] == target["kind"] == "BNpcBase"
               and listener["todoIndex"] == 255 and listener["uint8A"] == 5
               and listener["id"] == target["id"] == label["bnpcBaseId"] == base
               and listener["layoutInstanceId"] == target["layoutInstanceId"] == level
               and rec["instruction"] == key and rec["identityEvidence"]["modelType"] == 3
               and point["position"] == rec["position"] and point["radius"] == rec["radius"] == 6
               and abs(point["yaw"] - rec["yaw"]) < 0.0001
               and raw["scenes"][warning + 1 + j]["steps"] == _EMPTY)
        links.append(dict(actorKind="enemy", actorDefine=key))
        sites.append(_enemy(dict(rec, yaw=point["yaw"]), local, base, level, trigger, "",
                            label["bnpcNameId"], label["name"]))
    for v in listeners[7:]:
        _check(v["role"] == "present")
        key = _one(k for k, a in raw["defines"].items()
                   if k.startswith(("ACTOR", "EOBJECT")) and a.get("value") == v["id"])
        links.append(dict(actorKind="present", actorDefine=key))
    _branches(raw, dict(seq=seq, interactions=links))
    return dict(seq=seq, op="kill", block="", sites=sites)


def bind(ctx, route):
    """Fail closed across the meeting and both ambushes together."""
    try:
        if ctx["id"] != 65954:
            return None
        root = ctx["root"]
        original = read(root, "data/original-client/quests/scenes/65954.json")
        labels = read(root, "data/original-client/quests/e27-gap-cap-1/65954.json")
        spawns = read(root, "data/original-client/spawns/155.json")
        binding = _bindings(root)["65954"]
        keys = {v["layoutInstanceId"] for v in binding["enemies"].values()}
        rows = [v for v in spawns["separate"]["levelSheet"] if v["levelRowId"] in keys]
        levels = {v["levelRowId"]: v for v in rows}
        docs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
        _check(spawns["territory"]["territoryType"] == 155 and len(rows) == len(levels) == 12
               and _digest([*docs, route, binding, original, labels, rows]) == _REVIEW)
        result = list(route)
        result[1] = _conference(ctx, route[1], original)
        for seq in (4, 5):
            result[seq] = _hunt(ctx, seq, binding["enemies"], levels, labels["steps"][seq]["kills"])
        _check(not any(s["block"] for s in result) and not unbound_content(ctx, result))
        return result
    except _ERRORS:
        return None


def matches(ctx, stage):
    from msq_steps import make_steps

    try:
        seq = stage["seq"]
        if ctx["id"] != 65954 or type(seq) is not int or seq not in (1, 4, 5):
            return False
        result = bind(ctx, [make_offer(ctx), *make_steps(ctx), make_report(ctx)])
        return result is not None and _digest(result[seq]) == _digest(stage)
    except _ERRORS:
        return False
