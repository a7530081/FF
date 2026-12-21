"""Compile only witnessed linear MSQ objectives from the existing TC tables.

Each intermediate sequence is retained, even after a closed objective. The
runtime must never skip a closed step to reach a later operation or reward.
"""
import math
import re

import json
from msq_sites import _zone_file, validate_site
import msq_area_evidence
import msq_amaro_loan
import msq_arrival
import msq_delivery
import msq_grouped_flags
import msq_ishgard_passage
import msq_collection_chain
import msq_submerged_scenes
import msq_seek_contacts
import msq_verified_visits
import msq_choice_visits
import msq_split_delivery
import msq_hunt
import msq_multi
import msq_dialogue_evidence
import msq_wait_evidence
import msq_report_trade
import msq_scene_actions
import msq_single_contact
import msq_search_contact
import msq_branch_dialogue
import msq_scene_contact
import msq_landing
import msq_passage
import msq_sequence_film
import msq_prompt
import msq_choice_stages
import msq_contact_recovery
import msq_report_films
import msq_target_flags
import msq_object_evidence
import msq_room_routes
import msq_sequence_contacts
import msq_chain_contacts
import msq_chain_objects
import msq_local_minigame
import msq_object_hunt
import msq_multi_evidence
import msq_stage_landing
import msq_arrival_followups
import msq_followup_objects
import msq_wild
import msq_rescue_wait
import msq_sight
import msq_scene_routes
import msq_item_select
import msq_hunt_sequence
import msq_actor_appearance
import msq_sin_hunt
import msq_contact_hunt
import msq_repeated_hunts
import msq_last_bastion
import msq_spring_hunt
import msq_wave_search
import msq_winter_search
import msq_patrol_hunt
import msq_reviewed_contacts
import msq_reviewed_passages
import msq_courier_film
import msq_mine_contacts
import msq_dt_hunt
import msq_elpis_search
import msq_doma_search
import msq_hinterlands_entry
import msq_hw_entry
import msq_fork_hunt
import msq_white_trail_hunt
import msq_arr_station_hunts
import msq_arr_investigations
import msq_location_visits
import msq_steppe_contacts
import msq_survey_contacts
import msq_gate_contacts
import msq_waiting_contacts
import msq_transit_contacts
import msq_lamp_probe
import msq_quantity_proof
import msq_coda_contacts


# Reviewed providers reconstruct a complete route from the original stops. A
# successful route is atomic. Do not combine its pickup with another report.
# The same provider must reproduce each encounter before projecting client looks.
ENCOUNTER_BINDERS = (msq_sin_hunt, msq_contact_hunt, msq_repeated_hunts,
                     msq_last_bastion, msq_spring_hunt, msq_fork_hunt, msq_white_trail_hunt,
                     msq_arr_station_hunts)
REVIEWED_BINDERS = (
    *(module.bind for module in ENCOUNTER_BINDERS), msq_arr_investigations.bind,
    msq_location_visits.bind, msq_steppe_contacts.bind, msq_survey_contacts.bind, msq_amaro_loan.bind, msq_gate_contacts.bind,
    msq_transit_contacts.bind, msq_waiting_contacts.bind, msq_hinterlands_entry.bind, msq_hw_entry.bind, msq_reviewed_passages.bind_range,
    msq_verified_visits.say_route, msq_reviewed_contacts.say_route,
    msq_mine_contacts.bind, msq_lamp_probe.bind, msq_quantity_proof.bind, msq_coda_contacts.bind, msq_dt_hunt.bind,
    msq_wave_search.bind, msq_winter_search.bind, msq_patrol_hunt.bind,
    msq_local_minigame.bind_signal, msq_elpis_search.bind, msq_doma_search.bind,
    msq_seek_contacts.bind, msq_verified_visits.bind, msq_choice_visits.bind, msq_choice_visits.bind_transfer,
    msq_collection_chain.bind, msq_ishgard_passage.bind, msq_submerged_scenes.bind,
    msq_grouped_flags.bind, msq_split_delivery.bind, msq_item_select.bind,
    msq_hunt_sequence.bind, msq_reviewed_passages.bind, msq_reviewed_contacts.bind,
    msq_courier_film.bind,
)


def reviewed_route(ctx, original, candidate):
    for bind in REVIEWED_BINDERS:
        result = bind(ctx, original)
        if result:
            return result
    # This provider consumes the previously resolved intermediate stops.
    return msq_scene_routes.bind(ctx, candidate)


def recover_single(ctx, stages):
    """Use secondary evidence only at a single interior gap, never as a skip."""
    missing = [i for i, s in enumerate(stages) if s["block"]]
    if len(missing) != 1 or missing[0] in (0, len(stages) - 1):
        return None
    i, = missing
    reason = stages[i]["block"]
    providers = {
        "objective-unknown": (msq_arrival,),
        "content-result": (msq_arrival,),
        "special-objective": (msq_area_evidence, msq_single_contact, msq_search_contact, msq_branch_dialogue,
                              msq_choice_stages, msq_target_flags, msq_object_evidence),
        "objective-count": (msq_target_flags,),
        "objective-quantity": (msq_target_flags,),
        "scene-action": (msq_scene_actions, msq_branch_dialogue, msq_contact_recovery),
        "scene-movement": (msq_scene_actions, msq_landing),
        "scene-unbound": (msq_dialogue_evidence, msq_scene_contact),
        "scene-index": (msq_dialogue_evidence, msq_scene_contact, msq_contact_recovery),
        "scene-target-count": (msq_scene_contact,),
        "scene-gap": (msq_dialogue_evidence,),
        "scene-role": (msq_local_minigame,),
        "scene-choice": (msq_branch_dialogue, msq_choice_stages),
        "scene-branch": (msq_branch_dialogue,),
    }
    step = ctx["definition"]["steps"][i]
    following = stages[i + 1]["seq"]
    prompt = msq_prompt.resolve(ctx, stages, i)
    if prompt is not None:
        return [*stages[:i], prompt, *stages[i+1:]]
    if reason == "scene-unbound":
        film = msq_sequence_film.bind_sequence(ctx, stages, i)
        if film is not None:
            return film
    for provider in providers.get(reason, ()):
        found = provider.resolve(ctx, step, following, reason)
        if found is None:
            continue
        if found["op"] == "arrival" and stages[i - 1]["sites"][0]["territory"] == found["sites"][0]["territory"]:
            return None
        return [*stages[:i], found, *stages[i + 1:]]
    if reason == "objective-unknown":
        return msq_passage.resolve(ctx, stages, i)
    return None


class _Stop(ValueError):
    pass


def _need(ok, code):
    if not ok:
        raise _Stop(code)


def _one(rows, code):
    items = list(rows)
    _need(len(items) == 1, code)
    return items[0]


def _positive(x):
    return type(x) is int and x > 0


def _blocked(seq, reason):
    return dict(seq=seq, op="blocked", sites=[], block=reason)


# Unknown script classes are closed. Even a statement that returns [] can
# start an external task, launch a menu, affect state, warp or end a scene.
_PRESENTATION = frozenset("""
    turn animation visibility bind spawn walk_in walk_out camera wait
    event_picture gaze skip_control fade screen_image sound vfx bgm log_message
    talk system_talk talk_close position cutscene_begin cutscene cutscene_end
    return
""".split())
_STOPS = {
    "menu": "scene-choice", "yes_no": "scene-choice", "scene_end": "scene-cancel",
    "quest_progress": "scene-progress", "trade": "delivery", "yes_no_battle": "quest-battle",
    "quest_effect": "quest-effect", "sequential": "sequential", "minigame": "minigame",
    "work": "scene-work", "gimmick": "gimmick", "mount": "mount", "jmp": "scene-branch",
}
_SEQUENCES = re.compile(r"p1:GetQuestSequence\(p0:GetQuestId\(\)\) == SEQ_(\w+)")
_NEGATED = re.compile(r"not \(" + _SEQUENCES.pattern + r"\)")


def _qualification(ctx, seq):
    # Decode only an explicit test on the current sequence. A condition on
    # the final report is the responsibility of the report/host gate.
    hook = ctx["raw"].get("hooks", {}).get("IsQualified", {})
    for call in hook.get("steps", ()):
        if call.get("method") != "return" or (call.get("args") == [] or call.get("args", [None])[0] is True):
            continue
        condition = _NEGATED.sub("", call.get("condition", ""))
        tests = _SEQUENCES.findall(condition)
        if len(tests) == 1 and tests[0] in ("OFFER", "FINISH", "0", "255"):
            continue
        if len(tests) == 1 and tests[0].isdigit() and int(tests[0]) != seq:
            continue
        for arg in call.get("args", []):
            if isinstance(arg, dict) and arg.get("define") in {
                "QUALIFICATION_EQUIP", "QUALIFICATION_MOUNT", "QUALIFICATION_STATUS",
                "QUALIFICATION_GUARD", "QUALIFICATION_ITEM",
            }:
                raise _Stop(arg["define"].lower().replace("_", "-"))
        raise _Stop("qualification")


def _target(ctx, step, kind):
    seq = step["seq"]
    todo = _one((v for v in ctx["story"]["objectives"]["todos"] if v["completesSeq"] == seq),
                "objective-count")
    row = _one(step["todos"], "objective-count")
    _need(row["index"] == todo["index"] and row["qty"] == todo["qty"] == 1
          and type(row["qty"]) is int and type(todo["qty"]) is int, "objective-quantity")
    target = _one(todo["targets"], "objective-target")
    level = _one(todo["levelDetails"], "placement-count")
    actor, instance, zone = target["id"], level["levelId"], level["territoryId"]
    actor_type, level_type = ("ENpcResident", 8) if kind == "npc" else ("EObj", 45)
    _need(all(_positive(v) for v in (actor, instance, zone)) and
          target["kind"] == actor_type and target["role"] == "target" and
          todo["levels"] == [instance] and level["levelType"] == level_type and
          level["object"] == actor, "objective-position")

    if kind == "npc":
        _need(not step.get("targetEobj"), "mixed-targets")
        source = _one(step["targetEnpc"], "target-count")
        _need(source["enpcBaseId"] == actor, "npc-target")
        placement = source
    else:
        _need(not step.get("targetEnpc"), "mixed-targets")
        source = _one(step["targetEobj"], "target-count")
        _need(source["eobjId"] == actor, "object-target")
        placement = _one(source["levelRows"], "object-count")
        _need(placement["eobjObject"] == actor and placement["levelType"] == level_type, "object-target")
    _need(source.get("role", "target") == "target" and source.get("todoIndex", row["index"]) == row["index"],
          "objective-role")
    _need(placement["levelRow"] == instance and placement["territoryId"] == zone, "placement-id")
    here, there = level["position"], placement["position"]
    _need(len(here) == len(there) == 3 and all(type(v) in (int, float) for v in (*here, *there))
          and math.dist(here, there) < .01, "placement-position")
    return actor, instance, zone, here


def _listener_pin(ctx, seq, entry, source):
    """A candidate alone cannot prove an interaction.

    Reconstruct all positive actor branches for this sequence independently
    from the decoded hook. Require an exact, contiguous, unique local mapping,
    also consistent with the compiler's cross-check. No script is evaluated.
    """
    dispatch = ctx["dispatch"]
    cross = dispatch.get("e28", {}).get("crossCheck", {})
    _need(entry["confidence"] == "order-dp" and cross.get("readable") is True and
          cross.get("orderConsistent") is True and cross.get("violations") == [] and
          not any(v["sequence"] == seq for v in dispatch.get("noScene", [])), "scene-unbound")
    branches = []
    for call in ctx["raw"]["hooks"].get("IsAcceptEvent", {}).get("steps", ()):
        if call["method"] != "return" or call.get("args") != [True]:
            continue
        match = _NEGATED.sub("", call.get("condition", ""))
        if _SEQUENCES.findall(match) != [str(seq)]:
            continue
        terms = [v for v in match.split(" and ") if v and not re.fullmatch(r"not \(p3 == \w+\)", v)]
        _need(len(terms) == 2 and _SEQUENCES.fullmatch(terms[0]) and
              re.fullmatch(r"p3 == (?:ACTOR|EOBJECT)\d+", terms[1]), "scene-conditional")
        branches.append(terms[1][6:])
    ordered = sorted((a for a in dispatch["interactions"] if a["sequence"] == seq),
                     key=lambda a: a["headScene"])
    calls = [v["scene"] for a in ordered for v in a["scenes"]]
    _need(branches and len(set(branches)) == len(branches) and
          branches == [v["actor"]["define"] for v in ordered] ==
          [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq] and
          calls == list(range(calls[0], calls[-1] + 1)), "scene-unbound")
    # Do not step across an uncovered nonempty handler at a group boundary.
    used = [s["scene"] for a in dispatch["interactions"] for s in a["scenes"]]
    lo = max((v for v in used if v < calls[0]), default=-1)
    hi = min((v for v in used if v > calls[-1]), default=65536)
    for scene in ctx["raw"]["scenes"]:
        if lo < scene["scene"] < hi and scene["scene"] not in calls:
            _need(all(op["method"] == "return" and op.get("args") == [] and not op.get("condition")
                      for op in scene["steps"]), "scene-gap")
    _need(source.get("actorDefine") == entry["actor"]["define"] and source.get("pinned") is False,
          "scene-unbound")


def _objective_listeners(ctx, seq, entry, *, area=False):
    actor = entry["actor"]
    sheet = ctx["story"]["objectives"]["sequences"]
    listeners = _one((v["listeners"] for v in sheet if v["seq"] == seq), "scene-unbound")
    target = _one((v for v in ctx["story"]["objectives"]["todos"]
                   if v["completesSeq"] == seq), "scene-unbound")
    offset = sum(len(v["listeners"]) for v in sheet if v["seq"] < seq)
    _need(listeners and listeners[0]["id"] == actor["id"] and
          listeners[0]["role"] == ("area-target" if area else "target") and listeners[0]["todoIndex"] == target["index"]
          and listeners[0]["uint8A"] == 1 and actor["listenerRow"] == offset
          and all(v["role"] == "present" and v["todoIndex"] == 255 for v in listeners[1:]),
          "scene-unbound")
    source = _one((s for s in ctx["definition"]["steps"] if s["seq"] == seq), "scene-unbound")
    count = _one(source["counters"], "scene-unbound")
    _need(count["todoIndex"] == target["index"] and count["var"] == "UI8AL", "scene-unbound")
    return listeners


def _local_pin(ctx, seq, entry, source, *, area=False):
    """Prove a bounded run when ambient scenes elsewhere prevent a global fit.

    Only the first objective listener is eligible. The client sheet, decoded
    hooks and dispatch must agree on it. Both ends must have mapped neighbors,
    with no room for another nonempty handler to be part of this interaction.
    """
    raw, dispatch = ctx["raw"], ctx["dispatch"]
    cross = dispatch.get("e28", {}).get("crossCheck", {})
    actor = entry["actor"]
    _need(entry["confidence"] == "order-dp" and source.get("pinned") is False
          and source.get("actorDefine") == actor["define"]
          and cross.get("readable") is True and not cross.get("conflicts")
          and entry["alignCost"] <= 0
          and not dispatch.get("override") and not dispatch.get("previousBuildDisagreements")
          and not any(v["sequence"] == seq for v in cross["violations"])
          and cross["orderConsistent"] is (not cross["violations"]), "scene-unbound")
    listeners = _objective_listeners(ctx, seq, entry, area=area)
    offset = actor["listenerRow"]
    names = [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq]
    ids = [v["id"] for v in listeners]
    _need(len(set(names)) == len(names) == len(ids) == len(set(ids))
          and names[0] == actor["define"]
          and all(raw["defines"][name]["value"] == v["id"]
                  and raw["defines"][name]["kind"] == v["kind"]
                  for name, v in zip(names, listeners)), "scene-unbound")
    _verify_hook(raw, seq, names)

    # Only unrelated, non-progress listeners may lack an assigned handler.
    omitted = [v["actor"] for v in dispatch.get("noScene", []) if v["sequence"] == seq]
    missing = [v["define"] for v in omitted]
    group = sorted((v for v in dispatch["interactions"] if v["sequence"] == seq),
                   key=lambda v: v["headScene"])
    _need(group[0] is entry and set(missing) <= set(names[1:])
          and len(missing) == len(set(missing))
          and [v["actor"]["define"] for v in group] == [n for n in names if n not in missing]
          and all(v["id"] == ids[names.index(v["define"])] for v in omitted)
          and all(v["actor"]["id"] == ids[names.index(v["actor"]["define"])]
                  and v["actor"]["listenerRow"] == offset + names.index(v["actor"]["define"])
                  for v in group), "scene-unbound")

    order = [v["seq"] for v in ctx["definition"]["steps"]]
    left, right = order[order.index(seq) - 1], order[order.index(seq) + 1]
    calls = [v["scene"] for v in entry["scenes"]]
    start, end = calls[0], calls[-1]
    assigned = [(s["scene"], v["sequence"]) for v in dispatch["interactions"] for s in v["scenes"]]
    _need(calls == list(range(start, end + 1))
          and all(n < seq for j, n in assigned if j < start)
          and all(n >= seq for j, n in assigned if j > end), "scene-gap")
    lo = max((j for j, n in assigned if j < start), default=-1)
    hi = min((j for j, n in assigned if j > end), default=-1)
    _need([n for j, n in assigned if j == lo] == [left]
          and [n for j, n in assigned if j == hi] == [seq if len(group) > 1 else right]
          and not any(lo <= v["scene"] <= hi for v in cross["violations"]), "scene-gap")
    # Do not let two adjacent unpinned guesses corroborate a third.
    anchors = [v for v in dispatch["interactions"] if
               any(s["scene"] in (lo, hi) for s in v["scenes"])]
    _need(any(v["confidence"] in ("structure", "join", "order-exact") for v in anchors),
          "scene-gap")
    for i in range(lo, hi + 1):
        scene = _one((v for v in raw["scenes"] if v["scene"] == i), "scene-gap")
        _need(scene["handler"] == f"OnScene{i:05d}", "scene-gap")
        if i in (lo, hi) or i in calls:
            _need(any(v["method"] != "return" for v in scene["steps"]), "scene-gap")
            continue
        unused = _one((v for v in dispatch["unusedScenes"] if v["scene"] == i), "scene-gap")
        _need(unused["role"] == "empty-handler" and len(scene["steps"]) == 1
              and scene["steps"][0]["method"] == "return" and scene["steps"][0]["args"] == []
              and not scene["steps"][0].get("condition"), "scene-gap")


def _verify_hook(raw, seq, names):
    # A false branch on the objective counter prevents duplicate credit.
    # No other check on this sequence can be discarded.
    terms = []
    for op in raw["hooks"]["IsAcceptEvent"]["steps"]:
        condition = _NEGATED.sub("", op.get("condition") or "")
        if str(seq) not in _SEQUENCES.findall(condition):
            continue
        expr = [v for v in condition.split(" and ") if v]
        _need(expr and _SEQUENCES.fullmatch(expr[0]) and op["method"] == "return"
              and len(op["args"]) == 1 and type(op["args"][0]) is bool, "scene-unbound")
        terms.append((op["args"][0], expr[1:]))
    expected = [(False, ["p3 == " + names[0], "1 <= p1:GetQuestUI8AL(p0:GetQuestId())"])]
    for i, name in enumerate(names):
        expected.append((True, [f"not (p3 == {prior})" for prior in names[:i]] + ["p3 == " + name]))
    _need(terms == expected, "scene-unbound")

def _hw_order(raw):
    # The original HW sheet predates dispatch. Count only explicitly decoded
    # positive actor branches. A combat notification is not a dialogue slot.
    order = []
    for call in raw["hooks"]["IsAcceptEvent"]["steps"]:
        if call.get("method") != "return" or call.get("args") != [True]:
            continue
        expr = _NEGATED.sub("", call.get("condition") or "")
        label = _one(_SEQUENCES.findall(expr), "scene-index")
        if label == "FINISH":
            continue
        _need(label.isdigit(), "scene-index")
        terms = [t for t in expr.split(" and ") if t]
        if re.fullmatch(r"p4 == ENEMY\d+", terms[-1]):
            continue
        name = _one((t[6:] for t in terms if re.fullmatch(r"p3 == \w+", t)), "scene-index")
        if (label, name) != ("0", "ACTOR0"):
            order.append((int(label), name))
    _need(order == sorted(order, key=lambda row: row[0]) and len(order) == len(set(order)),
          "scene-index")
    return order


def _hw_speaks(raw, scene, name):
    lines = [v for v in scene["steps"] if v["kind"] == "talk" and v.get("actor") == "target"]
    return bool(lines) and all(
        v.get("speaker") == name and raw["speakers"].get(v.get("speakerKey"), {}).get("name") == name
        and v.get("speakerBasis", "").startswith(("global-consistent ", "R3 "))
        for v in lines)


def _hw_scene(ctx, step, actor):
    """Bind a named target only when the next incidental speaker confirms it.

    Older XDEF rows assign several possible scenes to a speaker, including
    ambient dialogue at other stages. The sheet and actor hook give bounds,
    not scene IDs. Select only an existing, explicitly assigned script.
    """
    raw, definition, seq = ctx["raw"], ctx["definition"], step["seq"]
    _need(ctx["lane"] == "hw-3" and step["type"] == "talk" and not step.get("standingBy")
          and seq not in definition["sceneDispatch"]["openSteps"], "scene-index")
    group = _one((v["listeners"] for v in ctx["story"]["objectives"]["sequences"]
                  if v["seq"] == seq), "scene-index")
    tid = step["todos"][0]["index"]
    _need(len(group) >= 2 and group[0]["role"] == "target" and group[0]["id"] == actor
          and group[0]["todoIndex"] == tid and group[0]["uint8A"] == 1
          and all(v["role"] == "present" and v["todoIndex"] == 255 for v in group[1:])
          and all(v["kind"] == "ENpcResident" for v in group[:2]), "scene-index")
    order = _hw_order(raw)
    names = [k for j, k in order if j == seq]
    _need(len(names) == len(group) and all(
        raw["defines"][k]["value"] == v["id"] and raw["defines"][k]["kind"] == v["kind"]
        for k, v in zip(names, group)), "scene-index")
    _verify_hook(raw, seq, names)
    first, second = group[0]["name"], group[1]["name"]
    _need(first and second and first != second and all(
        raw["defines"][k]["name"] == v["name"] for k, v in zip(names, group[:2])), "scene-index")

    by_number = {h["scene"]: h for h in raw["scenes"]}
    _need(len(by_number) == len(raw["scenes"]), "scene-index")
    def journal(method):
        return _one((n for n, h in by_number.items() for v in h["steps"]
                     if v["method"] == method), "scene-index")
    accept, report = journal("QuestAccepted"), journal("QuestReward")
    _need(accept == definition["steps"][0]["scenes"][-1]["scene"]
          and report == definition["turnIn"]["rewardScene"], "scene-index")
    window = [i for i in sorted(by_number) if accept < i < report]
    _need(len(window) >= len(order) and len(window) == report - accept - 1, "scene-index")
    lower = window[sum(j < seq for j, _ in order)]
    upper = window[-sum(j >= seq for j, _ in order)]
    candidate = _one((n for n in window if lower <= n <= upper and
                      _hw_speaks(raw, by_number[n], first)), "scene-index")
    _need(candidate in (lower, upper) and candidate + 1 < report
          and _hw_speaks(raw, by_number[candidate + 1], second), "scene-index")
    binding = _one((v for v in step["interactions"] if v["role"] == "target"), "scene-index")
    evidence = _one((v for v in binding["candidateScenes"] if v["scene"] == candidate),
                    "scene-index")
    assignment = _one((v for v in step["scenes"] if v["scene"] == candidate), "scene-index")
    _need(binding["actorId"] == assignment["actor"]["id"] == actor
          and binding["todoIndex"] == assignment["todoIndex"] == tid
          and binding["name"] == assignment["actor"]["name"] == first
          and assignment["confidence"] == "speaker-join" and assignment["role"] == "step"
          and evidence["assignedHere"] is True and evidence["match"] == "name-join"
          and evidence["textKeyNumbers"] == definition["scenes"][str(candidate)]["textKeyNumbers"]
          and not any(v["scene"] == candidate for s in definition["steps"] if s is not step
                      for v in s.get("scenes", [])), "scene-index")
    dispatch = definition["sceneDispatch"]
    _need(candidate not in dispatch["warpScenes"] and not any(
        candidate in (v["laterTextInEarlierSeq"]["scene"], v["earlierTextInLaterSeq"]["scene"])
        for v in dispatch["textOrderViolations"]) and not any(
        v["scene"] == candidate for v in definition["questBattleEntryScenes"]), "scene-index")
    return [candidate]


def _uses_result(value, index):
    if isinstance(value, dict):
        return value.get("result") == index or any(_uses_result(v, index) for v in value.values())
    return isinstance(value, list) and any(_uses_result(v, index) for v in value)


def _cosmetic_menu(ctx, calls):
    """A client-local line choice cannot supply a server action or result."""
    menu = _one((op for op in calls if op["kind"] == "menu"), "scene-choice")
    i = menu.get("id")
    _need(type(i) is int and i >= 0 and menu["method"] == "Menu"
          and menu.get("actor") == "quest" and not menu.get("condition"), "scene-choice")
    keys = menu.get("textKeys", [])
    texts = menu.get("texts", [])
    prefix = "TEXT_" + ctx["raw"]["nativeId"].upper() + "_"
    _need(len(keys) in (3, 4) and len(keys) == len(texts) == len(set(keys))
          and all(isinstance(t, str) and t.strip() for t in texts)
          and menu["args"] == [{"define": k} for k in keys]
          and all(k.startswith(prefix + ("Q" if n == 0 else "A")) for n, k in enumerate(keys)),
          "scene-choice")
    # Dialog choices stay inside this scene. Only presentation may refer to
    # the local result. Do not treat a returned choice, cancel or retry as OK.
    before = True
    used = set()
    # In this reviewed menu all three answers change only the dialogue
    # and camera. A race-specific shot on answer two has no server result.
    three = ctx["id"] == 67879 and i == 182 and len(keys) == 4
    answers = range(1, len(keys) if three else len(keys)-1)
    for op in calls:
        if op is menu:
            before = False
            continue
        condition = op.get("condition") or ""
        if "ret#" in condition:
            _need(not before and op["kind"] in {
                "animation", "camera", "turn", "wait", "talk", "visibility", "sound",
            }, "scene-choice")
            for term in re.split(" and | or ", condition):
                if term.startswith("not (") and term.endswith(")"):
                    term = term[5:-1]
                elif term.startswith("not "):
                    term = term[4:]
                if three and term == "p1:GetRace() == RACE_LALAFELL":
                    continue
                _need(term in {f"ret#{i} == {n}" for n in answers}, "scene-choice")
                used.add(int(term[-1]))
        _need(not _uses_result(op.get("args"), i),
              "scene-choice")
    _need(used == set(answers), "scene-choice")


def _witness(ctx, step, kind, actor, following, *, local=False, area=False, pin_check=None):
    seq, dispatch = step["seq"], ctx["dispatch"]
    _need(dispatch, "scene-index")
    entry = _one((v for v in dispatch["interactions"] if v["sequence"] == seq
                  and (v["actor"]["id"] == actor if area else v.get("completesStep") is True)), "scene-target-count")
    source = _one((v for v in step["interactions"] if (v["actorId"] == actor if area else v.get("completesStep") is True)),
                  "definition-target-count")
    a = entry["actor"]
    _need(a["id"] == actor == source["actorId"] and a["listenerKind"] == kind and
          a["condition"] == [0, 0] and source.get("actorDefine", a["define"]) == a["define"],
          "listener")
    definition = ctx["raw"]["defines"].get(a["define"])
    _need(definition and definition["value"] == actor and definition["kind"] ==
          ("ENpcResident" if kind == "npc" else "EObj"), "actor-define")
    _need(entry["stepType"] == step["type"] and entry["trigger"] == source["trigger"]
          and entry["trigger"] in (("talk",) if kind == "npc" else ("interact-eobj", "eobj-interact")),
          "event-trigger")
    for link in (entry, source):
        nxt = link.get("nextSequenceOnComplete", following)
        _need(nxt == following or area and nxt is None, "next-sequence")
    _need(not source.get("isAcceptConflict"), "listener-conflict")
    for binding in (entry, source):
        _need(not binding.get("handsOverItems") and not binding.get("tradeItems"), "delivery")
        _need(not binding.get("startsQuestBattle"), "quest-battle")

    scenes = [scene["scene"] for scene in entry["scenes"]]
    _need(scenes and scenes[0] == entry["headScene"] == source["headScene"]
          and scenes == source.get("scenes", scenes) and scenes == [v["scene"] for v in entry["playPlan"]]
          and entry["playPlan"] == source["playPlan"] and
          all(p.get("playAfter") == (None if i == 0 else scenes[i-1]) and
              (p.get("when") is None or i > 0 and p["when"].get("op") == "any" and
               p["when"].get("returnIndex") is None and p["when"].get("value") is None)
              for i, p in enumerate(entry["playPlan"])),
          "scene-order")
    _need(all(sum(v["scene"] == n for i in dispatch["interactions"] for v in i["scenes"]) == 1
              for n in scenes), "scene-reused")
    _need(not any(v.get("handsOverItems") or v.get("startsQuestBattle") or
                  v["role"] not in ("talk", "system-message", "cutscene", "scene")
                  for v in entry["scenes"]), "scene-role")
    _need(all(v.get("returns") == [{"cond": None, "args": "[]"}] for v in entry["scenes"]),
          "scene-reply")
    _need(source.get("confidence") == entry["confidence"], "scene-evidence")
    if source.get("pinned") is not True and entry["confidence"] not in ("join", "order-exact", "speaker-pair"):
        if pin_check is not None:
            pin_check(ctx, seq, entry, source)
        elif local:
            _local_pin(ctx, seq, entry, source, area=area)
        else:
            _listener_pin(ctx, seq, entry, source)
    return scenes


def _script(ctx, scenes, *, local=False):
    for n in scenes:
        script = _one((h for h in ctx["raw"]["scenes"] if h["scene"] == n), "scene-id")
        calls = script["steps"]
        _need(calls and script["handler"] == f"OnScene{n:05d}", "scene-handler")
        reply = _one((op for op in calls if op["method"] == "return"), "scene-reply")
        _need(reply is calls[-1] and reply["args"] == [] and not reply.get("condition"),
              "scene-reply")
        for op in calls:
            kind = op["kind"]
            if local and kind == "menu":
                _need(len(scenes) == 1, "scene-choice")
                _cosmetic_menu(ctx, calls)
                continue
            _need(kind in _PRESENTATION, _STOPS.get(kind, "scene-action"))
            _need(op["method"] not in ("LoadMovePosition", "ContinueEventBGMUntilWarp"),
                  "scene-movement")
        _need(any(v["kind"] in ("talk", "system_talk", "cutscene") for v in calls), "scene-empty")


def _resolve_site(ctx, step, following, kind, target, *, retry=None):
    actor, instance, zone, pos = target
    if retry == "scene-index":
        scenes = _hw_scene(ctx, step, actor)
        _script(ctx, scenes, local=True)
        return validate_site(ctx, kind, actor, instance, zone, pos, scenes)
    scenes = _witness(ctx, step, kind, actor, following, local=retry in ("scene-gap", "scene-unbound"))
    _script(ctx, scenes, local=retry is not None)
    if retry:
        # Do not infer travel, a reward scene or NPC identity from ordering.
        entry = _one((v for v in ctx["dispatch"]["interactions"]
                      if v["sequence"] == step["seq"] and v.get("completesStep") is True), retry)
        if retry == "scene-choice":
            _objective_listeners(ctx, step["seq"], entry)
        _need(not any(v.get("needsFadeOrZoneMove") for v in step["interactions"] if v.get("completesStep"))
              and not entry.get("needsFadeOrZoneMove")
              and not any(s.get(k) for s in entry["scenes"]
                          for k in ("offer", "accepted", "reward", "completed")), retry)
        if kind == "npc":
            name = entry["actor"]["name"]
            _need(name and all(v["speaker"] == name for s in ctx["raw"]["scenes"]
                               if s["scene"] in scenes for v in s["steps"]
                               if v.get("actor") == "target" and v["kind"] == "talk"
                               and v.get("speaker")), retry)
    return validate_site(ctx, kind, actor, instance, zone, pos, scenes)


def _search_area(ctx, step, following):
    """A map hint never authorizes range credit. Require the one scripted target and its exact layout."""
    seq, story, dispatch = step["seq"], ctx["story"], ctx["dispatch"]
    reason = "special-objective"
    npc = step["type"] == "talk"
    kind, key, sheet = ("npc", "enpcBaseId", "ENpcResident") if npc else ("eobj", "eobjId", "EObj")
    todo = _one((t for t in story["objectives"]["todos"] if t["completesSeq"] == seq), reason)
    local = _one(step["todos"], reason)
    count = _one(step["counters"], reason)
    target = _one(todo["targets"], reason)
    area = _one(step["areaRows"], reason)
    hint = _one(todo["levelDetails"], reason)
    id_, ti, zone = target["id"], todo["index"], hint["territoryId"]
    _need(_positive(id_) and local["qty"] == todo["qty"] == 1 and todo["countableNum"] == 255
          and not todo["standingBy"] and ti == local["index"] == count["todoIndex"] == area["todoIndex"]
          and count["var"] == "UI8AL" and count["max"] == 0 and area["levelType"] == hint["levelType"] == 51
          and hint["object"] == 0 and todo["levels"] == [hint["levelId"]] == [area["levelRow"]]
          and zone == area["territoryId"] and hint["radius"] == area["radius"] > 0
          and hint["position"] == area["position"] and target["kind"] == sheet
          and target["role"] == "area-target" and not step["targetEobj" if npc else "targetEnpc"], reason)
    source = _one(step["targetEnpc" if npc else "targetEobj"], reason)
    _need(source[key] == id_ and source["role"] == "area-target" and source["todoIndex"] == ti, reason)

    # The client sheet names a single progress listener. Confirm its counter guard in the
    # decoded hook. Ambient, repeated and conditional actors are ineligible.
    group = _one((v for v in story["objectives"]["sequences"] if v["seq"] == seq), reason)
    listeners = group["listeners"]
    lead = _one((v for v in listeners if v["role"] != "present"), reason)
    _need(lead is listeners[0] and lead["role"] == "area-target" and lead["id"] == id_
          and lead["todoIndex"] == ti and lead["kind"] == sheet, reason)
    cross = dispatch["e28"]["crossCheck"]
    names = [v["actorDefine"] for v in cross["listenerOrder"] if v["sequence"] == seq]
    _need(names and cross["readable"] and not any(v["sequence"] == seq for v in cross["violations"])
          and len(names) == len(set(names)) == len(listeners)
          and all(ctx["raw"]["defines"][name]["value"] == l["id"]
                  for name, l in zip(names, listeners)), reason)
    _verify_hook(ctx["raw"], seq, names)
    items = [v for v in dispatch["interactions"] if v["sequence"] == seq]
    source_it = _one((v for v in step["interactions"] if v["actorId"] == id_), reason)
    it = _one((v for v in items if v["actor"]["id"] == id_), reason)
    _need(not any(v.get("completesStep") for v in [*items, *step["interactions"]])
          and it["actor"]["define"] == source_it["actorDefine"] == names[0]
          and (source_it["pinned"] is True and it["confidence"] in ("order-exact", "join", "speaker-pair")
               or source_it["pinned"] is False and it["confidence"] == "order-dp")
          and all(v.get("nextSequenceOnComplete") in (None, following) and not v.get("needsFadeOrZoneMove")
                  for v in (source_it, it)) and
          not any(v.get(k) for v in it["scenes"] for k in ("offer","accepted","reward","completed")), reason)
    if not source_it["pinned"]:
        _listener_pin(ctx, seq, it, source_it)
    path, _ = _zone_file(ctx, zone)
    table = json.loads(path.read_bytes())
    base = "enpcBaseId" if npc else "eobjBaseId"
    row = _one((r for r in table["npcs" if npc else "eobjs"] if r[base] == id_), reason)
    pos, instance = row["position"], row["instanceId"]
    _need(table["territory"] == zone and row["layer"] == "QST_" + story["nativeId"].split("_")[0]
          and instance != hint["levelId"] and math.dist(pos, hint["position"]) <= hint["radius"], reason)
    if npc:
        placement = _one((v for v in story["scriptActors"] if v["id"] == id_), reason)
        point = _one(placement["placementCandidates"], reason)
        _need(point["levelType"] == 8 and point["object"] == id_ and point["levelId"] == instance
              and point["territoryId"] == zone and math.dist(point["position"], pos) < .01
              and source.get("levelRow") in (None, instance) and source.get("territoryId") in (None, zone)
              and (source.get("position") is None or math.dist(source["position"], pos) < .01)
              and row["spawn"]["policy"] == "quest-gated" and row["spawn"]["questIds"] == [ctx["id"]]
              and any(h["kind"] == "Quest" and h["questId"] == h["handlerId"] == ctx["id"]
                      for h in row["handlers"]), reason)
    else:
        link = _one(source["levelRows"], reason)
        _need(link["levelRow"] == hint["levelId"] and link["levelType"] == 51
              and link["eobjObject"] == 0 and link["territoryId"] == zone
              and row["evidence"]["position"] == "client-layout", reason)
    scenes = _witness(ctx, step, kind, id_, following, area=True)
    _script(ctx, scenes)
    site = validate_site(ctx, kind, id_, instance, zone, pos, scenes)
    return dict(seq=seq, op="talk" if npc else "interact", sites=[site], block="")


def _compile(ctx, step, following):
    seq, typ = step["seq"], step["type"]
    _need(ctx["id"] != 66726, "dedicated-escort")
    if (ctx["id"], seq) in {(67116, 1), (67116, 2), (67116, 3), (67119, 1), (67119, 2)}:
        raise _Stop("journey-required")
    if (ctx["id"], seq) in {(68054, 2), (70454, 2)}:
        raise _Stop("scene-movement")
    if (ctx["id"], seq) == (70413, 1):
        raise _Stop("scene-branch")
    if ctx["id"] == 65965:
        raise _Stop("oath-object")
    _qualification(ctx, seq)
    if typ == "wait-at-location":
        wait = msq_wait_evidence.resolve(ctx, step, following, typ)
        if wait is not None:
            return wait
    if typ not in ("talk", "interact-eobj"):
        raise _Stop(typ if typ in {
            "instance-entry", "kill", "wait-at-location", "deliver-item", "quest-battle",
            "investigate", "use-emote", "enter-area", "station-proof", "content-result",
            "instance-result", "quest-battle-result",
        } else "objective-unknown")
    _need(not step.get("alsoTypes") and (not step.get("kinds") or step["kinds"] == [typ]),
          "mixed-objective")
    _need(not any(step.get(k) for k in ("kills", "followAreas", "attunes", "emotes",
              "eventActionId", "actionIds", "emoteIds", "tradeItems", "questBattleId",
              "eventItem", "dutyClearCfcId", "special")), "special-objective")
    if step.get("areaRows"):
        try:
            return _search_area(ctx, step, following)
        except (ValueError, KeyError, TypeError, IndexError, OSError, AttributeError, OverflowError):
            raise _Stop("special-objective") from None
    kind, op = ("npc", "talk") if typ == "talk" else ("eobj", "interact")
    target = _target(ctx, step, kind)
    try:
        site = _resolve_site(ctx, step, following, kind, target)
    except _Stop as original:
        # A failed alternative retains the original refusal and release data.
        if str(original) not in ("scene-gap", "scene-unbound", "scene-choice", "scene-index"):
            raise
        try:
            site = _resolve_site(ctx, step, following, kind, target, retry=str(original))
        except (ValueError, TypeError, KeyError, AttributeError, OSError, IndexError, OverflowError):
            raise original from None
    return dict(seq=seq, op=op, sites=[site], block="")


def make_steps(ctx):
    """Return each intermediate objective in order, closed on missing evidence."""
    definition, data, story = ctx["definition"], ctx["dispatch"], ctx["story"]
    rows = definition["steps"]
    seqs = [row["seq"] for row in rows]
    _need(all(type(n) is int and 0 <= n <= 255 for n in seqs) and seqs == sorted(set(seqs))
          and len(seqs) >= 2 and seqs[0] == 0 and seqs[-1] == 255, "invalid-steps")
    _need(definition["questId"] == ctx["id"] == story["id"] == ctx["raw"]["questId"] and
          definition["nativeId"] == story["nativeId"] == ctx["raw"]["nativeId"] and
          (not data or (data["questId"] == ctx["id"] and data["nativeId"] == story["nativeId"])),
          "source-id")
    result = []
    for step, following in zip(rows[1:-1], seqs[2:], strict=True):
        try:
            result.append(_compile(ctx, step, following))
        except _Stop as exc:
            if str(exc) == "kill" and not any(s["block"] for s in result):
                hunt = msq_hunt.resolve(ctx, step, following)
                result.append(hunt or _blocked(step["seq"], "kill"))
                continue
            if str(exc) == "deliver-item" and not any(s["block"] for s in result):
                delivery = msq_delivery.resolve(ctx, step, following)
                result.append(delivery or _blocked(step["seq"], "deliver-item"))
                continue
            # Counted targets are independently witnessed. A later unresolved
            # objective still blocks the route at its own sequence.
            result.append(msq_multi.resolve(ctx, step, following, str(exc)) or _blocked(step["seq"], str(exc)))
        except (ValueError, TypeError, KeyError, AttributeError, OSError, IndexError, OverflowError) as exc:
            # Propagate a stable, non-sensitive validator code, never path data.
            code = str(exc) if re.fullmatch("site-[a-z-]+", str(exc)) else "objective-data"
            result.append(_blocked(step["seq"], code))
    return result
