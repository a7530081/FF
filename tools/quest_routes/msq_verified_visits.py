"""Reviewed TC visits where dispatch dropped or misassigned a neighbour.

Only the normal completion path is represented. The native scripts retain
their prompts, movie arguments and cosmetic changes. Chat is a separate
adapter so a host without text and distinct-target checks stays closed.
"""
import json

import msq_batch as batch
import msq_sites as sites
import msq_target_flags as flags
from msq_area_evidence import _check, _one
from msq_landing import _digest, review_pops
from msq_multi import _speech

_ERRORS = (ValueError, TypeError, KeyError, AttributeError, OSError, OverflowError, IndexError)

# Pin raw handlers, Quest (including listeners and text), XDEF, dispatch and
# input route together. A newly resolved upstream step needs fresh review.
_SOURCE = {
    67893: ("hw-4", "b917ae5bbe7582fbedf2c5a6b114cb2e0198f6918d0dbcca7a1faffe5a86ecf4"),
    69182: ("shb-3", "94abeaee70704bf13aff15fbb03dabb4c0cdb34536c84d8b99aaf3608ca16837"),
    70489: ("dt-3", "c4c9c4fff63c8434c14f8bc89fbfad4201052531b08672d490dff1eed0605e51"),
    68083: ("sb-3", "27f1588346182a46eabdaea7b9eafaa4c128f92f5369fa40da07c99f2f0080ef"),
    70400: ("dt-1", "3a575a412648260bfbcd6c031f6378d4490b84feaee4c8be03d23235f4b104f5"),
    67772: ("hw-4", "e6367f9a23a5668a33da87f60787564e46b37dee926b989e627a1c3763c8eebd"),
    70406: ("dt-1", "c2a8a56de634f3b528af602bb1c88b97eff038d3124bb01b94cafa35a21c6e29"),
}

# Sequence -> POPRANGE in Quest parameter order, checked against the actual
# territory marker. The player still travels from there to the next contact.
_MOVES = {
    67893: {
        1: (132, 6741703, "QST_HeaVng102", (27.917, -19., 100.622), -.1661503),
        2: (156, 6606377, "QST_HeaVng102", (124.716, -15.168, -426.058), 2.86106535),
        255: (351, 6562405, "QST_HeaVng102", (2.317, 0., -4.867), -1.56301439),
    },
    69182: {1: (819, 7936302, "QST_LucKmf103", (73.232, 0., 9.196), -1.03634273)},
    70489: {
        1: (1192, 10398216, "QST_KinGmf108", (254.825, -12.853, 26.511), 2.39160708),
        3: (1192, 10398235, "QST_KinGmf108", (339.61, 26.967, -293.957), 1.92626219),
    },
    68083: {1: (635, 6997562, "QST_StmBda621", (-135.167, .598, -75.924), .96611306)},
    70400: {0: (1185, 10312644, "QST_KinGma105", (-54.119, 95.5, -104.658), 0.)},
    67772: {0: (397, 6184802, "QST_HeaVnc106", (512.667, 217.952, 773.868), -1.57824174)},
    70406: {
        2: (1188, 10313145, "QST_KinGma111", (64.224, .722, -387.544), 1.33344902),
        3: (1188, 10313148, "QST_KinGma111", (-43.395, 1.243, -390.232), -1.57878986),
    },
}


def _moves(ctx, result):
    expected = _MOVES[ctx["id"]]
    points = review_pops(ctx)
    _check(set(points) == {v[1] for v in expected.values()})
    for i, (seq, pin) in enumerate(expected.items()):
        zone, pop, _, pos, yaw = pin
        _check(points[pop]["pin"] == pin and ctx["raw"]["defines"][f"POPRANGE{i}"]["value"] == pop)
        index = -1 if seq == 255 else seq
        stage = result[index]
        site = _one(stage["sites"])
        _check(stage["seq"] == seq and "move" not in site and
               (site["fade"] or site["clips"] or site.get("prompt") == "direct"))
        move = dict(territory=zone, pop=pop, position=list(pos), yaw=yaw)
        result[index] = dict(stage, sites=[dict(site, move=move)])


def _movies(calls, scene, ids):
    _check([v["cutsceneIds"] for v in calls[scene] if v["method"] == "PlayCutScene"] ==
           [[n] for n in ids])


def _prompt(calls, n, ident, cancel, text):
    ask = _one(v for v in calls[n] if v["method"] == "YesNo")
    stop = _one(v for v in calls[n] if v["method"] == "CancelEventScene")
    _check(ask["id"] == ident and text in ask["text"] and not ask.get("condition")
           and stop["condition"] == cancel and not stop["args"] and ask["i"] < stop["i"]
           and calls[n][-2] == stop and calls[n][-1]["method"] == "return"
           and not calls[n][-1]["args"] and not calls[n][-1].get("condition"))


def _observatory(ctx, calls, target, point):
    # The two nested tests are native presentation arguments of one fixed
    # film. Check the full expression before adding the film to the gate.
    one, two = "p1:IsQuestCompleted(QUEST_01)", "p1:IsQuestCompleted(QUEST_02)"
    second = {"select": {"if": two, "then": 1, "else": 0}}
    clip = calls[3][1]
    _check(clip["args"] == [{"define": "CUTSCENE0"}, None, {"select": {"if": one, "then": 1, "else": 0}},
                            {"select": {"if": one, "then": 0, "else": second}}]
           and clip["cutsceneIds"] == [2056] and clip["cutsceneLines"] == [74]
           and not any(v.get("condition") or v["kind"] == "fade" for v in calls[3])
           and ctx["raw"]["defines"]["CUTSCENE0"]["value"] == 2056
           and _one(v for v in ctx["story"]["cutscenes"] if v["instruction"] == "CUTSCENE0")
           == dict(instruction="CUTSCENE0", cutsceneId=2056, path="cut/ex3/lucact/lucact06020/lucact06020.cutb"))
    gate = sites.validate_site(ctx, "npc", *target, point, [2])
    _check(not gate["fade"] and not gate["clips"])
    return dict(gate, scenes=[2, 3], clips=[3])


def _contact(ctx, calls, seq, target, head, order, speaker, line, films=(), prompt=None):
    from msq_steps import _qualification, _script, _target

    _qualification(ctx, seq)
    step = ctx["definition"]["steps"][seq]
    wait = step["type"] == "wait-at-location"
    kind = "eobj" if wait else "npc"
    actor, instance, zone, point = _target(ctx, step, kind)
    listener = _one(v for v in _one(r["listeners"] for r in ctx["story"]["objectives"]["sequences"]
                                    if r["seq"] == seq) if v["role"] == "target")
    entry = _one(v for v in ctx["dispatch"]["interactions"] if v["sequence"] == seq
                 and v["actor"]["id"] == actor)
    _check(step["type"] in ("talk", "wait-at-location") and (actor, instance, zone) == target
           and listener["id"] == actor and listener["uint8A"] == 1
           and listener["todoIndex"] == _one(step["todos"])["index"]
           and ctx["raw"]["defines"][entry["actor"]["define"]]["value"] == actor
           and entry["headScene"] == head)
    if speaker:
        first = next((v for v in calls[order[0]] if v["kind"] == "talk"), None)
        _check(first and first["actor"] == "target" and first["speakerKey"] == speaker
               and first["textKey"].endswith(f"_{line:03d}"))
    for n in order:
        if prompt and n == order[0]:
            _prompt(calls, n, *prompt)
        elif ctx["id"] == 70406 and n in (16, 18):
            _check([v["method"] for v in calls[n]] == ["ContinueEventBGMUntilWarp", "BeginCutScene",
                   "PlayCutScene", "EndCutScene", "Skip", "return"] and n == order[-1])
        else:
            _script(ctx, [n])
    _movies(calls, order[-1], films)
    if ctx["id"] == 69182 and seq == 1:
        site = _observatory(ctx, calls, target, point)
    else:
        site = sites.validate_site(ctx, kind, *target, point, order)
    _check(site["scenes"] == order and site["clips"] == (order[-1:] if films else []))
    if prompt:
        site["prompt"] = "direct" if ctx["id"] == 67893 else "normal"
    if wait:
        # TC EventAction 12 = 等待 (5s). Both have a single action and EObj.
        todo = _one(step["todos"])
        _check(todo["text"] == "在〔…〕等待" and _one(todo["textMacros"])["id"] == actor
               and ctx["raw"]["defines"]["EVENTACTION0"]["value"] == 12
               and [(v["instruction"], v["value"]) for v in ctx["story"]["questParams"]
                    if v["instruction"].startswith(("EVENTACTION", "EVENT_ACTION"))] == [("EVENTACTION0", 12)])
        hooks = ctx["raw"]["hooks"]
        guards = [v for v in hooks["IsAcceptEvent"]["steps"] if " and p3 == EOBJECT0" in v.get("condition", "")]
        if ctx["id"] == 70400:
            # NPC hooks omit SEQ_4. Use the sole Quest listener, YesNo,
            # GetTodoArgs and the next handler's explicit answer to the wait.
            _check(not guards and entry["actor"]["listenerRow"] == 19 and entry["actor"]["condition"] == [0, 0]
                   and entry["trigger"] == "interact-eobj" and len(step["interactions"]) == 1
                   and hooks["IsTodoChecked"]["steps"][4]["args"] == [True]
                   and hooks["GetTodoArgs"]["steps"][4]["args"] == [{"expr": "p1:GetQuestUI8AL(p0:GetQuestId())"}, 0]
                   and "讓你久等了" in _one(v["text"] for v in calls[24] if v.get("textKey", "").endswith("_061")))
        else:
            _check([v["args"] for v in guards] == [[False], [True]]
                   and guards[1]["condition"].endswith(f" == SEQ_{seq} and p3 == EOBJECT0")
                   and guards[0]["condition"] == guards[1]["condition"] + " and 1 <= p1:GetQuestUI8AL(p0:GetQuestId())")
        site["eventAction"] = 12
    return dict(seq=seq, op="wait" if wait else "talk", block="", sites=[site])


def _group(ctx, seq, counter, group, zone, ids):
    from msq_steps import _qualification

    _qualification(ctx, seq)
    step = ctx["definition"]["steps"][seq]
    rows = flags._targets(ctx, step, counter, group)
    if seq == 2:
        # Includes the per-actor UI8BL / UI8AL / UI8BH guards as well as
        # ordinary ambient listeners. UI8AH is the separate shared count.
        flags._branches(ctx, seq, counter, group, rows)
    table = json.loads(sites._zone_file(ctx, zone)[0].read_bytes())
    _check(table["territory"] == zone)
    result = []
    for target, todo, (instance, layer) in zip(group, rows, ids, strict=True):
        row = _one(v for v in table["npcs"] if v["enpcBaseId"] == target.actor and v["instanceId"] == instance)
        _check(row["layer"] == layer and todo[2]["territoryId"] == zone)
        result.append(flags._site(ctx, step, target, todo, row, layer, None))
    return result


def _interviews(ctx, calls):
    from msq_steps import _script

    group = (flags.Target(1016569, 22, "CITIZENB02233", 39, "UI8BL"),
             flags.Target(1016570, 24, "CITIZENC02233", 40, "UI8AL"),
             flags.Target(1011235, 26, "JOSSELOUX", 41, "UI8BH"))
    contacts = _group(ctx, 2, "UI8AH", group, 397,
                      ((6184578, "QST_HeaVnc103"), (6184579, "QST_HeaVnc103"), (5787378, "QST_ENPC_001_HANDLER")))
    for t, repeat_index in zip(group, (0, -1, -1), strict=True):
        _script(ctx, [t.first, t.first + 1, t.later])
        lead = _speech(calls[t.first])
        repeat = _speech(calls[t.first + 1])
        later = _one(v for v in ctx["dispatch"]["interactions"]
                     if v["sequence"] == 255 and v["actor"]["id"] == t.actor)
        _check(later["headScene"] == t.later and not later["completesStep"]
               and repeat == _speech(calls[t.later]) and lead[0] == repeat[0] == t.speaker
               and len(lead[1]) > 1 and repeat[1] == [lead[1][repeat_index]] and max(lead[2]) < min(repeat[2]))
    return dict(seq=2, op="talk", block="", counter="UI8AH", sites=contacts)


def _greetings(ctx, calls):
    from msq_steps import _script

    group = (flags.Target(1046699, 9, "HANUHANUNOTFEELING04866", None),
             flags.Target(1046752, 11, "HANUHANUMELANCHOLY04870", None),
             flags.Target(1046753, 13, "HANUHANUSAD04870", None))
    contacts = _group(ctx, 1, "UI8AL", group, 1188,
                      ((10312803, "QST_KinGma107"), (10313135, "QST_KinGma111"), (10313136, "QST_KinGma111")))
    sheet = ctx["story"]["objectives"]
    todo = _one(v for v in sheet["todos"] if v["completesSeq"] == 1)
    listeners = _one(v["listeners"] for v in sheet["sequences"] if v["seq"] == 1)
    hook = ctx["raw"]["hooks"]["IsAcceptSayEvent"]["steps"]
    phrase, key = "噢霍卡利", "TEXT_KINGMA111_04870_SAYTODO_000_046"
    _check(len(hook) == 11 and [v["args"] for v in hook[-2:]] == [[False, 0], []]
           and "「說話」" in todo["text"] and f"「{phrase}」" in todo["text"])
    tests = ["p1:GetQuestSequence(p0:GetQuestId()) == SEQ_1"]
    for i, (target, site, level) in enumerate(zip(group, contacts, todo["levelDetails"], strict=True)):
        compare, yes, no = hook[3*i:3*i+3]
        name, bit = f"ACTOR{i+7}", i+1
        test = f"p2:GetBaseId() == {name}"
        where = " and ".join([*tests, test])
        tests.append(f"not ({test})")
        matched = f"ret#{3+2*i} == true"
        _check(ctx["raw"]["defines"][name]["value"] == target.actor
               and [(v["id"], v["uint8A"], v["role"], v["todoIndex"]) for v in listeners[2*i:2*i+2]]
               == [(target.actor, 1, "present", 255), (target.actor, 23, "target", 0)]
               and compare["method"] == "CompareString" and compare["id"] == 3+2*i
               and compare["args"] == [{"param": 3}, {"define": key}, {"define": "COMPARE_STRING_INCLUDE"}]
               and compare["text"] == phrase and compare["condition"] == where
               and yes["condition"] == f"{where} and {matched} and p1:GetQuestBitFlag8(p0:GetQuestId(), {bit}) == false"
               and yes["args"] == [True, {"define": f"SAY_SEQ1_{name}_{i}"}]
               and no["condition"] == f"{where} and not ({matched})" and no["args"] == [False, 0])
        hint, success = target.first-1, target.first
        _script(ctx, [hint, success])
        message = _one(v for v in calls[hint] if v["method"] == "SystemTalk")
        _check(_speech(calls[hint])[0] == _speech(calls[success])[0] == target.speaker
               and f"「{phrase}」" in message["text"] and "「說話」" in message["text"]
               and _speech(calls[success])[1][0] == phrase + "！" and level["radius"] == 1.)
        # Level radius is a conservative local limit. sayBit is the hook
        # index, independent of the UI8AL count of distinct successes.
        site.update(sayText=phrase, sayMode="include", sayRadius=level["radius"], sayBit=bit, sayHint=hint)
    return dict(seq=1, op="say", block="", counter="UI8AL", sites=contacts)


def _resolve(ctx, route):
    q = ctx["id"]
    lane, digest = _SOURCE[q]
    _check(ctx["root"] == batch.ROOT and ctx["lane"] == lane and type(route) is list
           and _digest([ctx[k] for k in ("raw", "story", "definition", "dispatch")] + [route]) == digest)
    calls = sites._script(ctx)
    result = list(route)

    def visit(seq, *args, **kwargs):
        result[seq] = _contact(ctx, calls, seq, *args, **kwargs)

    if q == 67893:
        # Cid's final instructions in 4 name Hida. Her native YesNo is the
        # entire second interaction, with no FadeOut in that handler.
        _check("希妲" in _one(v["text"] for v in calls[4] if v.get("textKey", "").endswith("CID_000_029"))
               and "著陸" in _speech(calls[8])[1][0])
        visit(1, (1018046, 6532518, 132), 4, [3, 4], "CID", 12)
        visit(2, (1000107, 1141021, 132), 7, [7], "HIDA", 30, prompt=(4, "ret#4 == false", "前往摩杜納"))
        # Movie 12 carries its BGM into 13. Tataru's preview of the travel
        # outfit stays inside scene 13. Only that scene offers the reward.
        _movies(calls, 12, [1307])
        report = _one(route[-1]["sites"])
        _check((report["actor"], report["instance"], report["scenes"]) == (1018041, 6532685, [13])
               and calls[12][5]["method"] == "ContinueEventBGM" and calls[13][1]["method"] == "StopEventBGM"
               and calls[13][144]["method"] == "QuestReward" and calls[13][145]["method"] == "QuestCompleted"
               and calls[13][145]["condition"] == "ret#145")
        site = sites.validate_site(ctx, "npc", 1018041, 6532685, 351, report["position"], [12, 13])
        _check(site == dict(report, scenes=[12, 13], clips=[12]))
        result[-1] = dict(route[-1], sites=[dict(site, rewardScene=13)])
    elif q == 69182:
        # The prior-quest selections are client movie arguments. Neither
        # option changes the clip or the next contact.
        _check([ctx["raw"]["defines"][k]["value"] for k in ("QUEST_01", "QUEST_02")] == [66031, 66737])
        visit(1, (1030533, 8049587, 819), 3, [2, 3], "CRYSTALGATEKEEPER", 5, [2056],
              (5, "not ret#5 == true", "前往觀星室"))
        visit(3, (1027225, 7789118, 819), 6, [5, 6], "BOARDINGGATETOKHOLUSIA", 30, [2057])
    elif q == 70489:
        # 019 welcomes the party into the volcano. The first film starts
        # with 020 inside. Scene 15 invites the party to watch the next
        # match, immediately followed by the second movie.
        visit(1, (1047917, 10398203, 1192), 7, [6, 7], "ASYLEVOLCANEGUARD", 18, [3394])
        visit(3, (1047925, 10398228, 1192), 15, [15, 16], "CAHCIUA", 90, [3395])
    elif q == 68083:
        # 8 starts Orella's walk. 9 waits for the target's movement, then
        # continues her lines 041 -> 042. The DP assignment to a bystander
        # cannot explain either transition. 15 contains no instruction.
        _check(calls[8][-3]["method"] == "WalkOut" and calls[9][1]["method"] == "WaitForMove"
               and calls[8][-3]["actor"] == calls[9][1]["actor"] == "target"
               and _speech(calls[8])[2] == [40, 41]
               and _one(v for v in calls[9] if v["method"] == "Talk" and v["actor"] == "target")
               ["textKey"].endswith("_ORELLA_000_042")
               and calls[15] == [dict(kind="return", method="return", args=[], i=0)])
        visit(1, (1019486, 6866736, 635), 8, [8, 9], "ORELLA", 40)
        visit(2, (2008216, 6865669, 635), 16, [16], None, None, [1478, 1613])
    elif q == 70400:
        # Both parts of the ceremony request continuous BGM until warp.
        _movies(calls, 2, [3271, 3272])
        _check(all(any(v["method"] == "ContinueEventBGMUntilWarp" for v in calls[n]) for n in (1, 2)))
        start = _one(route[0]["sites"])
        site = sites.validate_site(ctx, "npc", start["actor"], start["instance"], 1185, start["position"], [0, 1, 2])
        _check(site == dict(start, scenes=[0, 1, 2], clips=[2]))
        result[0] = dict(route[0], sites=[site])
        visit(2, (1046528, 10312626, 1185), 12, [12, 13], "ALPHINAUD", 25, [3273])
        visit(4, (2013594, 10318205, 1185), 23, [23, 24], None, None,
              prompt=(0, "ret#0 == false", "等待同伴"))
    elif q == 67772:
        _movies(calls, 2, [1145, 1146, 1147])
        _check(_speech(calls[10])[2] == [50, 51, 52] and "巡視" in _speech(calls[10])[1][-1]
               and _speech(calls[12])[0] == "CITIZENA02233")
        visit(1, (1016579, 6184804, 397), 12, [10], "THANCRED", 50)
        result[2] = _interviews(ctx, calls)
    elif q == 70406:
        result[1] = _greetings(ctx, calls)
        _check("打招呼" in _speech(calls[14])[1][0] and "你回來了" in _speech(calls[15])[1][0])
        visit(2, (1046750, 10313114, 1188), 16, [15, 16], "WUKEVU", 70, [3278])
        visit(3, (1046754, 10313138, 1188), 17, [17, 18], "WUKLAMAT", 115, [3279])
    _moves(ctx, result)
    _check(not any(v["block"] for v in result) and not batch.unbound_content(ctx, result))
    return result


def _project(ctx, route, say):
    try:
        q = ctx["id"]
        if type(q) is int and q in _SOURCE and (q == 70406) == say:
            return _resolve(ctx, route)
    except _ERRORS:
        pass
    return None


def bind(ctx, route):
    return _project(ctx, route, False)


def say_route(ctx, route):
    return _project(ctx, route, True)


def matches(ctx, stage):
    from msq_steps import make_steps

    try:
        seq = stage["seq"]
        if ctx["id"] in _SOURCE and type(seq) is int and 0 <= seq <= 255:
            original = [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)]
            route = _project(ctx, original, ctx["id"] == 70406)
            index = -1 if seq == 255 else seq
            return (route is not None and route[index] != original[index]
                    and stage == route[index] and _digest(stage) == _digest(route[index]))
    except _ERRORS:
        pass
    return False
