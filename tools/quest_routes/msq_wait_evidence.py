"""Compile reviewed, timed EObj waits only. A normal interact cannot grant one."""

# Reviewed TC quest/event parameters and OnScene bindings. No area credit or
# inference from the objective's translated wording. EventAction 11/12 are
# 2s/5s in work/codex/lookups/05-event-actions.json (declared_parameter_ids).
# (quest, sequence): (next sequence, actor, layout instance, scene, action)
_WAITS = {
    (67888, 1): (2, 2007472, 6487080, 3, 11),
    (68507, 1): (2, 2009047, 7074716, 4, 12),
    (68867, 2): (255, 2009878, 7927467, 9, 12),
    (68878, 2): (3, 2009894, 7928439, 16, 12),
    (70482, 1): (2, 2013767, 10392620, 4, 12),
}


def resolve(ctx, step, following, reason):
    """Return a complete wait step only after cross-checking all four sources."""
    if str(reason) != "wait-at-location" or step.get("type") != "wait-at-location":
        return None
    try:
        return _wait(ctx, step, following)
    except (ValueError, KeyError, TypeError, AttributeError, IndexError, OverflowError, OSError):
        return None


def _wait(ctx, step, following):
    # Imported here because this adapter runs from msq_steps._compile.
    import msq_steps as st

    seq, raw, story = step["seq"], ctx["raw"], ctx["story"]
    nxt, actor, instance, scene, action = _WAITS[ctx["id"], seq]
    if (type(seq) is not int or type(following) is not int or following != nxt
            or step["kinds"] != ["interact-eobj"] or step["alsoTypes"]
            or any(step.get(k) for k in ("kills", "areaRows", "followAreas", "attunes", "emotes",
                   "eventActionId", "eventActions", "actionIds", "emoteIds", "tradeItems", "questBattleId",
                   "eventItem", "dutyClearCfcId", "standingBy", "special"))):
        return None
    st._qualification(ctx, seq)
    ident, row, zone, pos = st._target(ctx, step, "eobj")
    todo, = (t for t in story["objectives"]["todos"] if t["completesSeq"] == seq)
    macro, = step["todos"][0]["textMacros"]
    counter, = step["counters"]
    obj, = story["scriptEventObjects"]
    if ((ident, row) != (actor, instance) or todo["standingBy"] or todo["countableNum"] != 255
            or (macro["sheet"], macro["id"]) != ("EObj", actor) or counter["max"] != 0
            or (obj["instruction"], obj["id"]) != ("EOBJECT0", actor)):
        return None
    for prefix, expected in (("EOBJECT", actor), ("EVENTACTION", action)):
        name = prefix + "0"
        key, = (k for k in raw["defines"] if k.startswith(prefix))
        param, = (p for p in story["questParams"] if p["instruction"].startswith(prefix))
        if (key != name or raw["defines"][key]["define"] != name or param["instruction"] != name
                or type(param["value"]) is not int or type(raw["defines"][key]["value"]) is not int
                or raw["defines"][key]["value"] != expected or param["value"] != expected):
            return None

    dispatch = ctx["dispatch"]
    entries = [e for e in dispatch["interactions"] if e["sequence"] == seq]
    entry, = (v for v in entries if v["actor"]["id"] == actor)
    source, = (v for v in step["interactions"] if v["actorId"] == actor)
    cross = dispatch["e28"]["crossCheck"]
    names = [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq]
    listeners = st._objective_listeners(ctx, seq, entry)
    if (not cross["readable"] or not cross["orderConsistent"] or cross["violations"]
            or cross.get("conflicts") or dispatch.get("override") or dispatch.get("previousBuildDisagreements")
            or len(names) != len(set(names)) or len(names) != len(listeners) or names[0] != "EOBJECT0"
            or any(raw["defines"][k]["value"] != l["id"] or raw["defines"][k]["kind"] != l["kind"]
                   for k, l in zip(names, listeners))
            or entry["actor"]["define"] != names[0] or source["actorDefine"] != names[0]
            or any(v["completesStep"] is not False for v in entries + step["interactions"])
            or any(v["needsFadeOrZoneMove"] or v["nextSequenceOnComplete"] is not None
                   for v in (entry, source))
            or not (source["pinned"] is True and entry["confidence"] == "order-exact"
                    or source["pinned"] is False and entry["confidence"] == "order-dp")
            or any(v.get(k) for v in entry["scenes"] for k in ("offer", "accepted", "reward", "completed"))):
        return None
    st._verify_hook(raw, seq, names)
    # Match by actor because XDEF does not mark timed actions completesStep.
    # 68878 omits only three present NPCs. Its adjacent scene boundaries,
    # target listener and empty handlers must pass the stricter local check.
    pin = st._local_pin if ctx["id"] == 68878 else st._listener_pin
    scenes = st._witness(ctx, step, "eobj", actor, following, area=True, pin_check=pin)
    if scenes != [scene]:
        return None
    st._script(ctx, scenes)
    site = st.validate_site(ctx, "eobj", actor, instance, zone, pos, scenes)
    if site["scenes"] != [scene]:
        return None
    site["eventAction"] = action
    return dict(seq=seq, op="wait", sites=[site], block="")
