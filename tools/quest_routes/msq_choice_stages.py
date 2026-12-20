"""Locally cancelled MSQ questions and their witnessed continuations.

Only normal scene returns advance. No answer, movement or reward is sent on
behalf of the player. The two area searches require actual NPC interactions.
"""
import hashlib
import json
import math

from msq_sites import validate_site


# Sequence, next, actor, layout, zone, first scene, speaker, reviewed source and handler hashes.
_CASES = {
    68079: (1, 255, 1020642, 6858932, 620, 8, "STARKWOAD",
            "31540be2dec3a08fcd0388c493877b19c01c2f97cdeaf6779294b3e0628f10b9",
            "6ff7c16b4b8ee07c0a9bd0debf5e5e1b4ddec64885c06cdece4f319d7340db17"),
    68559: (1, 255, 1024731, 7178509, 628, 3, "PAWNBROKER03023",
            "8fa4da4f1663102a909c856ba59d940ce155cd7781ad6a73fbcf9a29f0669d7c",
            "c18fe34c0064cc6db67120c2c8141250e648ffe09599bb1932bc93698fdb5cf8"),
    65963: (1, 2, 1010997, 5608170, 131, 3, "LADYINWAITING00427",
            "974853760bb6c63c9c60c35b42eab90bad2475c654aaff24922a0138443fe16a",
            "d7adba0fdda6e2bc6298e8bf2f8a859440edd3037c0a8a575746110c0143f52a"),
    68817: (5, 255, 1030610, 7970130, 819, 16, "GUIDEOFTHEPENDANTS",
            "6065a899d046a237aba3742b3e212d9e05c94575a48476f89e44b0b27c9cbb59",
            "a48dc8929727552376ae101bf2bafbf96980f35fb6e50b844e1c62f771b69f57"),
    69911: (2, 3, 1038651, 8932332, 957, 6, "NIDHANA",
            "3a6605313f1acdd31a830b93a6c5f9c5f1c86b5642a7d54fc70033d5705b8377",
            "5131a9f610aca39debe53071046c78bbcc650e7889ad7d8f5f9231cd916f6373"),
}
_ERRORS = (ValueError, KeyError, TypeError, IndexError, AttributeError, OSError, OverflowError)


def _check(ok):
    if not ok:
        raise ValueError("choice evidence")


def _digest(data):
    return hashlib.sha256(json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def _evidence(ctx):
    # Freeze the reviewed listener order, guards, script constants, quest
    # placements and scene ownership including wrong and ambient NPCs.
    d, raw = ctx["dispatch"], ctx["raw"]
    return _digest([raw["defines"], raw["hooks"]["IsAcceptEvent"], d["interactions"],
                    ctx["definition"]["steps"], ctx["story"]["objectives"],
                    ctx["story"]["scriptActors"]])


def _scripts(ctx, numbers, digest):
    rows = [a for a in ctx["raw"]["scenes"] if a["scene"] in numbers]
    bodies = [a["steps"] for a in rows]
    _check([(a["scene"], a["handler"]) for a in rows] == [(n, f"OnScene{n:05d}") for n in numbers]
           and _digest(bodies) == digest)
    return bodies


def _placement(ctx, actor, layout, zone):
    npc, = (r for r in ctx["story"]["scriptActors"] if r["id"] == actor)
    point, = npc["placementCandidates"]
    _check(point["levelType"] == 8 and point["object"] == actor and point["levelId"] == layout
           and point["territoryId"] == zone)
    return point["position"]


def _search(ctx, step, actor, layout, zone):
    area = step["areaRows"][0]
    pos = _placement(ctx, actor, layout, zone)
    _check(area["territoryId"] == zone and area["levelType"] == 51
           and layout != area["levelRow"] and math.dist(pos, area["position"]) <= area["radius"])
    if ctx["id"] == 68559:
        # The ledger lists three search targets. Only ACTOR2 (UI8BL)
        # has a normal return. ACTOR6 and ACTOR7 always cancel.
        wrong = _scripts(ctx, [8, 9], "0042aef92a79fe4f73408eaa86c9ec298a2c3612469bc5f63e6357011ca5a782")
        for calls, npc, scene in zip(wrong, (1024732, 1024733), (8, 9), strict=True):
            entry, = (v for v in step["interactions"] if v["actorId"] == npc)
            cancel, = (v for v in calls if v["method"] == "CancelEventScene")
            _check(entry["scenes"] == [scene] and not cancel.get("condition"))
    return pos


def _compile(ctx, step, following, reason):
    import msq_steps as st

    q = ctx["id"]
    seq, nxt, actor, layout, zone, head, speaker, evidence, digest = _CASES[q]
    steps, dispatch = ctx["definition"]["steps"], ctx["dispatch"]
    area = q in (68079, 68559)
    _check(reason == ("special-objective" if area else "scene-choice")
           and type(following) is int and following == nxt == steps[seq+1]["seq"]
           and steps[seq] is step and step["seq"] == seq and step["type"] == "talk"
           and dispatch["questId"] == ctx["definition"]["questId"] == q
           and not dispatch.get("previousBuildDisagreements")
           and dispatch.get("override") == ("OF_BANQUET only. Offline stage order inferred." if q == 65963 else None)
           and _evidence(ctx) == evidence)
    st._qualification(ctx, seq)
    if area:
        pos = _search(ctx, step, actor, layout, zone)
    else:
        who, row, territory, pos = st._target(ctx, step, "npc")
        _check((who, row, territory) == (actor, layout, zone))
    # 68559's dispatch starts at 4, omitting the same speaker's prelude.
    # 69911's second scene is assigned to a present-only NPC by order-dp.
    indexed = st._witness(ctx, step, "npc", actor, nxt, area=area)
    _check(indexed == ([4] if q == 68559 else [3, 4] if q == 65963 else [head]))
    order = [head, head+1]
    question, tail = _scripts(ctx, order, digest)
    _check({a["speakerKey"] for a in question if a["method"] == "Talk"} == {speaker}
           and all([a["args"] for a in body if a["method"] == "return"] == [[]]
                   and body[-1]["method"] == "return" and not body[-1].get("condition")
                   for body in (question, tail)))
    site = validate_site(ctx, "npc", actor, layout, zone, pos, order)
    _check(site["clips"] == ([] if area else [head+1]) and site["fade"] is area)
    cancels = [a.get("condition") for a in question if a["method"] == "CancelEventScene"]
    if q == 68559:
        # The second scene's Menu affects dialogue only. It returns no answer.
        _check(not cancels and any(a["method"] == "Menu" for a in tail))
    else:
        prompt, = (a for a in question if a["method"] in ("Menu", "YesNo"))
        flag = f"ret#{prompt['id']}"
        if q == 68079:
            # The local script cancels 1, 3 and every other value except 2.
            _check(prompt["method"] == "Menu" and len(cancels) == 3 and cancels[0] == flag+" == 1"
                   and all("not ("+flag+" == 2)" in cond for cond in cancels[1:]))
        else:
            _check(prompt["method"] == "YesNo" and cancels in ([flag+" == false"], ["not "+flag+" == true"]))
        site["prompt"] = "normal"
    return dict(seq=seq, op="talk", sites=[site], block="")


def resolve(ctx, step, following, reason):
    try:
        if ctx["id"] in _CASES:
            return _compile(ctx, step, following, reason)
    except _ERRORS:
        pass
    return None


# Level positions and atan2(matrix[8], matrix[10]) from the matching
# QST_GaiUse615 and QST_LucKma103 planevent markers. Scene associations
# are inferred from the next objective, prompts and the reviewed ARR map.
_POPS = {
    (65963, 0): (5608625, 141, (76.353, -0.473, -169.679), 0.76443421),
    (65963, 1): (5608535, 155, (222.87, 252.333, 119.038), 3.12771155),
    (68817, 2): (7925167, 819, (70.384, 0.0, 3.602), -1.72913375),
    (68817, 4): (8011405, 819, (63.786, 1.708, 263.198), -2.81516719),
    (68817, 5): (8011414, 844, (0.039, 0.0, 9.714), 3.14159265),
}


def _move(ctx, index):
    pop, zone, pos, yaw = _POPS[ctx["id"], index]
    key = f"POPRANGE{index}"
    if ctx["id"] == 65963:
        row = ctx["dispatch"]["e27_255Relocations"][index]
        _check(row["define"] == key and row["afterScene"] == (4, 8)[index])
    else:
        row = ctx["definition"]["zone"]["popRanges"][index]
        _check(row["instruction"] == key)
    _check(row["levelRow"] == ctx["raw"]["defines"][key]["value"] == pop
           and row["territoryId"] == zone and row["position"] == list(pos))
    return dict(pop=pop, territory=zone, position=list(pos), yaw=yaw)


def _bind(ctx, stages):
    import msq_steps as st
    from msq_sites import make_report

    q = ctx["id"]
    rows = ctx["definition"]["steps"]
    n, following = _CASES[q][:2]
    _check([s["seq"] for s in stages] == [s["seq"] for s in rows] and all(not s["block"] for s in stages)
           and stages[n] == _compile(ctx, rows[n], following, "scene-choice")
           and stages[-1] == make_report(ctx))
    result = list(stages)

    def replace(i, **changes):
        site, = result[i]["sites"]
        result[i] = dict(result[i], sites=[dict(site, **changes)])

    if q == 65963:
        _scripts(ctx, [7, 8], "23c27951b54c2b2d4144ee362d9b6eb86ceed839f933ae22ebf2cf74edb3f6af")
        _check(result[2] == st._compile(ctx, rows[2], 255))
        replace(1, move=_move(ctx, 0))
        replace(2, move=_move(ctx, 1))
    elif q == 68817:
        # Scene 3 is the guard's question before the first movie. Scene
        # 16 is a separate rest prompt. Never use it to enter the Ocular.
        _scripts(ctx, [3, 4], "d2003224e39295aabdba45f92181d4eb70d6e1f09a8156451b5ca577b81b63f2")
        gate, = _scripts(ctx, [21], "6ff889970ece6f7027262460ed6be6ebdfacf3e221e847195d4b29fc7da67a17")
        guard = 1030533, 8049587, 819
        pos = _placement(ctx, *guard)
        before = validate_site(ctx, "npc", *guard, pos, [4])
        _check(result[1] == dict(seq=1, op="talk", sites=[before], block="")
               and result[-1]["sites"][0]["territory"] == 844)
        replace(1, scenes=[3, 4], prompt="normal", move=_move(ctx, 2))
        replace(5, move=_move(ctx, 4))
        question, = (v for v in gate if v["method"] == "YesNo")
        _check(gate[-2]["method"] == "return" and gate[-2]["args"] == [{"result": question["id"]}])
        departure = validate_site(ctx, "npc", *guard, pos, [21])
        result[-1] = dict(result[-1], departure=dict(departure, move=_move(ctx, 5)))
    else:
        # 69911: keep the existing item handover gate. Scene 4 (2609)
        # follows its dialogue and is not part of the later 2610–2613 set.
        _scripts(ctx, [2, 3, 4], "638b2684ce34e62d0eea317b188bbec3fd058cb276eb2861bd085637008684cf")
        _check(result[1] == st.msq_delivery.resolve(ctx, rows[1], 2)
               and [a["role"] for a in ctx["dispatch"]["unusedScenes"] if a["scene"] == 4] == ["cutscene"])
        old, = result[1]["sites"]
        _check(old["scenes"] == [2, 3] and old["eventItem"] == 2003182)
        full = validate_site(ctx, "npc", old["actor"], old["instance"], old["territory"],
                             old["position"], [2, 3, 4])
        _check(full["clips"] == [4] and not full["fade"])
        replace(1, **full)
    return result


def finish(ctx, stages):
    """Bind related legs atomically. On a refusal keep the original blocked row."""
    try:
        if ctx["id"] in (65963, 68817, 69911):
            return _bind(ctx, stages)
    except _ERRORS:
        pass
    return None
