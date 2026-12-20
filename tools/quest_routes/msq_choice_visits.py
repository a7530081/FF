"""TC choices followed by real territory events and optional re-entry.

A departure only transports. The territory listener and its entire scene must
finish before the next objective. No menu choice supplies a duty result.
"""
import math
from typing import NamedTuple

import msq_batch as batch
import msq_landing as landing
import msq_sites as sites
from msq_delivery import _check, _one, _reply, _SEQ


# Raw script, journal, XDEF, dispatch and untouched input route, including
# every alternate conversation, cancel, return, movie parameter and trigger.
_SOURCE = {
    68681: "06d8bdbd9f7a925a6988a7b3adef29e5b0a1cb782449d37fec52bf64e89a913f",
    69988: "01d08b952f60e44d791699e512dbb3f7d57517bc5943091ad796767939e204be",
    70286: "2480ae1f317e9978576e5b32948815807a54a23919778a7b71ad5026391d5984",
    70448: "a6606eab936b2dcb885fa7805e3aef6c827fdb6164e4ef9a954397a17515f747",
    70780: "85f814efcc40c4cbb886d5ebf28975a6d190ec57acfa7b40239620d30eaa0090",
    70903: "bdc7c8c97f0468293b2945a8d9310bcc3017ac13d9ca93bd419e41f7c161bdb5",
}
_ERRORS = (KeyError, ValueError, TypeError, IndexError, AttributeError, OSError, OverflowError)


class Visit(NamedTuple):
    seq: int
    gate: tuple       # Actor, layout instance, origin territory
    destination: int
    level: int        # Type 51 ToDo marker. Never a player spawn.
    scene: int
    films: tuple
    result: object    # YesNo register at the gate, or None for unconditional travel
    pop: int


_VISITS = {
    68681: Visit(1, (1024974, 7226675, 759), 744, 7603486, 6, (1809,), 6, 7593274),
    69988: Visit(3, (1039847, 8959190, 956), 960, 8981043, 45, (2711, 2712, 2713, 2714), 0, 8959206),
    70286: Visit(2, (1030533, 8049587, 819), 844, 9939865, 9, (3176,), 5, 9932159),
    70448: Visit(2, (1047484, 10465666, 1185), 1190, 10467408, 5, (3328,), None, 10434585),
    70780: Visit(4, (1047501, 10602750, 1185), 1170, 11067017, 8, (3521,), None, 11039847),
}

# Original Level rows plus independently decoded planevent layers and heading.
_POPS = {
    68012: ((628, 6938534, "QST_StmBda207", (150.976, 14.776, 92.587), -1.56189275),
            (613, 6881549, "QST_StmBda207", (851.873, 5.923, 852.978), -2.3971023)),
    68681: ((744, 7226900, "QST_WARP", (-0.156, 0.0, 16.242), 3.14159265),
            (744, 7593274, "QSR_StmBde103", (0.13, 0.021, 3.081), 3.13237611)),
    69988: ((960, 8959206, "QST_AktKmg103", (-376.004, 80.677, 612.33), -2.84242206),),
    70286: ((844, 9932159, "QST_AktKml107", (1.591, 0.0, -0.989), -2.47518808),
            (963, 9940078, "QST_AktKml107", (-4.095, 3.03, -213.956), 2.31425366)),
    70448: ((1190, 10434585, "QST_KinGmd101", (281.128, 12.075, 680.122), -2.75651172),
            (1190, 10434589, "QST_KinGmd101", (346.766, -1.581, 449.769), -2.78719722)),
    70780: ((1170, 11039847, "QST_KinGmg101_002", (4.199, 3.095, -64.856), -0.98032306),),
    70903: ((1186, 11860530, "QST_KinGmi104_002", (-21.114, 38.807, -409.807), -1.99697058),),
}


def _moves(ctx):
    pins = _POPS[ctx["id"]]
    rows = landing.review_pops(ctx)
    _check(tuple(v["pin"] for v in rows.values()) == pins)
    return {pop: dict(territory=zone, pop=pop, position=list(p), yaw=yaw) for zone, pop, _, p, yaw in pins}


def _listener(ctx, visit):
    from msq_steps import _qualification

    raw, story, dispatch = ctx["raw"], ctx["story"], ctx["dispatch"]
    seq, actor = visit.seq, visit.gate[0]
    step = ctx["definition"]["steps"][seq]
    _qualification(ctx, seq)
    marker, local = _one(step["areaRows"]), _one(step["todos"])
    todo = _one(v for v in story["objectives"]["todos"] if v["completesSeq"] == seq)
    detail = _one(todo["levelDetails"])
    param = _one(story["content"]["territoryParams"])
    _check(step["type"] == "unknown" and step["kinds"] == ["talk", "zone-arrival"]
           and step["alsoTypes"] == ["talk"] and not story["content"]["questBattles"]
           and not story["content"]["instanceContent"] and not dispatch["questBattleIds"]
           and not any(step.get(k) for k in ("kills", "questBattleId", "dutyClearCfcId", "emotes", "tradeItems"))
           and param["instruction"] == "TERRITORYTYPE0"
           and param["territoryId"] == visit.destination == raw["defines"]["TERRITORYTYPE0"]["value"]
           and marker["levelRow"] == detail["levelId"] == visit.level and marker["levelType"] == 51
           and marker["territoryId"] == visit.destination and marker["evidence"] == "client-sheet"
           and detail["object"] == 0 and marker["todoIndex"] == todo["index"] == local["index"]
           and todo["qty"] == local["qty"] == 1 and todo["levels"] == [visit.level] and not todo["standingBy"]
           and all(marker[k] == detail[k] for k in ("territoryId", "position", "radius", "levelType")))
    listeners = _one(v["listeners"] for v in story["objectives"]["sequences"] if v["seq"] == seq)
    active = [v for v in listeners if v["role"] != "present"]
    cross = dispatch["e28"]["crossCheck"]
    order = cross["listenerOrder"]
    names = [v["actorDefine"] for v in order if v["sequence"] == seq]
    _check(cross["readable"] and cross["orderConsistent"] and not cross["violations"] and not cross.get("conflicts")
           and [(v["id"], v["role"]) for v in todo["targets"]] == [(5020000, "content-result"), (actor, "area-target")]
           and [(v["id"], v["uint8A"], v["todoIndex"]) for v in active] ==
           [(5020000, 15, local["index"]), (actor, 1, local["index"])]
           and names[0] == "BASE_ID_TERRITORY_TYPE" and raw["defines"][names[1]]["value"] == actor)
    prior = sorted({v["sequence"] for v in order if v["sequence"] < seq})
    prefix = " and ".join([f"not ({_SEQ} == SEQ_{n})" for n in prior] + [f"{_SEQ} == SEQ_{seq}"])
    arrival = prefix + " and p3 == BASE_ID_TERRITORY_TYPE"
    if ctx["id"] != 68681:
        arrival += " and p2 == OBJ_KIND_PC and p0:GetCurrentTerritoryType() == TERRITORYTYPE0"
    gate = prefix + " and not (p3 == BASE_ID_TERRITORY_TYPE) and p3 == " + names[1]
    hooks = raw["hooks"]["IsAcceptEvent"]["steps"]
    for guard in (arrival, gate):
        _reply(_one(v for v in hooks if v.get("condition") == guard), [True], guard)
    return marker


def _departure(ctx, script, visit, n, move):
    actor, instance, zone = visit.gate
    entry = _one(v for v in ctx["story"]["scriptActors"] if v["id"] == actor)
    place = _one(entry["placementCandidates"])
    _check((place["object"], place["levelId"], place["territoryId"]) == visit.gate
           and place["levelType"] == 8 and zone != visit.destination == move["territory"])
    calls = script[n]
    result, empty = [v for v in calls if v["method"] == "return"]
    if visit.result is None:
        _check([v["method"] for v in calls[:-2]] == ["FadeOut", "WaitForFade", "Skip"])
        _reply(result, [True])
    else:
        ask = _one(v for v in calls if v["method"] == "YesNo")
        _check(ask["id"] == visit.result and not ask.get("condition") and ask["actor"] == "quest"
               and not any(v["method"] == "CancelEventScene" for v in calls)
               and all(v["condition"] == f"ret#{visit.result} == true" for v in calls[ask["i"]+1:-2]))
        _reply(result, [{"result": visit.result}])
    _reply(empty, [])
    gate = sites.validate_site(ctx, "npc", *visit.gate, place["position"], [n])
    _check(gate["scenes"] == [n] and not gate["clips"] and gate["fade"] == (ctx["id"] != 68681))
    return dict(gate, move=move)


def _arrival(ctx, script, visit, moves):
    marker = _listener(ctx, visit)
    n = visit.scene
    calls = script[n]
    _check(not any(v.get("condition") for v in calls)
           and [v["method"] for v in calls if v["method"] in ("BeginCutScene", "PlayCutScene", "EndCutScene")]
           == ["BeginCutScene", *(["PlayCutScene"] * len(visit.films)), "EndCutScene"])
    _reply(_one(v for v in calls if v["method"] == "return"), [])
    films = [v for v in calls if v["method"] == "PlayCutScene"]
    for op, film in zip(films, visit.films, strict=True):
        sites._check_clip(ctx, n, op)
        key = op["args"][0]["define"]
        _check(op["cutsceneIds"] == [film] and ctx["raw"]["defines"][key]["value"] == film)
    gate = _departure(ctx, script, visit, n+1, moves[visit.pop])
    site = dict(kind="arrival", actor=5020000, instance=visit.level, territory=visit.destination,
                position=list(marker["position"]), scenes=[n], clips=[n], fade=False)
    return dict(seq=visit.seq, op="arrival", block="", sites=[site], departure=gate)


def _contact(ctx, seq, target, order, witness):
    from msq_steps import _qualification, _target, _witness

    _qualification(ctx, seq)
    steps = ctx["definition"]["steps"]
    step = steps[seq]
    placement = _target(ctx, step, "npc")
    _check(placement[:3] == target and _witness(ctx, step, "npc", target[0], steps[seq+1]["seq"]) == [witness])
    site = sites.validate_site(ctx, "npc", *placement, order)
    _check(site["scenes"] == order)
    return dict(seq=seq, op="talk", sites=[site], block="")


def _prompt(ctx, script, visit, moves):
    # A decline calls CancelEventScene. Both scenes return no
    # numeric answer on success. The later gate has a separate YesNo result.
    n, question, cancel = {69988: (22, 8, "ret#8 == false"), 70286: (7, 5, "not (ret#5 == true)"),
                           70780: (6, 5, "ret#5 == false")}[ctx["id"]]
    stage = _contact(ctx, visit.seq-1, visit.gate, [n], n)
    site = _one(stage["sites"])
    ask = _one(v for v in script[n] if v["method"] == "YesNo")
    refuse = _one(v for v in script[n] if v["method"] == "CancelEventScene")
    _check(ask["id"] == question and not ask.get("condition") and refuse["condition"] == cancel
           and ask["i"] < refuse["i"] and not refuse["args"] and site["fade"] and not site["clips"])
    _reply(_one(v for v in script[n] if v["method"] == "return"), [])
    site.update(prompt="normal", move=dict(moves[visit.pop]))
    return stage


def _menu(ctx, script, n, target, number):
    from msq_steps import _PRESENTATION, _uses_result

    # Keep the entire native menu. Answers affect lines, gestures, camera
    # and music only. There is no cancellation or returned choice to await.
    stage = _contact(ctx, 3, target, [n], n)
    site = _one(stage["sites"])
    calls = script[n]
    menu = _one(v for v in calls if v["method"] == "Menu")
    _check(menu["actor"] == "quest" and not menu.get("condition") and len(menu["args"]) == number + 1
           and menu["args"] == [{"define": k} for k in menu["textKeys"]]
           and all(v["kind"] in _PRESENTATION or v is menu for v in calls)
           and not any(_uses_result(v["args"], menu["id"]) for v in calls)
           and site["fade"] and not site["clips"])
    arms = [v for v in calls if "ret#" in v.get("condition", "")]
    key = "ret#" + str(menu["id"])
    outcomes = {key+" == 1", f"not ({key} == 1)"}
    if ctx["id"] == 70903:
        # Both answers lead directly to the identical reply.
        _check(menu["id"] == 5 and number == 2 and not any(v.get("condition") for v in calls))
        outcomes = set()
    if number == 3:
        outcomes = {key+" == 1", f"not ({key} == 1) and {key} == 2", f"not ({key} == 1) and not ({key} == 2)"}
    _check({v["condition"] for v in arms} == outcomes and all(v["i"] > menu["i"] and v["kind"] in
           {"animation", "turn", "wait", "talk", "camera", "bgm"} for v in arms))
    _reply(_one(v for v in calls if v["method"] == "return"), [])
    return stage


def _voices(script, n):
    return {v["speakerKey"] for v in script[n] if v["method"] == "Talk"}


def _meeting(ctx, script, result, visit, moves):
    # The dispatch attributes 6 to an idle NPC before acceptance. The native
    # territory listener precedes the gate. The only other movie is a reward.
    _check(script[7] == script[13] == script[20] == script[28]
           and _voices(script, 7) == {"KIENKANGATEKEEPER03028"}
           and any("先去歸燕館" in v.get("text", "") for v in script[1])
           and any("在碼頭等你" in v.get("text", "") for v in script[8])
           and _voices(script, 14) == {"LYSE"})
    # First arrival is by the ToDo, not at the shared entrance. Re-entry
    # after Lyse's dock conversation uses the common gate and its own prompt.
    hint = _one(result[1]["sites"])["position"]
    _check(math.dist(hint, moves[visit.pop]["position"]) < 2 < math.dist(hint, moves[7226900]["position"]))
    result[3] = _menu(ctx, script, 14, (1026276, 7593096, 759), 2)
    final = ctx["definition"]["steps"][-1]
    gate = _one(v for v in final["interactions"] if v["actorId"] == visit.gate[0])
    _check(gate["scenes"] == [28] and not gate["completesStep"] and gate["actorDefine"] == "ACTOR5"
           and any(v.get("condition", "").endswith(" and p3 == ACTOR5") and "SEQ_FINISH and" in v["condition"]
                   and v["args"] == [True] for v in ctx["raw"]["hooks"]["IsAcceptEvent"]["steps"]))
    departure = _departure(ctx, script, visit, 28, moves[7226900])
    # The preceding greeting is by the same report NPC and calls the meeting.
    old = _one(result[-1]["sites"])
    _check(_voices(script, 21) == {"HIEN"} and any("軍事會議" in v.get("text", "") for v in script[21])
           and old["scenes"] == [22] and (old["actor"], old["instance"], old["territory"]) == (1025597, 7350474, 744))
    _reply(_one(v for v in script[21] if v["method"] == "return"), [])
    reward = _one(v for v in script[22] if v["method"] == "QuestReward")
    done = _one(v for v in script[22] if v["method"] == "QuestCompleted")
    _check(reward["id"] == 14 and not reward.get("condition") and done["condition"] == "ret#14")
    claim, empty = [v for v in script[22] if v["method"] == "return"]
    _reply(claim, [{"result": 14}, {"expr": "ret#14[1]"}])
    _reply(empty, [])
    site = sites._location(ctx, False, [21, 22])
    _check(site["clips"] == [22] and not site["fade"] and site["instance"] == old["instance"])
    result[-1] = dict(result[-1], sites=[dict(site, rewardScene=22)], departure=departure)


def _bridge(ctx, script, result, visit, moves):
    # The two identical reminders are Erenville's ambient lines on either
    # side of the permit check. They cannot be the arrival or the gate film.
    _check(script[4] == script[7] and _voices(script, 4) == {"ERENVILLE"}
           and _voices(script, 2) == {"LANDSGUARDKEEPER"}
           and any("開門" in v.get("text", "") for v in script[2])
           and "出示給了守門人" in ctx["definition"]["steps"][2]["journalText"]
           and _voices(script, 11) == {"ERENVILLE"} and _voices(script, 13) == {"RRONEEKLENDERA"})
    result[1] = _contact(ctx, 1, visit.gate, [2, 3], 2)
    first = _one(result[1]["sites"])
    _check(first["clips"] == [3] and not first["fade"])
    first["move"] = dict(moves[visit.pop])
    result[3] = _menu(ctx, script, 8, (1046948, 10434540, 1190), 3)
    result[4] = _contact(ctx, 4, (1046951, 10434556, 1190), [11, 12], 11)
    _relocate(result, script, 12, moves[10434589])


def _relocate(result, script, n, move):
    site, following = _one(result[4]["sites"]), _one(result[5]["sites"])
    _check(site["clips"] == [n] and not site["fade"] and script[n][0]["method"] == "ContinueEventBGMUntilWarp"
           and following["territory"] == move["territory"] == site["territory"]
           and math.dist(following["position"], move["position"]) < 5)
    site["move"] = move


def _observatory(ctx, script, result, moves):
    # The nearby clerk, not the preceding party in the Ocular, speaks 15.
    # Keep both optional prior-quest selectors inside the arrival film.
    _check(_voices(script, 7) == _voices(script, 10) == {"CRYSTALGATEKEEPER"}
           and _voices(script, 15) == {"MEGHADUTAEMPLOYEE"}
           and any("梅麗德酒房" in v.get("text", "") for v in script[15])
           and [ctx["raw"]["defines"][f"QST_COMP_CHK_0{i}"]["value"] for i in (1, 0)] == [69524, 69515])
    _reply(_one(v for v in script[15] if v["method"] == "return"), [])
    result[4] = _contact(ctx, 4, (1039649, 9228722, 963), [15, 16], 16)
    _relocate(result, script, 16, moves[9940078])


def _seat(ctx, script, result):
    """A seat starts the meal. Optional quests add dialogue choices, never progression."""
    from msq_steps import _PRESENTATION, _qualification, _target, _witness

    _qualification(ctx, 2)
    step, calls = ctx["definition"]["steps"][2], script[4]
    target = _target(ctx, step, "eobj")
    _check(target[:3] == (2014470, 11039686, 1185) and _witness(ctx, step, "eobj", target[0], 3) == [4]
           and all(v["kind"] in _PRESENTATION or v["method"] in ("Equip", "table.insert", "unpack", "Menu")
                   for v in calls))
    for equip, actor in zip((v for v in calls if v["method"] == "Equip"), (9, 13), strict=True):
        spawn = _one(v for v in calls if v["method"] == "CreateCharacter" and v["id"] == actor)
        _check(spawn["args"][0] == {"define": "LOC_ACTOR_01"} and equip["actor"] == f"${actor} (LOC_ACTOR_01)"
               and equip["args"] == [{"define": "EQUIP_TYPE_WEAPON"}, 0, {"define": "WEAPON_SLOT_MAIN"}])
    menu = _one(v for v in calls if v["method"] == "Menu")
    optional = [(v["condition"], v["args"][1]["define"][-3:]) for v in calls if v["method"] == "table.insert"]
    _check(menu["id"] == 271 and not menu.get("condition") and optional == [
        ("not (not p1:IsQuestCompleted(QST_KINGLA107) == true)", "003"),
        ("not (not p1:IsQuestCompleted(QST_KINGBA151) == true)", "004"),
        ("p1:IsQuestCompleted(QST_KINGRA106) == true", "005")]
        and {v["method"] for v in calls if "ret#271" in v.get("condition", "")} == {"Talk"})
    _reply(_one(v for v in calls if v["method"] == "return"), [])
    site = sites.validate_site(ctx, "eobj", *target, [4])
    _check(site["scenes"] == [4] and site["fade"] and not site["clips"])
    result[2] = dict(seq=2, op="interact", block="", sites=[site])
    # The journal sends the player to the Backroom after the palace visit.
    # No second warp or instant report is present in the local scene.
    report = _one(result[-1]["sites"])
    _check("和後室的古魯加交談" in ctx["definition"]["steps"][-1]["journalText"]
           and (report["actor"], report["instance"], report["territory"]) == (1052185, 11039884, 1207)
           and [v["method"] for v in script[8]] == ["BeginCutScene", "PlayCutScene", "EndCutScene", "return"])


def _territory_only(ctx, script, seq, param, zone, level, scene, clip):
    from msq_steps import _qualification

    _qualification(ctx, seq)
    step, raw, story = ctx["definition"]["steps"][seq], ctx["raw"], ctx["story"]
    group = _one(v for v in story["objectives"]["sequences"] if v["seq"] == seq)
    listener = _one(v for v in group["listeners"] if v["role"] != "present")
    todo = _one(v for v in story["objectives"]["todos"] if v["completesSeq"] == seq)
    row, hint = _one(step["areaRows"]), _one(todo["levelDetails"])
    hit = _one(v for v in step["interactions"] if v["actorId"] == 5020000)
    key = f"TERRITORYTYPE{param}"
    _check(step["kinds"] == ["zone-arrival"] and step["type"] == "unknown"
           and listener["id"] == _one(todo["targets"])["id"] == 5020000 and listener["uint8A"] == 15
           and listener["todoIndex"] == row["todoIndex"] == todo["index"] == _one(step["todos"])["index"]
           and todo["qty"] == 1 and hit["scenes"] == [scene] and not todo["standingBy"]
           and not story["content"]["instanceContent"] and not story["content"]["questBattles"]
           and zone == raw["defines"][key]["value"] == row["territoryId"]
           and _one(t["territoryId"] for t in story["content"]["territoryParams"] if t["instruction"] == key) == zone
           and row["levelRow"] == hint["levelId"] == level and hint["object"] == 0 and row["levelType"] == 51
           and all(row[k] == hint[k] for k in ("territoryId", "position", "levelType", "radius")))
    order = ctx["dispatch"]["e28"]["crossCheck"]["listenerOrder"]
    prior = sorted({v["sequence"] for v in order if v["sequence"] < seq})
    guard = " and ".join([f"not ({_SEQ} == SEQ_{n})" for n in prior] +
                         [f"{_SEQ} == SEQ_{seq} and p3 == BASE_ID_TERRITORY_TYPE"])
    if ctx["id"] == 70903:
        guard += " and p2 == OBJ_KIND_PC and p0:GetCurrentTerritoryType() == TERRITORYTYPE0"
    hooks = raw["hooks"]["IsAcceptEvent"]["steps"]
    _reply(_one(v for v in hooks if v.get("condition") == guard), [True], guard)
    calls = script[scene]
    _reply(_one(v for v in calls if v["method"] == "return"), [])
    if clip:
        play = _one(v for v in calls if v["method"] == "PlayCutScene")
        sites._check_clip(ctx, scene, play)
        _check(play["cutsceneIds"] == [clip] and not any(v.get("condition") for v in calls))
    site = dict(kind="arrival", actor=5020000, instance=level, territory=zone, position=list(row["position"]),
                scenes=[scene], clips=[scene] if clip else [], fade=not clip)
    return dict(seq=seq, op="arrival", sites=[site], block="")


def _residents(ctx, script, route, moves):
    from msq_collection_chain import _objective
    from msq_steps import _script

    # The dispatcher lost the first three talks. Each first visit and repeat
    # have the same speaker. Repeats recur verbatim after all three flags.
    actors = [1054547, 1054548, 1054549]
    flags = ("UI8BL", "UI8AL", "UI8BH")
    voices = ("PEPOANE", "FRIGHTNED05367", "BLACKREGULATOR05367")
    step, todo, counter = _objective(ctx, 2, actors, "talk", flags)
    stage = dict(seq=2, op="talk", sites=[], counter=counter, block="")
    for i, (target, level) in enumerate(zip(step["targetEnpc"], todo["levelDetails"], strict=True)):
        n, instance = 7 + 2*i, 11860385+i
        _check(target["enpcBaseId"] == level["object"] == actors[i] and level["levelType"] == 8
               and instance == target["levelRow"] == level["levelId"] == target["npcTable"]["instanceId"]
               and target["territoryId"] == level["territoryId"] == 1191 and target["position"] == level["position"]
               and _voices(script, n) == _voices(script, n+1) == {voices[i]}
               and script[n+1] == script[15+i] and script[n] != script[n+1])
        _script(ctx, [n])
        site = sites.validate_site(ctx, "npc", actors[i], instance, 1191, target["position"], [n])
        _check(not site["fade"] and not site["clips"])
        stage["sites"].append(dict(site, flag=flags[i]))
    result = list(route)
    result[2] = stage
    result[3] = _menu(ctx, script, 14, (1054546, 11860384, 1191), 2)
    result[4] = _territory_only(ctx, script, 4, 0, 1186, 11860531, 18, 3677)
    move = moves[11860530]
    _check(math.dist(move["position"], _one(result[-1]["sites"])["position"]) < 5)
    _one(result[3]["sites"])["move"] = move
    _check(not any(v["block"] for v in result) and not batch.unbound_content(ctx, result))
    return result


def bind_transfer(ctx, route):
    """68012 only. Separate opt-in for inline arrival with an outbound move."""
    from msq_steps import _PRESENTATION

    try:
        if type(ctx["id"]) is not int or ctx["id"] != 68012 or type(route) is not list:
            return None
        docs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
        _check(ctx["root"] == batch.ROOT and landing._digest(docs + [route]) ==
               "146fd41d0acf72ee423eac6547bc5a699e328d776f0dd7b770a6a776cdce93f0")
        script, moves = sites._script(ctx), _moves(ctx)
        result = list(route)
        # No invented door interaction. This conversation requires actual
        # entry to the reception room. Its only layout reference stages Lyse.
        result[1] = _territory_only(ctx, script, 1, 0, 639, 6938724, 8, None)
        room = script[8]
        refs = [v for v in room if {"define": "LOC_POS_LYSE_001"} in v["args"]]
        _check([v["method"] for v in refs] == ["LoadMovePosition", "CreateCharacter"]
               and refs[-1]["args"][0] == {"define": "LOC_ACTOR0"}
               and ctx["raw"]["defines"]["LOC_POS_LYSE_001"]["value"] == 6949435
               and all(v["kind"] in _PRESENTATION and v.get("actor") != "target" and {"param": 2} not in v["args"]
                       for v in room) and [v["method"] for v in room if v["kind"] == "fade"] == ["FadeIn", "FadeOut"]
               and any(v["method"] == "WalkOut" and v["actor"] == "player" for v in room)
               and any(v.get("speakerKey") == "TATARU" and "算盤" in v["text"] for v in room))
        _one(result[1]["sites"])["move"] = moves[6938534]
        result[2] = _contact(ctx, 2, (1020485, 6843924, 628), [10], 10)
        pier = _one(result[2]["sites"])
        menu = _one(v for v in script[10] if v["method"] == "Menu")
        cancel = _one(v for v in script[10] if v["method"] == "CancelEventScene")
        _check(_voices(script, 10) == {"SOROBAN"} and menu["id"] == 18 and len(menu["args"]) == 3
               and not menu.get("condition") and cancel["condition"] == "not (ret#18 == 1)"
               and not pier["fade"] and not pier["clips"] and "紅玉海" in menu["text"])
        _reply(_one(v for v in script[10] if v["method"] == "return"), [])
        pier.update(prompt="direct", move=moves[6881549])
        result[3] = _territory_only(ctx, script, 3, 1, 613, 6881550, 18, 1408)
        _check(math.dist(_one(result[3]["sites"])["position"], moves[6881549]["position"]) < 1
               and _one(result[-1]["sites"])["territory"] == 613 and not any(v["block"] for v in result)
               and not batch.unbound_content(ctx, result))
        return result
    except _ERRORS:
        return None


def bind(ctx, route):
    """Require a complete route, including the gate, film and next valid site."""
    try:
        q = ctx["id"]
        if type(q) is not int or q not in _SOURCE or type(route) is not list:
            return None
        docs = [ctx[k] for k in ("raw", "story", "definition", "dispatch")]
        _check(ctx["root"] == batch.ROOT and landing._digest(docs + [route]) == _SOURCE[q])
        script = sites._script(ctx)
        moves = _moves(ctx)
        if q == 70903:
            return _residents(ctx, script, route, moves)
        visit = _VISITS[q]
        _check(route[visit.seq] == batch.blocked(visit.seq, "objective-unknown"))
        result = list(route)
        result[visit.seq] = _arrival(ctx, script, visit, moves)
        if q == 68681:
            _meeting(ctx, script, result, visit, moves)
        elif q == 70448:
            _bridge(ctx, script, result, visit, moves)
        else:
            result[visit.seq-1] = _prompt(ctx, script, visit, moves)
            if q == 70286:
                _observatory(ctx, script, result, moves)
            if q == 70780:
                _seat(ctx, script, result)
        _check(_one(result[visit.seq+1]["sites"])["territory"] == (1207 if q == 70780 else visit.destination)
               and not any(v["block"] for v in result) and not batch.unbound_content(ctx, result))
        return result
    except _ERRORS:
        return None


def matches(ctx, stage):
    from msq_steps import make_steps

    try:
        q, seq = ctx["id"], stage["seq"]
        if type(q) is int and q in _SOURCE and type(seq) is int and 0 < seq <= 255:
            base = [sites.make_offer(ctx), *make_steps(ctx), sites.make_report(ctx)]
            result = bind(ctx, base)
            i = -1 if seq == 255 else seq
            return (result is not None and result[i] != base[i] and result[i] == stage
                    and landing._digest(result[i]) == landing._digest(stage))
    except _ERRORS:
        pass
    return False
