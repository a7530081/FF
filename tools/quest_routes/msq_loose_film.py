"""Place missing films only inside reviewed dialogue, travel and reward sequences."""
import math

import msq_landing
from msq_area_evidence import _check, _one
from msq_single_contact import _announce
from msq_sites import _ambient, _finish_actor, _placement, make_offer, make_report, validate_site


# Native ID, unbound handler, ordered movie IDs and the original scene/hook
# transcript. The latter pins every nested condition, return and fade.
_REVIEW = {
    67171: ("HeaVna334_01635", 3, [843, 844, 845],
            "7c3834abfb7ea622428cb65c861a3ff996611a93c9cb7521b61a299c772f6a02"),
    68501: ("StmBdb104_02965", 4, [1620, 1621, 1622, 1623],
            "56ab90121e519517f35447e90b49e573412680b3ebdb083c517ebb3344108d2f"),
    68608: ("StmBdd103_03072", 9, [1695, 1696, 1697, 1698, 1699],
            "1c0784dbab0e6e2ac5025011231c3e58cb041f2db079b91abf6a1b7332550749"),
    70453: ("KinGmd106_04917", 8, [3333],
            "8d9bcddd6c1037c99fc7dc059b46c56cf695e6b2b62072da57ecd7f5c232eac1"),
}


def _review(ctx, stages):
    from msq_steps import _compile, _verify_hook

    q, raw, story, d, definition = (ctx[k] for k in ("id", "raw", "story", "dispatch", "definition"))
    native, missing, clips, digest = _REVIEW[q]
    steps = definition["steps"]
    _check(q == raw["questId"] == story["id"] == definition["questId"] == d["questId"]
           and native == raw["nativeId"] == story["nativeId"] == definition["nativeId"] == d["nativeId"]
           and not d.get("override") and not d.get("previousBuildDisagreements")
           and msq_landing._digest([raw["scenes"], raw["hooks"]]) == digest
           and all(raw["defines"][p["instruction"]]["value"] == p["value"] for p in story["questParams"])
           and not any(st["block"] for st in stages)
           and stages == [make_offer(ctx), *[_compile(ctx, st, steps[j+1]["seq"])
                          for j, st in enumerate(steps[1:-1], 1)], make_report(ctx)])
    owners = [_one(st["sites"]) for st in stages]
    _check(_finish_actor(ctx, owners[-1]["actor"]) == steps[-1]["interactions"][0]["actorDefine"])
    finish = _one(v["listeners"] for v in story["objectives"]["sequences"] if v["seq"] == 255)
    _check([row["id"] for row in finish if row["role"] == "target"] == [owners[-1]["actor"]])
    for stage, step, site in zip(stages, steps, owners, strict=True):
        link = _one(v for v in step["interactions"] if v["completesStep"])
        entry = _one(v for v in d["interactions"] if v["sequence"] == step["seq"] and v["completesStep"])
        _check(stage["seq"] == step["seq"] and link["actorId"] == site["actor"] == entry["actor"]["id"]
               and link["headScene"] == entry["headScene"] == site["scenes"][0]
               and not any(v.get("isAcceptConflict") for v in (entry, link)))
    calls = [(h["scene"], op) for h in raw["scenes"] for op in h["steps"] if op["method"] == "PlayCutScene"]
    refs = [(_one(op["args"])["define"], _one(op["cutsceneIds"])) for _, op in calls]
    _check([ident for _, ident in refs] == clips and all(
        [(v.get("instruction", v.get("define")), v["cutsceneId"]) for v in t["cutscenes"]] == refs
        for t in (story, definition)) and {n for n, _ in calls} - {n for s in owners for n in s["clips"]} == {missing})
    if q == 67171:
        return owners
    cross = d["e28"]["crossCheck"]
    order = [(v["sequence"], v["actorDefine"]) for v in cross["listenerOrder"]]
    slots = [(s["seq"], v) for s in story["objectives"]["sequences"] for v in s["listeners"]]
    _check(cross["readable"] and cross["orderConsistent"] and not cross["violations"] and not cross.get("conflicts")
           and len(order) == 1 + len(slots) and order[0] == (0, "ACTOR0"))
    absent = [(v["sequence"], v["actor"]["define"]) for v in d["noScene"]]
    _check(absent == {68501: [], 68608: [(1, "ACTOR5")], 70453: [(2, "ACTOR8")]}[q]
           and all(v["actor"]["id"] == raw["defines"][v["actor"]["define"]]["value"] for v in d["noScene"])
           and [p for p in order if p not in absent] ==
               [(v["sequence"], v["actor"]["define"]) for v in d["interactions"]])
    for (seq, name), (j, row) in zip(order[1:], slots, strict=True):
        ref = raw["defines"][name]
        _check(seq == j and ref["value"] == row["id"] and row["kind"] == ref["kind"] == "ENpcResident"
               and (ref.get("name") or "") == row["name"])
    for step in steps[1:-1]:
        seq = step["seq"]
        keys = [key for j, key in order if seq == j]
        _verify_hook(raw, seq, keys)
        _announce(raw, seq, keys)
        rows = [v for j, v in slots if j == seq]
        _check(rows[0]["role"] == "target" and rows[0]["id"] == owners[seq]["actor"]
               and rows[0]["todoIndex"] == _one(step["todos"])["index"] and _one(step["counters"])["max"] == 0
               and not any(v["role"] == "target" for v in rows[1:]))
    return owners


def _bind(ctx, stages):
    from msq_steps import _hw_speaks

    sites = _review(ctx, stages)
    q, raw, d = ctx["id"], ctx["raw"], ctx["dispatch"]
    scenes = raw["scenes"]
    result = list(stages)

    def attach(index, actor, instance, before, after, **extra):
        site = sites[index]
        _check((site["actor"], site["instance"], site["scenes"]) == (actor, instance, before))
        bound = validate_site(ctx, "npc", actor, instance, site["territory"], site["position"], after)
        result[index] = dict(stages[index], sites=[dict(bound, **extra)])

    def ambient(seq, actor, n, role="talk"):
        row = _ambient(ctx, seq, actor, n, role, "unbound-clip")
        item = _one(v for v in d["interactions"] if v["headScene"] == n)
        source = _one(v for st in ctx["definition"]["steps"] for v in st["interactions"] if v["headScene"] == n)
        _check(all(v["hasCutscene"] is (role == "cutscene") and not v.get("isAcceptConflict")
                   and not v.get("tradeItems") and not v.get("needsFadeOrZoneMove") for v in (item, source)))
        _check(row["returns"] == [{"cond": None, "args": "[]"}] and not any(
            row.get(k) for k in ("offer", "accepted", "reward", "completed")))
        if role == "cutscene":
            play = _one(v for v in scenes[n]["steps"] if v["method"] == "PlayCutScene")
            _check(row["cutscenes"] == [dict(define=_one(play["args"])["define"], id=_one(play["cutsceneIds"]))])
        return row

    if q == 67171:
        # Ysayle opens the conversation, Estinien is the bound second voice.
        # The three clips share one handler. Only the following scene may pay.
        rows = _one(ctx["story"]["objectives"]["sequences"])["listeners"]
        _check([(v["id"], v["role"]) for v in rows] == [(1013172, "target"), (1014110, "present")]
               and d["unusedScenes"] == [2, 3] and not d["unassignedBranches"]
               and [(v["scene"], v["cutscenes"]) for v in d["unusedSceneSummary"]] == [(2, []), (3, [843,844,845])]
               and [i["headScene"] for i in d["interactions"]] == [0, 4, 5]
               and raw["defines"]["LOC_ACTOR1"]["value"] == 5899672)
        point = _placement(ctx, "npc", 1014110, 5899672, 400, None)
        _check(math.dist(point, sites[-1]["position"]) < 4)
        attach(-1, 1013172, 5860836, [4], [2, 3, 4], rewardScene=4)
    elif q == 68501:
        # First Lyse runs to the protest. After the second conversation the
        # guard's old denial (11) gives way to an explicit entry prompt (12).
        ambient(1, 1024106, 4, "cutscene")
        _check(d["unusedScenes"] == [dict(scene=5, role="empty-handler"), dict(scene=11, role="talk")]
               and all(_hw_speaks(raw, scenes[n], raw["defines"]["ACTOR2"]["name"]) for n in (3, 6))
               and ambient(2, 1024112, 12)["speakers"] == ["CAMPGUARD", "Q1"])
        ask, cancel, reply = scenes[12]["steps"][-3:]
        _check(ask["method"] == "YesNo" and cancel["method"] == "CancelEventScene"
               and cancel["condition"] == f"ret#{ask['id']} == false" and reply["args"] == [])
        attach(1, 1024105, 7074635, [3], [3, 4],
               move=msq_landing.landing(ctx, 621, target=sites[2]["position"]))
        attach(-1, 1024112, 7074646, [13], [12, 13], rewardScene=13, prompt="normal",
               move=msq_landing.exit_landing(ctx, 621))
    elif q == 68608:
        # The unnamed pair has two empty handlers in BOTH groups. The
        # displaced Hien lines belong at two distinct instances of Hien.
        ambient(0, 1025099, 8)
        ambient(0, 1025100, 9, "cutscene")
        ambient(1, 1025100, 19)
        _check(d["unusedScenes"] == [dict(scene=n, role="empty-handler") for n in (6, 7, 17, 18)]
               and all(_hw_speaks(raw, scenes[n], raw["defines"]["ACTOR7"]["name"]) for n in (8, 10, 19, 24))
               and sites[-1]["instance"] == 7227008 and sites[-1]["scenes"] == [24])
        # The identical optional room re-entry prompts are on a different
        # NPC. Neither is the progress actor or the quest-layer landing.
        gates = [v for v in d["interactions"] if v["actor"]["id"] == 1024974]
        _check([(v["sequence"], v["headScene"], v["completesStep"]) for v in gates]
               == [(2, 23, False), (255, 28, False)] and scenes[23]["steps"] == scenes[28]["steps"])
        _placement(ctx, "npc", 1024974, 7226675, 759, [-10.304, 0.2, 12.91])
        attach(1, 1025104, 7235782, [10], [8, 9, 10],
               move=msq_landing.landing(ctx, 744, target=sites[2]["position"]))
        attach(2, 1024999, 7227008, [20], [19, 20])
    else:
        # Erenville introduces the argument. SHENZA speaks in both phases.
        # Two empty handlers account for the two unnamed bystanders.
        ambient(2, 1046980, 8, "cutscene")
        _check(d["unusedScenes"] == [dict(scene=n, role="empty-handler") for n in (10, 11)]
               and ambient(2, 1046977, 9)["speakers"] == ambient(255, 1046983, 14)["speakers"] == ["SHENZA"]
               and all(_hw_speaks(raw, scenes[n], raw["defines"]["ACTOR5"]["name"]) for n in (7, 13))
               and sites[-1]["instance"] == 10439792 and sites[-1]["scenes"] == [13])
        attach(2, 1046981, 10439791, [7], [7, 8], move=msq_landing.landing(ctx, 1190))
    return result


def bind_remaining(ctx, stages):
    """A partial repair must never replace the original, blocked route."""
    try:
        if ctx["id"] in _REVIEW:
            return _bind(ctx, stages)
    except (ValueError, TypeError, KeyError, AttributeError, OSError, IndexError, OverflowError):
        pass
    return None
