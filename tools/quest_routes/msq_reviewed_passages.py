"""TC presentation moves, checked event cylinders and Ruby Sea mount evidence."""
import json
import math

import msq_landing as landing
import msq_sites as sites

# Reviewed raw script, story, XDEF, dispatch and untouched compiler stages.
_PINS = {
    67773: "b7b6565036c2a9b523f16a47095340f69c7609d4f56ecfbc3a476ff47b57754c",
    68018: "f4ddb17e81fc840507e37f9af0cff941e49f24bbb372b95516aee113a5f57bdc",
    68020: "b69fc7b46e58b096258392002659847d5ffc95bc139fc72a38e1f616d221b157",
}
_INVALID = (KeyError, ValueError, TypeError, OSError, AttributeError, IndexError, OverflowError)


def _require(ok):
    if not ok:
        raise ValueError("unverified passage")


def _review(ctx, route):
    q = ctx["id"]
    inputs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
    _require(type(q) is int and type(route) is list and landing._digest(inputs + [route]) == _PINS[q])
    return {s["scene"]: s["steps"] for s in ctx["raw"]["scenes"]}


def _lucia(ctx, route):
    import msq_steps as steps
    calls = _review(ctx, route)[6]
    step = ctx["definition"]["steps"][1]
    steps._qualification(ctx, 1)
    target = steps._target(ctx, step, "npc")
    _require(target[:3] == (1016069, 6185623, 397) and
             steps._witness(ctx, step, "npc", target[0], 2) == [6])
    # The only uses after loading are the two temporary cast members.
    # Marker 1 is preloaded but unused. Player poses are actor-relative.
    names = [f"LOC_MARKER{i}" for i in range(3)]
    params = {p["instruction"]: p["value"] for p in ctx["story"]["questParams"]}
    for i, key in enumerate(names):
        ref = ctx["raw"]["defines"][key]
        _require(ref["kind"] == "layout reference" and ref["value"] == params[key] == 6220432+i)
    refs = [(v["method"], v["args"]) for v in calls if any(
        isinstance(a, dict) and a.get("define") in names for a in v["args"])]
    _require(refs == [
        ("LoadMovePosition", [{"define": k} for k in names]),
        ("CreateCharacter", [{"define": "LOC_ACTOR1"}, {"define": "LOC_MARKER2"}]),
        ("CreateCharacter", [{"define": "LOC_ACTOR2"}, {"define": "LOC_MARKER0"}]),
    ] and all(v["kind"] in steps._PRESENTATION and not v.get("condition") and
              "Warp" not in v["method"] for v in calls)
       and not ctx["story"]["content"]["popRanges"]
       and [v["args"] for v in calls if v["method"] == "return"] == [[]])
    site = sites.validate_site(ctx, "npc", *target, [6])
    _require(site["fade"] and not site["clips"] and site["scenes"] == [6])
    return [route[0], dict(seq=1, op="talk", block="", sites=[site]), *route[2:]]


def bind(ctx, route):
    """Only enable complete routes with supported host semantics."""
    try:
        return _lucia(ctx, route) if ctx.get("id") == 67773 else None
    except _INVALID:
        return None


def matches(ctx, stage):
    """Certify just the replacement, including the exact original route."""
    try:
        if ctx.get("id") != 67773 or stage.get("seq") != 1:
            return False
        from msq_steps import make_steps
        route = [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)]
        candidate = bind(ctx, route)
        return (candidate is not None and stage == candidate[1]
                and landing._digest(stage) == landing._digest(candidate[1]))
    except _INVALID:
        return False


def _range(ctx, calls):
    # The large ToDo search circle is a hint. Only the named cylinder
    # appears in IsAcceptEvent and GetConditionId at sequence three.
    hooks = ctx["raw"]["hooks"]
    guard = "== SEQ_3 and p4 == EVENTRANGE0"
    skip, allow = (v for v in hooks["IsAcceptEvent"]["steps"] if guard in v.get("condition", ""))
    mode = hooks["GetConditionId"]["steps"][0]
    _require([v for v in hooks["IsAnnounce"]["steps"] if guard in v.get("condition", "")] == [skip, allow]
             and skip["args"] == [False] and allow["args"] == [True]
             and skip["condition"] == allow["condition"] + " and 1 <= p1:GetQuestUI8AL(p0:GetQuestId())"
             and mode["condition"].endswith(guard) and mode["args"] == [{"define": "EVENT_STATE_MOUNT_NORMAL"}]
             and [v["method"] for v in calls[12]][4:6] == ["Skip", "Dismount"])
    key = ctx["raw"]["defines"]["EVENTRANGE0"]["value"]
    path = ctx["root"] / "work/codex/cache/territories/e3f1/scene/markers.json"
    event, = (r for r in json.loads(path.read_bytes())["markers"]["eventRanges"] if r["InstanceId"] == key)
    # Dispatch assigned the movie to an ambient actor by order only.
    # The blank handler beside it makes ownership an inference, not a pin.
    step = ctx["definition"]["steps"][3]
    movie, = (v for v in step["interactions"] if v["headScene"] == 12)
    _require(movie["actorId"] == 1019954 and movie["confidence"] == "order-dp" and not movie["pinned"]
             and [v["method"] for v in calls[13]] == ["return"]
             and key == 6829506 and event["layer"] == "QST_StmBda306"
             and event["trigger"]["shape"] == "TriggerBoxShapeCylinder" and event["trigger"]["enabled"] is False
             and event["position"] == [544.0235, -63.28524, -175.9673]
             and event["transform"]["translation"] == event["position"]
             and event["transform"]["rotation"] == [0, 0, 0]
             and event["transform"]["scale"] == [15, 13, 15])
    return dict(instance=key, position=event["position"], scale=event["transform"]["scale"],
                shape=event["trigger"]["shape"], enabledByDefault=False, scene=12, dismount=True)


def _loan(ctx, calls):
    # Scene 5 teaches diving before the report. The optional re-loan
    # belongs to Soroban at sequence 255, not to the report NPC.
    defs = ctx["raw"]["defines"]
    contacts = [(v["sequence"], v["actor"]["id"], v["headScene"]) for v in ctx["dispatch"]["interactions"]
                if v["headScene"] in (4, 6, 7, 9)]
    _require(contacts == [(1, 1019969, 4), (1, 1019968, 6), (255, 1019970, 7), (255, 1021614, 9)]
             and ctx["dispatch"]["unusedScenes"] == [{"scene": 5, "role": "cutscene"}]
             and [v["textKey"] for v in calls[5] if v["method"] == "SystemTalk"] ==
             [f"TEXT_STMBDA308_02484_SYSTEM_000_0{i}" for i in range(40, 44)]
             and [defs[k]["value"] for k in ("MOUNT0", "REWARD0", "HOWTO_SWIM_UNLOCK")] == [118, 340, 238]
             and [v["args"] for v in calls[5] if v["method"] == "HowTo"] == [[{"define": "HOWTO_SWIM_UNLOCK"}]]
             and [v["condition"] for v in calls[9] if v["method"] == "CancelEventScene"] == ["ret#5 == false"]
             and [v["id"] for v in calls[9] if v["method"] == "YesNo"] == [5]
             and [v["args"] for v in calls[9] if v["method"] == "return"] == [[True], []])
    soroban = sites.validate_site(ctx, "npc", 1021614, 6873400, 613, [321.492, -120.42, -299.764], [9])
    return dict(scene=5, mount=118, reward=340, howTo=238, reloan=soroban)


def review_ruby(ctx, route):
    """Return evidence only. Never treat this record as a playable stage."""
    try:
        q = ctx["id"]
        if q not in (68018, 68020):
            return None
        calls = _review(ctx, route)
        (pop, row), = landing.review_pops(ctx).items()
        _require(row["terrain"][0] == "e3f1" and row["terrain"][-1] ==
                 "d149829ac032a724765670af252aca2946ec3d907d4ee288d28df0f8802d2f18")
        if q == 68018:
            expected = (613, 6829508, "QST_StmBda306", (423.159, -98.83, -226.817), -0.83551022)
            record, film = _range(ctx, calls), 1412
            _require(math.dist(route[-1]["sites"][0]["position"], expected[3]) < 4)
        else:
            expected = (613, 6841288, "QST_StmBda308", (306.763, -115.517, -332.427), -2.34147166)
            record, film = _loan(ctx, calls), 1414
        _require(pop == expected[1] and row["pin"] == expected and
                 [v["cutsceneIds"] for v in calls[record["scene"]] if v["method"] == "PlayCutScene"] == [[film]])
        return dict(record, film=film, scenePinned=False, landing=row["pin"],
                    report=route[-1]["sites"][0]["instance"])
    except _INVALID:
        return None


def bind_range(ctx, route):
    """Bind the measured, quest-enabled cylinder. The map hint is not its centre."""
    if ctx.get("id") != 68018:
        return None
    event = review_ruby(ctx, route)
    if not event:
        return None
    territory, pop, _, position, yaw = event["landing"]
    radius, half_height, _ = event["scale"]
    result = list(route)
    site = dict(kind="arrival", actor=5000000, instance=event["instance"], territory=territory,
                position=event["position"], radius=radius, halfHeight=half_height,
                scenes=[event["scene"]], clips=[event["scene"]], fade=False,
                move=dict(territory=territory, pop=pop, position=list(position), yaw=yaw))
    result[3] = dict(seq=3, op="arrival", block="", sites=[site])
    return result


def matches_range(ctx, stage):
    if ctx.get("id") != 68018 or stage.get("seq") != 3:
        return False
    from msq_steps import make_steps
    route = [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)]
    checked = bind_range(ctx, route)
    return checked is not None and checked[3] == stage and landing._digest(checked[3]) == landing._digest(stage)
