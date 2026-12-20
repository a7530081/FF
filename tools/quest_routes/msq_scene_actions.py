"""Resolve two pinned presentation calls without changing the ordinary scene policy."""
import hashlib
import json

from msq_sites import validate_site


# (quest, stage): refusal, next, NPC, layout, territory, scene, reviewed call digest.
# Any edit to a handler (including a nested argument or condition) requires review.
_REVIEW = {
    (67117, 2): ("scene-movement", 3, 1012317, 5853030, 419, 13,
                 "6550789406969b075484f485ddd070549f8f44d2f1388ec6067634d215ce1e13"),
    (69309, 1): ("scene-action", 2, 1034900, 8473586, 819, 3,
                 "71082b6606cc9f65499af235d84165c548ada0a572bcd940d6ec041c355df7a2"),
}


def _layout(ctx, key, expected):
    ref = ctx["raw"]["defines"][key]
    return (ref["define"] == key and ref["kind"] == "layout reference" and
            ref["value"] == expected and [p["value"] for p in ctx["story"]["questParams"]
                                          if p["instruction"] == key] == [expected])


def _cameras(ctx, calls):
    # Both loaded coordinates are consumed exclusively by the landscape camera.
    # The player's ordinary scene staging references a bound character instead.
    keys = ["LOC_POS_CAM0", "LOC_POS_CAM1"]
    if not all(_layout(ctx, key, n) for key, n in zip(keys, (5896043, 5896050))):
        return False
    refs = [(v["i"], v["method"], v.get("actor"), v["args"]) for v in calls
            if any(key in str(v["args"]) for key in keys)]
    return refs == [
        (0, "LoadMovePosition", "quest", [{"define": k} for k in keys]),
        (38, "PlayLandscapeCamera", "quest", [{"define": keys[0]}]),
        (91, "PlayLandscapeCamera", "quest", [{"define": keys[1]}]),
    ] and not any(v.get("condition") for v in calls)


def _actor(ctx, calls, name):
    # The only Equip call targets the result of CreateCharacter, with weapon 0.
    # Only camera height varies by the player's appearance.
    key = "LOC_ACTOR_THANCRED"
    who = "$14 (LOC_ACTOR_THANCRED)"
    create = [v for v in calls if v.get("id") == 14]
    equip = [v for v in calls if v["method"] == "Equip" or v["kind"] == "equip"]
    lines = [v for v in calls if v["kind"] == "talk" and v.get("actor") == who]
    return (_layout(ctx, key, 1026569) and create == [calls[11]] and
            calls[11]["method"] == "CreateCharacter" and calls[11]["actor"] == "quest" and
            calls[11]["args"] == [{"define": key}, {"param": 2}, {"define": "ARRANGE_TYPE_BASE_BACK"}, .1]
            and equip == [calls[16]] and calls[16]["actor"] == who and
            calls[16]["args"] == [{"define": "EQUIP_TYPE_WEAPON"}, 0, {"define": "WEAPON_SLOT_MAIN"}]
            and lines and all(v["speakerKey"] == "THANCRED" and v["speaker"] == name for v in lines)
            and all(v["method"] == "UpdownDolly" and v["kind"] == "camera"
                    for v in calls if v.get("condition")))


def _talk(ctx, step, following, reason):
    import msq_steps as st

    seq, raw, d = step["seq"], ctx["raw"], ctx["dispatch"]
    why, nxt, npc, instance, zone, n, digest = _REVIEW[ctx["id"], seq]
    if (reason != why or type(seq) is not int or type(following) is not int or following != nxt
            or ctx["definition"]["steps"][seq] is not step
            or ctx["definition"]["steps"][seq + 1]["seq"] != nxt
            or step["type"] != "talk" or step["kinds"] != ["talk"] or step["alsoTypes"]
            or any(step.get(k) for k in ("kills", "areaRows", "followAreas", "attunes", "emotes",
                   "eventActionId", "eventActions", "actionIds", "emoteIds", "tradeItems", "questBattleId",
                   "eventItem", "dutyClearCfcId", "standingBy", "special"))):
        return None
    if not (ctx["id"] == raw["questId"] == d["questId"] == ctx["definition"]["questId"]
            and raw["nativeId"] == d["nativeId"] == ctx["definition"]["nativeId"]):
        return None
    st._qualification(ctx, seq)
    target = st._target(ctx, step, "npc")
    if target[:3] != (npc, instance, zone) or st._witness(ctx, step, "npc", npc, following) != [n]:
        return None
    entry, = (v for v in d["interactions"] if v["sequence"] == seq and v["completesStep"])
    link, = (v for v in step["interactions"] if v["completesStep"])
    cross = d["e28"]["crossCheck"]
    if (link["pinned"] is not True or entry["confidence"] != "order-exact" or
            any(v["needsFadeOrZoneMove"] is not False or v.get("isAcceptConflict") or
                v["hasCutscene"] for v in (entry, link)) or entry["scenes"][0]["role"] != "talk"
            or d.get("override") or d.get("previousBuildDisagreements") or cross.get("conflicts")
            or cross["readable"] is not True or cross["orderConsistent"] is not True or cross["violations"]):
        return None
    listeners = st._objective_listeners(ctx, seq, entry)
    names = [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq]
    st._verify_hook(raw, seq, names)
    if (names != [v["actor"]["define"] for v in d["interactions"] if v["sequence"] == seq]
            or names[0] != entry["actor"]["define"] or len(names) != len(listeners)
            or any(raw["defines"][k]["value"] != v["id"] for k, v in zip(names, listeners))):
        return None

    handler, = (v for v in raw["scenes"] if v["scene"] == n)
    calls = handler["steps"]
    if (handler["handler"] != f"OnScene{n:05d}" or
            [v for v in calls if v["method"] == "return"] != [calls[-1]] or
            calls[-1]["args"] or calls[-1].get("condition")):
        return None
    special = [(v["i"], v["kind"], v["method"]) for v in calls if v["kind"] not in st._PRESENTATION
               or v["method"] in ("LoadMovePosition", "ContinueEventBGMUntilWarp", "Equip")]
    if special != ([(0, "position", "LoadMovePosition")] if n == 13 else [(16, "equip", "Equip")]):
        return None
    name = entry["actor"]["name"]
    if name != link["actorName"] or name != listeners[0]["name"]:
        return None
    if n == 13:
        if not _cameras(ctx, calls) or not st._hw_speaks(raw, handler, name):
            return None
    elif not _actor(ctx, calls, name):
        return None
    data = json.dumps(calls, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    if hashlib.sha256(data.encode("utf-8")).hexdigest() != digest:
        return None
    site = validate_site(ctx, "npc", *target, [n])
    if site["scenes"] != [n] or site["clips"] or not site["fade"]:
        return None
    return dict(seq=seq, op="talk", sites=[site], block="")


def resolve(ctx, step, following, reason):
    """For recover_single only. All original handlers and their fade flags stay intact."""
    try:
        return _talk(ctx, step, following, reason)
    except (ValueError, KeyError, TypeError, AttributeError, IndexError, OverflowError, OSError):
        return None
