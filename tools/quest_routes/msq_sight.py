"""Bind the TC lookout, pursuit film, timed rescue and follow-up as one route."""
import json
import math

import msq_batch as batch
import msq_sites as sites
from msq_area_evidence import _check, _one
from msq_landing import _digest
from msq_object_evidence import _guards


# Parsed Lua, story, XDEF, dispatch and original route. The dispatch pairs
# three ambient conversations with targets for the next objective.
_SOURCE = "ab31431dfada10f467244dd091d8866f1cc6c4c6169989c10a96db7fc40860b7"
_ERRORS = (ValueError, KeyError, IndexError, TypeError, AttributeError, OSError, OverflowError)
_TARGETS = {
    2: ("EOBJECT0", 2009963, 7929575),
    3: ("ACTOR3", 1029818, 7929578),
    4: ("ACTOR4", 1029819, 7929581),
    5: ("ACTOR6", 1029844, 7929596),
}


def _aim(calls):
    # The client consumes ret#2. A failed attempt stops the music and
    # cancels the event. An ordinary empty reply must still be followed by 6.
    _check([n for n, body in calls.items() for v in body if v["method"] == "Snipe"] == [5]
           and [v["method"] for v in calls[4]] == ["SystemTalk", "return"]
           and [v["method"] for v in calls[5]] == ["ContinueEventBGM", "PlayBGM", "Snipe",
               "StopEventBGM", "CancelEventScene", "Skip", "return"]
           and calls[6][0]["method"] == "StopEventBGM")
    start, music, aim, stop, cancel, skip, done = calls[5]
    failed = "not ret#2 == SNIPE_RESULT_SUCCESS"
    _check(all(v["actor"] == "quest" for v in calls[5][:-1])
           and not any(v.get("condition") for v in (start, music, aim, done))
           and start["args"] == stop["args"] == cancel["args"] == done["args"] == []
           and music["args"] == [{"define": "LOC_BGM_01"}]
           and aim["id"] == 2 and aim["kind"] == "minigame"
           and aim["args"] == [{"define": "SNIPE_01"}, {"define": "SNIPE_OPTION_DISABLE_FADE_IN"}]
           and stop["condition"] == cancel["condition"] == failed and cancel["kind"] == "scene_end"
           and skip["condition"] == f"not ({failed})"
           and skip["args"] == [{"define": "SKIP_FINALIZE_AUTO_FADEIN"}])


def _script(ctx, calls):
    from msq_steps import _script as presentation

    presentation(ctx, [4, 6, 8, 10, 12])
    _aim(calls)
    # 7 is Mosha-Moa's reminder, 11 precedes the rescue, and the target
    # talking in 13 is Tristol. Preserve the film and both halves of aid.
    for n, key, phrase in ((4, "SYSTEM_000_060", "瞄準"), (6, "ALPHINAUD_000_064", "抓住他"),
                           (7, "MOSHAMOA_000_050", "深藍色"), (10, "ALPHINAUD_000_080", "急救處理"),
                           (11, "ALPHINAUD_000_070", "進行急救"), (12, "ALPHINAUD_000_103", "工匠村"),
                           (13, "TRISTOL_000_100", "體溫")):
        line = _one(v for v in calls[n] if v.get("textKey") == "TEXT_LUCKMA204_03285_" + key)
        text = _one(v for v in ctx["story"]["text"]["system" if n == 4 else "dialogue"] if v["key"] == key)
        _check(phrase in line["text"] and phrase in text["text"])
    _check([v["method"] for v in calls[8]] == ["BeginCutScene", "PlayCutScene", "EndCutScene", "Skip", "return"]
           and calls[8][1]["args"] == [{"define": "CUTSCENE0"}] and calls[8][1]["cutsceneIds"] == [1965]
           and all([(v["cutsceneId"], v["path"]) for v in doc["cutscenes"]] ==
                   [(1965, "cut/ex3/lucact/lucact01130/lucact01130.cutb")]
                   for doc in (ctx["story"], ctx["definition"]))
           and _one(calls[9]) == dict(kind="return", method="return", args=[], i=0)
           and any(v.get("actor") == "target" and v.get("speakerKey") == "TRISTOL" for v in calls[10])
           and calls[12][0]["method"] == "BindCharacter" and calls[12][0]["args"] == [{"define": "BIND_ACTOR_03"}]
           and any(v.get("actor") == "target" and v.get("speakerKey") == "ALPHINAUD" for v in calls[12]))
    # Both PopRanges are unreferenced. Relative staging in 6 and 10
    # supplies no post-event landing; each next target needs a fresh contact.
    _check(not any(op["method"] in ("LoadMovePosition", "ContinueEventBGMUntilWarp")
                   or "POPRANGE" in str(op.get("args")) for body in calls.values() for op in body))


def _lookout(ctx):
    # The ToDo Level row defines a search circle, not the EObj instance.
    todo = _one(v for v in ctx["story"]["objectives"]["todos"] if v["completesSeq"] == 2)
    area = _one(todo["levelDetails"])
    table = json.loads(sites._zone_file(ctx, 814)[0].read_bytes())
    row = _one(v for v in table["eobjs"] if v["eobjBaseId"] == 2009963)
    _check((area["levelId"], area["territoryId"], area["levelType"], area["radius"]) == (7929743, 814, 51, 203)
           and table["territory"] == 814 and row["layer"] == "QST_LucKma204"
           and row["instanceId"] == 7929575 and row["evidence"]["position"] == "client-layout"
           and row["position"] == [-276.147, 17.833, 656.9852]
           and math.dist(row["position"], area["position"]) <= area["radius"])
    site = sites.validate_site(ctx, "eobj", row["eobjBaseId"], row["instanceId"], 814, row["position"], [4, 5, 6])
    _check(site["scenes"] == [4, 5, 6] and site["fade"] and not site["clips"])
    return dict(site, snipeScene=5)


def _bind(ctx, route):
    from msq_steps import _objective_listeners, _qualification, _target

    docs = [ctx[key] for key in ("raw", "story", "definition", "dispatch")]
    raw, story, definition, dispatch = docs
    _check(ctx["root"] == batch.ROOT and ctx["lane"] == "shb-1"
           and _digest(docs + [route]) == _SOURCE
           and route[2] == batch.blocked(2, "special-objective")
           and [(v["scene"], v["role"]) for v in dispatch["unusedScenes"]] ==
           [(4, "system-message"), (9, "empty-handler"), (14, "empty-handler")])
    for key, value in (("SNIPE_01", 32), ("LOC_BGM_01", 716), ("CUTSCENE0", 1965),
                       ("EVENTACTION0", 35), ("BIND_ACTOR_03", 7929597)):
        _check(raw["defines"][key]["value"] == value
               and _one(v["value"] for v in story["questParams"] if v["instruction"] == key) == value)
    _script(ctx, sites._script(ctx))
    result = list(route)
    for seq, (name, actor, instance) in _TARGETS.items():
        step = definition["steps"][seq]
        _qualification(ctx, seq)
        if seq != 3:  # The pursuit has a single listener and no conditional actor guard.
            _guards(raw, seq, [v["actorDefine"] for v in step["interactions"]], ["UI8AL"])
        entry = _one(v for v in dispatch["interactions"] if v["sequence"] == seq and v["actor"]["define"] == name)
        listener = _objective_listeners(ctx, seq, entry, area=seq == 2)[0]
        _check(listener["id"] == raw["defines"][name]["value"] == actor)
        if seq == 2:
            result[seq] = dict(seq=seq, op="interact", sites=[_lookout(ctx)], block="")
            continue
        target = _target(ctx, step, "npc")
        _check(target[:3] == (actor, instance, 814))
        scenes = {3: [8], 4: [9, 10], 5: [12]}[seq]
        site = sites.validate_site(ctx, "npc", *target, scenes)
        _check(site["scenes"] == scenes and site["clips"] == ([8] if seq == 3 else [])
               and site["fade"] is (seq == 4))
        if seq == 4:
            # TC EventAction 35 (救助), CastTime 5, 05-event-actions.json.
            site = dict(site, eventAction=35)
        result[seq] = dict(seq=seq, op="wait" if seq == 4 else "talk", sites=[site], block="")
    _check(not any(s["block"] for s in result) and not batch.unbound_content(ctx, result))
    return result


def resolve(ctx, route):
    """Replace the four linked stages together or leave the route closed."""
    try:
        if type(ctx["id"]) is int and ctx["id"] == 68821 and type(route) is list:
            return _bind(ctx, route)
    except _ERRORS:
        pass
    return None


def matches(ctx, stage):
    """Rebuild from the original route so a substituted stage cannot attest itself."""
    from msq_steps import make_steps

    try:
        if ctx["id"] == 68821 and type(stage["seq"]) is int and stage["seq"] in _TARGETS:
            route = resolve(ctx, [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)])
            if route is not None:
                expected = route[stage["seq"]]
                return stage == expected and _digest(stage) == _digest(expected)
    except _ERRORS:
        pass
    return False
