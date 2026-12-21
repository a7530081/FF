"""Evidence-bound TC contacts for an item pair, a survey and a local point menu."""
import json
import math

import msq_batch as batch
import msq_multi as multi
import msq_sites as sites
from msq_area_evidence import _check, _one
from msq_hw_entry import _interaction
from msq_item_select import _item
from msq_landing import _digest, review_pops


# Raw client script, story, objective definition and dispatch. The POP is an
# independent Level 40 + deployed planevent marker, not an objective centre.
_SOURCE = {
    69960: ("ew-2", "d36dd7462d5c3000890349a0dcdf5314e6419830fc0c09acb42a260ea6756cd1",
            (961, 9055194, "QST_AktKme106", (561.765, 9.794, 65.622), 1.98651304)),
    70434: ("dt-1", "424e6f317ff876c2aa40d46dce8494c472dd3d1a4b13c3aecc42e86af90ae0fa",
            (1189, 10307193, "QST_KinGmc102", (-525.825, 28.761, -424.529), 1.09062302)),
    70836: ("dt-3", "3323c7105354e97f6bcfa5385f40dff34695957b36de8374f48f1d6db0b015e8",
            (1186, 11546335, "QST_KinGmh102_002", (-341.157, 10.015, -9.25), -2.38302213)),
}
_ERRORS = (ValueError, TypeError, KeyError, IndexError, AttributeError, OSError, OverflowError)
_EMPTY = [dict(kind="return", method="return", args=[], i=0)]


def _names(ctx, seq):
    cross = ctx["dispatch"]["e28"]["crossCheck"]
    _check(cross["readable"] and cross["orderConsistent"] and not cross["violations"])
    return [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq]


def _single(ctx, seq, kind, pin, assigned, scenes):
    """Keep the target and qualification checks when the adjacent scene was orphaned."""
    from msq_steps import _objective_listeners, _target, _verify_hook

    step = ctx["definition"]["steps"][seq]
    target = _target(ctx, step, kind)
    _check(target[:3] == pin)
    entry = _interaction(ctx, seq, target[0], assigned, "interact-eobj" if kind == "eobj" else "talk")
    listeners = _objective_listeners(ctx, seq, entry)
    names = _names(ctx, seq)
    _check(entry["confidence"] == "order-dp" and entry["actor"]["condition"] == [0, 0]
           and [ctx["raw"]["defines"][n]["value"] for n in names] == [v["id"] for v in listeners]
           and listeners[0]["id"] == target[0])
    _verify_hook(ctx["raw"], seq, names)
    site = sites.validate_site(ctx, kind, *target, scenes)
    _check(site["scenes"] == scenes)
    return site


def _wait(ctx, calls, seq, pin, index, assigned, start, film):
    raw, story = ctx["raw"], ctx["story"]
    obj, action = f"EOBJECT{index}", f"EVENTACTION{index}"
    params = [(v["instruction"], v["value"]) for v in story["questParams"]]
    i = params.index((obj, pin[0]))
    todo = _one(ctx["definition"]["steps"][seq]["todos"])
    _check(params[i+1] == (action, 12) and _names(ctx, seq)[0] == obj
           and raw["defines"][action]["value"] == 12 and todo["qty"] == 1
           and _one(todo["textMacros"])["id"] == pin[0] and "等待" in todo["text"]
           and calls[start] == _EMPTY and sites._returns(calls, start+1) == [([], None)])
    site = _single(ctx, seq, "eobj", pin, assigned, [start, start+1])
    _check(site["fade"] is (not film) and site["clips"] == ([start+1] if film else []))
    return dict(seq=seq, op="wait", sites=[dict(site, eventAction=12)], block="")


def _lightning(ctx, calls, result, move):
    from msq_steps import _PRESENTATION, _target, _witness

    step, talk = ctx["definition"]["steps"][3:5]
    targets = (("EOBJECT0", 2012131, 8960470, 18), ("EOBJECT1", 2012132, 8960471, 20))
    todo = _one(v for v in ctx["story"]["objectives"]["todos"] if v["completesSeq"] == 3)
    _item(ctx, step, 3, 2, 2003234, "UI8BH", targets)
    names = _names(ctx, 3)
    _check(multi._counter(ctx, step, todo) == "UI8AL" and todo["qty"] == 2
           and names[:2] == ["EOBJECT0", "EOBJECT1"]
           and multi._branches(ctx["raw"], 3, names, 2, "UI8AL") == 0
           and [n for n, ops in calls.items() for v in ops if v["method"] == "Inventory"] == [18, 20, 36, 38])
    collected = []
    # UI8BH is the item balance, UI8AL the shared goal. Never use invented
    # nibbles for the client's visual GetGimmickState bits. BatchKey dedupes
    # by the exact actor + placement. The seq 4 replicas are not new targets.
    for i, ((name, actor, row, n), level) in enumerate(zip(targets, todo["levelDetails"], strict=True)):
        _check((level["object"], level["levelId"], level["territoryId"], level["levelType"]) ==
               (actor, row, 961, 45))
        for seq, head, roles in ((3, n, ["present", "target"]), (4, n+18, ["present", "present"])):
            group = ctx["story"]["objectives"]["sequences"][seq]["listeners"]
            _check([(v["role"], v["uint8A"]) for v in group if v["id"] == actor] == list(zip(roles, [1, 8]))
                   and calls[head] == [dict(kind="ui", method="Inventory", actor="quest", args=[True], i=0),
                                       dict(kind="return", method="return", args=[], i=1)]
                   and calls[head+1] == _EMPTY)
        visual = ctx["raw"]["hooks"]["GetGimmickState"]["steps"]
        _check(_one(v for v in visual if v.get("condition", "").endswith(
            f"p2:GetBaseId() == {name} and p1:GetQuestBitFlag8(p0:GetQuestId(), {i+1}) == true"))["args"] == [True, False])
        site = sites.validate_site(ctx, "eobj", actor, row, 961, level["position"], [n, n+1])
        _check(not site["clips"] and not site["fade"])
        collected.append(dict(site, selectItem=2003234, selectScene=n, selectFrom=2, selectCounter="UI8BH"))
    result[3] = dict(seq=3, op="interact", counter="UI8AL", sites=collected, block="")
    # Hermes explicitly offers to lead the party. Both local replies end
    # with the same exit. The quest POP is near the final Hermes placement.
    target = _target(ctx, talk, "npc")
    report = _one(result[-1]["sites"])
    _check(target[:3] == (1040036, 8960462, 961) and _witness(ctx, talk, "npc", 1040036, 255) == [29]
           and [v["method"] for v in calls[29] if v["kind"] not in _PRESENTATION] == ["Menu"]
           and sites._returns(calls, 29) == [([], None)]
           and "我帶你們過去" in [v["text"] for v in calls[29] if v["method"] == "Talk"][-1]
           and report["actor"] == 1040043 and report["clips"] == [40]
           and math.dist(report["position"], move["position"]) < 20)
    site = sites.validate_site(ctx, "npc", *target, [29])
    _check(site["fade"] and not site["clips"])
    result[4] = dict(seq=4, op="talk", sites=[dict(site, move=move)], block="")


def _memories(ctx, calls, result, move):
    from msq_steps import _PRESENTATION

    _check([(v["scene"], v["role"]) for v in ctx["dispatch"]["unusedScenes"]] ==
           [(4, "empty-handler"), (10, "talk"), (19, "talk")]
           and [op["cutsceneIds"] for n in (5, 20) for op in calls[n] if op["method"] == "PlayCutScene"]
           == [[3576], [3577]])
    # Leave both doors to the player. No auto-transport from the Backroom.
    result[1] = _wait(ctx, calls, 1, (2014674, 11546165, 1207), 0, 5, 4, True)
    ask, cancel = [v for v in calls[10] if v["kind"] not in _PRESENTATION]
    local = [v for v in calls[11] if v["kind"] not in _PRESENTATION]
    _check(ask["method"] == "YesNo" and cancel["method"] == "CancelEventScene"
           and cancel["condition"] == f"ret#{ask['id']} == false"
           and [v["method"] for v in local] == ["PointMenu"] + ["PointMenuChangeButtonState"]*4 + ["jmp"]*2
           and ctx["raw"]["defines"]["POINTMENU_01"]["value"] == 10
           and local[0]["args"] == [{"define": "POINTMENU_01"}, 0]
           and [v["args"] for v in local[1:5]] ==
           [[{"define": "POINTMENU_01"}, {"define": "POINTMENU_BUTTON_STATE_CHECKED"}, i] for i in range(4)]
           and all(sites._returns(calls, n) == [([], None)] for n in (10, 11, 19)))
    # Keep the native four-option loop intact. It has no outbound branch
    # value. Only the completed scene, never a single choice, ends this talk.
    site = _single(ctx, 2, "npc", (1053820, 11546248, 1186), 11, [10, 11])
    _check(site["fade"] and not site["clips"])
    result[2] = dict(seq=2, op="talk", sites=[dict(site, prompt="normal")], block="")
    receiver = _one(result[-1]["sites"])
    _check((receiver["actor"], receiver["instance"], receiver["territory"]) == (1053827, 11546326, 1186)
           and receiver["scenes"] == receiver["clips"] == [20]
           and [v["speakerKey"] for v in calls[19] if v["method"] == "Talk"] == ["WUKLAMAT"]*2
           and _one(v for v in calls[20] if v["method"] == "QuestReward")["id"] == 10
           and [(v["method"], v["condition"]) for v in calls[20]
                if v["method"] in ("QuestCompleted", "ContinueEventBGMUntilWarp")] ==
           [("QuestCompleted", "ret#10"), ("ContinueEventBGMUntilWarp", "ret#10")])
    site = sites.validate_site(ctx, "npc", 1053827, 11546326, 1186, receiver["position"], [19, 20])
    _check(site["clips"] == [20] and not site["fade"])
    result[-1] = dict(result[-1], sites=[dict(site, rewardScene=20, move=move)])


# Four independent announce flags. The two repeatable contacts have
# optional follow-up lines, but none of those lines is an extra objective.
_SURVEY = (
    ("ACTOR13", 1047533, 10307399, "UI8AL", [16], 0, "XBALAALHUNGRY04898"),
    ("EOBJECT0", 2013645, 10307431, "UI8BL", [18, 19], 2, "香蕉皮"),
    ("EOBJECT1", 2013646, 10307432, "UI8CH", [20, 21], 31, "香辛料"),
    ("ACTOR26", 1051340, 10873225, "UI8BH", [34], 0, "HOOBIGOBAKOOLJAJAMINIONSA"),
)


def _survey_flags(ctx):
    from msq_steps import _NEGATED, _SEQUENCES

    names = _names(ctx, 2)
    raw = ctx["raw"]
    group = ctx["story"]["objectives"]["sequences"][2]["listeners"]
    _check([raw["defines"][k]["value"] for k in names] == [v["id"] for v in group]
           and [v["id"] for v in group if v["role"] == "area-target"] == [t[1] for t in _SURVEY])
    flags = {t[0]: t[3] for t in _SURVEY}
    for hook in ("IsAcceptEvent", "IsAnnounce"):
        expected, actual = [], []
        for i, name in enumerate(names):
            terms = [f"not (p3 == {n})" for n in names[:i]] + ["p3 == " + name]
            if name in flags and (hook == "IsAnnounce" or name in ("EOBJECT1", "ACTOR26")):
                expected.append((False, terms + [f"1 <= p1:GetQuest{flags[name]}(p0:GetQuestId())"]))
            expected.append((hook == "IsAcceptEvent" or name in flags, terms))
        for op in raw["hooks"][hook]["steps"]:
            cond = _NEGATED.sub("", op.get("condition", ""))
            if _SEQUENCES.findall(cond) == ["2"]:
                terms = [t for t in cond.split(" and ") if t]
                _check(op["method"] == "return" and _SEQUENCES.fullmatch(terms[0]))
                actual.append((_one(op["args"]), terms[1:]))
        _check(actual == expected)


def _village(ctx, calls, result, move):
    # TC 0 offers, 1 introduces, 2 accepts exactly once. The film on 3
    # follows that acceptance, before the conversation with Koana.
    first = _one(result[0]["sites"])
    koana = _one(result[1]["sites"])
    params = [(p["instruction"], p["value"]) for p in ctx["story"]["questParams"]]
    _check(first["scenes"] == [0, 1, 2] and params[5:7] == [("POPRANGE0", 10307193), ("ACTOR5", 1047525)]
           and koana["actor"] == 1047525 and math.dist(move["position"], koana["position"]) < 4
           and [(n, v["method"]) for n, ops in calls.items() for v in ops
                if v["method"] in ("QuestOffer", "QuestAccepted", "PlayCutScene")] ==
           [(0, "QuestOffer"), (2, "QuestAccepted"), (3, "PlayCutScene")]
           and _one(v for v in calls[3] if v["method"] == "PlayCutScene")["cutsceneIds"] == [3309]
           and all(sites._returns(calls, n) == [([], None)] for n in (1, 2, 3)))
    offer = sites.validate_site(ctx, "npc", 1047521, 10306962, 1189, first["position"], [0, 1, 2, 3])
    _check(offer["clips"] == [3] and offer["fade"])
    result[0] = dict(result[0], sites=[dict(offer, move=move)])

    step = ctx["definition"]["steps"][2]
    todo = _one(v for v in ctx["story"]["objectives"]["todos"] if v["completesSeq"] == 2)
    _check(step["type"] == "interact-eobj" and step["alsoTypes"] == ["talk"]
           and multi._counter(ctx, step, todo) == "UI8AH" and todo["qty"] == 4
           and [v["id"] for v in todo["targets"]] == [v[1] for v in _SURVEY]
           and all(t["levelType"] == 51 and t["object"] == 0 for t in todo["levelDetails"]))
    _survey_flags(ctx)
    # Type 51 is a map hint. Use only the uniquely placed quest-layer
    # actors. The dispatch's order-dp assignments include ambient chatter.
    table = json.loads(sites._zone_file(ctx, 1189)[0].read_bytes())
    contacts = []
    for name, actor, instance, flag, scenes, action, cue in _SURVEY:
        kind, group, field = ("eobj", "eobjs", "eobjBaseId") if action else ("npc", "npcs", "enpcBaseId")
        row = _one(v for v in table[group] if v[field] == actor)
        _check(row["instanceId"] == instance and row["layer"] == "QST_KinGmc102"
               and row["evidence"]["position"] == "client-layout"
               and ctx["raw"]["defines"][name]["value"] == actor
               and all(sites._returns(calls, n) == [([], None)] for n in scenes))
        site = sites.validate_site(ctx, kind, actor, instance, 1189, row["position"], scenes)
        _check(site["scenes"] == scenes and not site["fade"] and not site["clips"])
        if action:
            event = "EVENTACTION" + name[-1]
            _check(params[params.index((name, actor))+1] == (event, action)
                   and ctx["raw"]["defines"][event]["value"] == action and calls[scenes[0]] == _EMPTY
                   and cue in _one(v for v in calls[scenes[1]] if v["method"] == "SystemTalk")["text"])
            site["eventAction"] = action
        else:
            _check(any(v["method"] == "Talk" and v["actor"] == "target" and v["speakerKey"] == cue
                       for v in calls[scenes[0]]))
        contacts.append(dict(site, flag=flag))
    result[2] = dict(seq=2, op="mixed", counter="UI8AH", sites=contacts, block="")
    # The proposed scene 51 is an empty placeholder. Only 36/37 are the
    # timed lead-in and the party's reconstruction of the recipe.
    _check(calls[51] == _EMPTY and calls[52] == _EMPTY
           and any("整理一下現有的情報" in v.get("text", "") for v in calls[37])
           and sum(v["method"] == "Menu" for v in calls[37]) == 5)
    result[3] = _wait(ctx, calls, 3, (2013647, 10307449, 1189), 2, 51, 36, False)


def _bind(ctx, stages):
    from msq_steps import _qualification, make_steps

    q = ctx["id"]
    lane, signature, expected = _SOURCE[q]
    _check(ctx["root"] == batch.ROOT and ctx["lane"] == lane
           and _digest([ctx[k] for k in ("raw", "story", "definition", "dispatch")]) == signature
           and stages == [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)]
           and not stages[0]["block"] and not stages[-1]["block"])
    for stage in stages[1:-1]:
        _qualification(ctx, stage["seq"])
    pin = _one(review_pops(ctx).values())["pin"]
    _check(pin == expected)
    zone, pop, _, point, yaw = pin
    result = stages[:]
    apply = {69960: _lightning, 70434: _village, 70836: _memories}[q]
    apply(ctx, sites._script(ctx), result, dict(territory=zone, pop=pop, position=list(point), yaw=yaw))
    _check(not any(v["block"] for v in result) and not batch.unbound_content(ctx, result))
    return result


def bind(ctx, stages):
    if not isinstance(ctx, dict) or type(ctx.get("id")) is not int or ctx["id"] not in _SOURCE:
        return None
    try:
        return _bind(ctx, stages)
    except _ERRORS:
        return None


def matches(ctx, stage):
    from msq_steps import make_steps

    try:
        if ctx["id"] != 70434 or stage["seq"] not in (0, 2):
            return False
        result = bind(ctx, [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)])
        return result is not None and result[stage["seq"]] == stage
    except _ERRORS:
        return False
