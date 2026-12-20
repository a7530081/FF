"""Reviewed TC contacts. Chat is exposed separately until the host can validate it."""
import msq_batch as batch
import msq_sites as sites
from msq_area_evidence import _check, _one
from msq_item_select import _item, _EMPTY
from msq_landing import _digest
from msq_object_evidence import _guards

_SOURCE = {
    68864: "3c524f104b33a967adbb3022d1b7819a7ed0d018e6e8c0bbc1de431eb6fb8989",
    68846: "f06b88cdd1ffa39dfb820e4a4686131207bd513d7047ae7f79b9f34cbbfed494",
}
_ERRORS = (ValueError, KeyError, IndexError, TypeError, AttributeError, OSError, OverflowError)


def _site(ctx, seq, target, scenes, trigger):
    from msq_steps import _qualification, _target

    _qualification(ctx, seq)
    step = ctx["definition"]["steps"][seq]
    actor, instance, zone, point = _target(ctx, step, "eobj")
    _check((actor, instance, zone) == target)
    sheet = ctx["story"]["objectives"]["sequences"]
    rows = _one(v["listeners"] for v in sheet if v["seq"] == seq)
    offset = sum(len(v["listeners"]) for v in sheet if v["seq"] < seq)
    expected = [(actor, "target", trigger, seq-1)]
    if trigger != 1:
        expected.insert(0, (actor, "present", 1, 255))
    _check([(v["id"], v["role"], v["uint8A"], v["todoIndex"]) for v in rows[:len(expected)]] == expected
           and all(v["role"] == "present" and v["todoIndex"] == 255 for v in rows[len(expected):]))
    entries = [v for v in ctx["dispatch"]["interactions"] if v["sequence"] == seq and v["actor"]["id"] == actor]
    _check([(v["actor"]["listenerRow"], v["headScene"]) for v in entries] ==
           list(enumerate(scenes if trigger != 1 else scenes[-1:], offset)))
    names = list(dict.fromkeys(v["actorDefine"] for v in step["interactions"]))
    if trigger != 8:
        _guards(ctx["raw"], seq, names, ["UI8AL"])
    site = sites.validate_site(ctx, "eobj", actor, instance, zone, point, scenes)
    _check(site["scenes"] == scenes and not site["fade"])
    return site


def _candle(ctx, result, calls):
    from msq_steps import _script

    raw, story, definition = ctx["raw"], ctx["story"], ctx["definition"]
    step = definition["steps"][3]
    _item(ctx, step, 3, 2, 2002546, "UI8BH", (("EOBJECT0", 2009871),))
    _check(_one(story["itemsUsed"])["name"] == "藍火蠟燭"
           and [n for n, body in calls.items() for v in body if v["method"] == "Inventory"] == [9]
           and calls[9] == [dict(kind="ui", method="Inventory", actor="quest", args=[True], i=0),
                            dict(kind="return", method="return", args=[], i=1)]
           and calls[9][0]["args"][0] is True and calls[10] == calls[14] == calls[19] == calls[20] == _EMPTY)
    # The picker is target-gated, unlike the standard IsAcceptEvent pairs.
    checks = raw["hooks"]["IsTargetingPossible"]["steps"]
    _check([v["args"] for v in checks] == [[False], [True], [False], [True], []]
           and checks[0]["condition"] == checks[1]["condition"] + " and 1 <= p1:GetQuestUI8AL(p0:GetQuestId())"
           and checks[1]["condition"].endswith(" == SEQ_3 and p2:GetBaseId() == EOBJECT0")
           and checks[2]["condition"].endswith(" == SEQ_4 and p2:GetBaseId() == EOBJECT0"))
    picker = _site(ctx, 3, (2009871, 7927399, 817), [9, 10], 8)
    _check(not picker["clips"])
    picker.update(selectItem=2002546, selectScene=9, selectFrom=2, selectCounter="UI8BH")
    result[3] = dict(seq=3, op="interact", sites=[picker], block="")

    # TC 05-event-actions.json: 12 = 等待 (5s). The additional declared
    # 1 = 實行 is not a waiting action. No native hook binds it to the picker.
    for key, value in (("EVENTACTION0", 12), ("EVENTACTION1", 1), ("NCUT_EVENT_LUCKMC107_01", 2005)):
        _check(raw["defines"][key]["value"] == value == _one(
            v["value"] for v in story["questParams"] if v["instruction"] == key))
    _script(ctx, [15])
    _check(definition["steps"][4]["type"] == "wait-at-location"
           and _one(definition["steps"][4]["todos"])["text"] == "在〔…〕等待"
           and [v["method"] for v in calls[15]] == ["BeginCutScene", "PlayCutScene", "EndCutScene", "return"]
           and calls[15][1]["cutsceneIds"] == [2005]
           and all(_one(v["cutscenes"])["path"] == "cut/ex3/lucact/lucact03050/lucact03050.cutb"
                   for v in (story, definition)))
    wait = _site(ctx, 4, (2009872, 7927401, 817), [14, 15], 1)
    _check(wait["clips"] == [15])
    result[4] = dict(seq=4, op="wait", sites=[dict(wait, eventAction=12)], block="")


def _say(ctx, result, calls):
    from msq_steps import _script

    hook = ctx["raw"]["hooks"]["IsAcceptSayEvent"]
    rows = hook["steps"]
    _check(hook["params"] == 4 and len(rows) == 11 and [v["args"] for v in rows[-2:]] == [[False, 0], []])
    test = "p1:GetQuestSequence(p0:GetQuestId()) == SEQ_"
    for seq, phrase in enumerate(("菲奧", "菲奧幫幫我嘛", "我可愛又美麗的小樹枝菲奧"), 1):
        hint = 6 * seq - 4
        compare, accept, deny = rows[(seq-1)*3:seq*3]
        condition = " and ".join([f"not ({test}{i})" for i in range(1, seq)]
                                 + [test + str(seq), "p2:GetBaseId() == EOBJECT0"])
        key = f"TEXT_LUCKMB109_03310_SYSTEM_000_0{seq+4}0"
        match = f"ret#{2*seq+1} == true"
        _check(compare["method"] == "CompareString" and compare["condition"] == condition
               and compare["args"] == [{"param": 3}, {"define": key}, {"define": "COMPARE_STRING_INCLUDE"}]
               and compare["textKey"] == key and compare["text"] == phrase and compare["id"] == 2*seq+1
               and accept["condition"] == condition + " and " + match + " and p1:GetQuestBitFlag8(p0:GetQuestId(), 1) == false"
               and accept["args"] == [True, {"define": f"SAY_SEQ{seq}_EOBJECT0_0"}]
               and deny["condition"] == condition + f" and not ({match})" and deny["args"] == [False, 0])
        todo = _one(v for v in ctx["story"]["objectives"]["todos"] if v["completesSeq"] == seq)
        radius = _one(todo["levelDetails"])["radius"]
        _check(radius == 1.0 and "「說話」" in todo["text"] and f"「{phrase}」" in todo["text"]
               and [v["method"] for v in calls[hint]] == ["SystemTalk", "return"]
               and f"「{phrase}」" in calls[hint][0]["text"])
        _script(ctx, [hint, hint+1])
        site = _site(ctx, seq, (2009827, 7929736, 816), [hint, hint+1], 23)
        _check(site["clips"] == ([15] if seq == 3 else []))
        # A click shows instructions only. Level radius is a conservative
        # local limit, not a measurement of the client's chat detection range.
        site.update(scenes=[hint+1], sayHint=hint, sayText=phrase, sayMode="include", sayRadius=radius, sayBit=1)
        result[seq] = dict(seq=seq, op="say", sites=[site], block="")

    # Thancred and Minfilia leave together at the manor. The generated
    # dispatch starts at the film and leaves their preceding dialogue unused.
    _script(ctx, [24])
    report = _one(result[-1]["sites"])
    companion = _one(v for v in ctx["story"]["scriptActors"] if v["id"] == 1029000)
    _check((report["actor"], report["instance"], report["territory"], report["scenes"]) ==
           (1028999, 7921667, 816, [25])
           and ctx["dispatch"]["unusedScenes"] == [dict(scene=24, role="talk")]
           and calls[24][0]["args"] == [{"define": "BIND_ACTOR4"}]
           and ctx["raw"]["defines"]["BIND_ACTOR4"]["value"] ==
           _one(companion["placementCandidates"])["levelId"] == 7921668
           and [(v["actor"], v["speakerKey"]) for v in calls[24] if v["method"] == "Talk"] ==
           [("target", "THANCRED")] * 2
           and [v["actor"] for v in calls[24] if v["method"] == "WalkOut"] == ["target", "$0"]
           and _one(v["cutsceneIds"] for v in calls[25] if v["method"] == "PlayCutScene") == [1989]
           and _one(v["id"] for v in calls[25] if v["method"] == "QuestReward") == 11
           and _one(v["condition"] for v in calls[25] if v["method"] == "QuestCompleted") == "ret#11")
    intro = sites.validate_site(ctx, "npc", 1028999, 7921667, 816, report["position"], [24, 25])
    _check(intro["scenes"] == [24, 25] and intro["clips"] == [25] and not intro["fade"])
    result[-1] = dict(result[-1], sites=[dict(intro, rewardScene=25)])


def _project(ctx, route, quest, resolve):
    try:
        _check(type(ctx["id"]) is int and ctx["id"] == quest and type(route) is list and ctx["root"] == batch.ROOT)
        docs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
        _check(_digest(docs + [route]) == _SOURCE[quest])
        result = list(route)
        resolve(ctx, result, sites._script(ctx))
        _check(not any(v["block"] for v in result) and not batch.unbound_content(ctx, result))
        return result
    except _ERRORS:
        return None


def bind(ctx, route):
    return _project(ctx, route, 68864, _candle)


def say_route(ctx, route):
    return _project(ctx, route, 68846, _say)


def matches(ctx, stage):
    from msq_steps import make_steps

    try:
        n = stage["seq"]
        if ctx["id"] in _SOURCE and type(n) is int and 1 <= n <= 255:
            original = [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)]
            resolve = say_route if ctx["id"] == 68846 else bind
            route = resolve(ctx, original)
            if route is not None:
                if n == 255:
                    n = -1
                return route[n] != original[n] and stage == route[n] and _digest(stage) == _digest(route[n])
    except _ERRORS:
        pass
    return False
