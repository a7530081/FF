"""Two reviewed TC routes with unassigned dialogue before both a talk and a report."""
import hashlib
import json

from msq_sites import make_offer, make_report, validate_site


# Listener heads per stage, gaps, target identities, report voice and actual movie IDs.
# The signatures pin the reviewed handlers from 2 onward, including nested conditions,
# local staging, ambient boundaries and return values. Never evaluate the decoded Lua.
_ROUTES = {
    68606: (
        [[4, 5, 6, 7, 8, 9], [11, 12, 13, 14, 15]], (2, 3, 10),
        [(1025552, 7350604, 744), (1025555, 7350618, 759)], "ALPHINAUD", {3: 1693},
        "ce275981d9c905708be74ba6462a9e15eaf0f1be3bff8bc88e6fe1109452c9b8"),
    69209: (
        [[3, 4], [5, 7], [9, 10, 11, 12, 13]], (2, 6, 8),
        [(1018433, 6641885, 156), (1032081, 8147802, 351), (1032121, 8147080, 844)],
        "MYSTERYVOICE", {6: 2185, 9: 2186},
        "2bb290dfdeaf0e1935bb508c9a107505ad1d0c50b81602e90cbef5cbd26ddc66"),
}
_WHY = "scene-gap"


def _listeners(ctx, step, heads, offset):
    from msq_steps import _need, _one, _verify_hook

    raw, d, seq = ctx["raw"], ctx["dispatch"], step["seq"]
    group = [i for i in d["interactions"] if i["sequence"] == seq]
    actors = _one((s["listeners"] for s in ctx["story"]["objectives"]["sequences"]
                   if s["seq"] == seq), _WHY)
    names = [x["actor"]["define"] for x in group]
    _need(names == [x["actorDefine"] for x in d["e28"]["crossCheck"]["listenerOrder"]
                    if x["sequence"] == seq] and len(names) == len(set(names)) == len(heads)
          and len({v["id"] for v in actors}) == len(heads), _WHY)
    if seq == 255:
        test = "p1:GetQuestSequence(p0:GetQuestId()) == SEQ_"
        finish = [f"not ({test}{s['seq']})" for s in ctx["definition"]["steps"][1:-1]] + [test+"FINISH"]
        tests = [(v["method"], v["args"], v["condition"])
                 for v in raw["hooks"]["IsAcceptEvent"]["steps"] if "SEQ_FINISH" in (v.get("condition") or "")]
        _need(tests == [("return", [True], " and ".join(
            finish + [f"not (p3 == {k})" for k in names[:i]] + [f"p3 == {name}"]))
            for i, name in enumerate(names)], _WHY)
    else:
        _verify_hook(raw, seq, names)
        count = _one(step["counters"], _WHY)
        _need((count["var"], count["max"], count["todoIndex"]) == ("UI8AL", 0, actors[0]["todoIndex"]), _WHY)
    for i, (item, src, actor, n) in enumerate(zip(group, step["interactions"], actors, heads, strict=True)):
        a = item["actor"]
        symbol = raw["defines"][names[i]]
        row = _one(item["scenes"], _WHY)
        # The gatekeeper's optional YesNo warp is indexed on the same todo.
        # It is a distinct interaction, never the progress NPC or a required scene.
        gate = ctx["id"] == 68606 and n == 9
        _need(a["id"] == actor["id"] == symbol["value"] == src["actorId"]
              and a["name"] == actor["name"] == symbol["name"] == src["actorName"]
              and src["actorDefine"] == names[i] and symbol["kind"] == actor["kind"] == "ENpcResident"
              and a["condition"] == [0, 0] and a["listenerRow"] == offset+i
              and actor["role"] == ("target" if not i else "present-indexed" if gate else "present")
              and actor["todoIndex"] == (step["todos"][0]["index"] if not i or gate else 255)
              and (i != 0 or actor["uint8A"] == 1) and (not gate or a["id"] == 1024974)
              and row["scene"] == src["headScene"] == item["headScene"] == n and src["scenes"] == [n]
              and item["playPlan"] == src["playPlan"] == [{"scene": n, "playAfter": None, "when": None}]
              and row["role"] == ("reward" if not i and seq == 255 else "talk")
              and src["sceneRoles"] == [row["role"]] and src["confidence"] == item["confidence"]
              and src["pinned"] is (item["confidence"] != "order-dp")
              and a["listenerKind"] == src["listenerKind"] == "npc"
              and item["trigger"] == src["trigger"] == "talk"
              and item["hasCutscene"] is src["hasCutscene"] is row["isCutscene"] is (ctx["id"] == 69209 and n == 9)
              and row["reward"] is row["completed"] is (not i and seq == 255)
              and not any(row.get(k) for k in ("offer", "accepted", "handsOverItems", "startsQuestBattle"))
              and item["completesStep"] is src["completesStep"] is (i == 0)
              and not any(v.get(k) for v in (item, src) for k in ("isAcceptConflict", "needsFadeOrZoneMove",
                      "handsOverItems", "tradeItems", "startsQuestBattle")), _WHY)
    return group


def _lines(ctx, n, voice, actor, *, all_target=True):
    from msq_steps import _need

    raw = ctx["raw"]
    speaker = raw["speakers"][voice]
    lines = [v for v in raw["scenes"][n]["steps"] if v["kind"] == "talk"]
    _need(lines and lines[0]["actor"] == "target" and
          (speaker.get("name") == actor["name"] if voice != "FLHAMINN" else
           speaker.get("name") is None and actor["name"] in speaker["candidates"]), _WHY)
    for op in lines:
        if not all_target and op["actor"] != "target":
            continue
        _need(op["actor"] == "target" and op["method"] == "Talk" and op["speakerKey"] == voice
              and op.get("speaker") == speaker.get("name") and op["text"].strip() and
              op["textKey"].startswith(f"TEXT_{raw['nativeId'].upper()}_{voice}_")
              and op["args"][2] == {"define": op["textKey"]}, _WHY)


def _scripts(ctx, groups, intro, voice, movies, signature):
    from msq_steps import _need, _script

    raw = ctx["raw"]
    scenes = raw["scenes"]
    data = json.dumps(scenes[2:], sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    _need(hashlib.sha256(data.encode()).hexdigest() == signature, _WHY)
    films = [(s["scene"], v) for s in scenes for v in s["steps"] if v["method"] == "PlayCutScene"]
    _need([(n, v["cutsceneIds"]) for n, v in films] == [(n, [clip]) for n, clip in movies.items()]
          and all(v["cutsceneFiles"] == [f"data/story/cutscenes/{movies[n]}.json"] for n, v in films)
          and all([(x["instruction"], x["cutsceneId"]) for x in src["cutscenes"]] ==
                  [(v["args"][0]["define"], movies[n]) for n, v in films]
                  for src in (ctx["definition"], ctx["story"])), _WHY)
    first, right = groups[0][:2]
    _need(right["confidence"] == "join", _WHY)
    _lines(ctx, intro, voice, groups[-1][0]["actor"])
    if ctx["id"] == 68606:
        _script(ctx, [2, 3, 4, 5, 10])
        for n in (2, 4):
            _lines(ctx, n, "HIEN", first["actor"], all_target=False)
        _lines(ctx, 5, "ALPHINAUD", right["actor"])
        # The other Alphinaud in the report is identifiable by the Alisaie
        # placement bound in BOTH 10 and 11, distinct from the pair in 744.
        refs = {"BIND_ACTOR_04": 7350605, "BIND_ACTOR_05": 7350606, "BIND_ACTOR_06": 7350619}
        for key, item in zip(refs, [right, groups[0][2], groups[-1][1]], strict=True):
            _need([(v["levelId"], v["territoryId"]) for a in ctx["story"]["scriptActors"]
                   if a["id"] == item["actor"]["id"] for v in a["placementCandidates"]] ==
                  [(refs[key], 759 if key == "BIND_ACTOR_06" else 744)], _WHY)
    else:
        _script(ctx, [2, 4, 5, 6, 7, 8, 12])
        _lines(ctx, 4, "TATARU", right["actor"])
        _lines(ctx, 5, "TATARU", groups[1][0]["actor"])
        # The unresolved FLHAMINN key recurs on the same NPC at 7 and 12,
        # and on its local stand-in in 3. The pinned marker only stages the
        # player and that actor for the shot. Race tests adjust the camera.
        for n, item in ((2, first), (7, groups[1][1]), (12, groups[-1][3])):
            _need(item["actor"]["id"] == first["actor"]["id"], _WHY)
            _lines(ctx, n, "FLHAMINN", item["actor"])
        refs = {"LOC_MAKER_001": 8160475, "LOC_ACTOR_FLHAMINN": 1017695}
        local = [v for v in scenes[3]["steps"] if v.get("speakerKey") == "FLHAMINN"]
        _need(len(local) == 5 and all(v["actor"] == "$5 (LOC_ACTOR_FLHAMINN)" for v in local), _WHY)
    for key, value in refs.items():
        _need(raw["defines"][key]["value"] == value and
              [v["value"] for v in ctx["story"]["questParams"] if v["instruction"] == key] == [value], _WHY)


def _route(ctx):
    from msq_steps import _need, _qualification, _target, _witness

    q, d, raw = ctx["id"], ctx["dispatch"], ctx["raw"]
    heads, (start, film, intro), identities, voice, movies, signature = _ROUTES[q]
    steps = ctx["definition"]["steps"]
    cross = d["e28"]["crossCheck"]
    seqs = [0, *range(1, len(heads)), 255]
    _need(q == d["questId"] == ctx["definition"]["questId"] == raw["questId"] and
          [v["seq"] for v in steps] == seqs and not d["noScene"] and
          cross["readable"] is cross["orderConsistent"] is True and not cross.get("conflicts")
          and not cross["violations"] and not d.get("override") and not d.get("previousBuildDisagreements")
          and d["unusedScenes"] == [{"scene": start, "role": "talk"}, {"scene": film, "role": "cutscene"},
                                     {"scene": intro, "role": "talk"}]
          and [s["scene"] for s in raw["scenes"]] == list(range(heads[-1][-1]+1)), _WHY)
    assigned = [0, 1] + [n for group in heads for n in group]
    _need([r["scene"] for it in d["interactions"] for r in it["scenes"]] == assigned
          and [p["scene"] for it in d["interactions"] for p in it["playPlan"]] == assigned
          and [p["scene"] for st in steps for it in st["interactions"] for p in it["playPlan"]] == assigned
          and all(r["scene"] in assigned for st in steps for r in st["scenes"]), _WHY)
    before = [make_offer(ctx)]
    _need(before[0]["sites"][0]["scenes"] == [0, 1], _WHY)
    after = list(before)
    groups = []
    for i, (ns, identity, st) in enumerate(zip(heads, identities, steps[1:], strict=True), 1):
        seq = st["seq"]
        _need(st["kinds"] == ["talk"] and st["type"] == ("report" if seq == 255 else "talk")
              and not any(st.get(k) for k in ("standingBy", "alsoTypes", "areaRows", "kills", "followAreas",
                  "attunes", "emotes", "eventActionId", "actionIds", "emoteIds", "tradeItems",
                  "questBattleId", "eventItem", "dutyClearCfcId", "special")), _WHY)
        group = _listeners(ctx, st, ns, sum(map(len, heads[:i-1])))
        groups.append(group)
        target = _target(ctx, st, "npc")
        _need(target[:3] == identity, _WHY)
        if seq == 255:
            report = make_report(ctx)
            site = report["sites"][0]
            _need(site == validate_site(ctx, "npc", *target, [intro+1]), _WHY)
            before.append(report)
            after.append(dict(report, sites=[dict(site, scenes=[intro, intro+1], rewardScene=intro+1)]))
            continue
        _qualification(ctx, seq)

        def pin(c, j, entry, source):
            _need(j == 1 and entry is group[0] and source is st["interactions"][0]
                  and entry["confidence"] == "order-dp" and entry["alignCost"] <= 0, _WHY)

        _need(group[0]["confidence"] == ("order-dp" if seq == 1 else "join")
              and _witness(ctx, st, "npc", target[0], seqs[i+1], pin_check=pin) == [ns[0]], _WHY)
        order = list(range(start, ns[0]+1)) if seq == 1 else [ns[0], film]
        site = validate_site(ctx, "npc", *target, order)
        stage = dict(seq=seq, op="talk", sites=[site], block="")
        after.append(stage)
        before.append(stage if seq == 1 else dict(stage, sites=[validate_site(ctx, "npc", *target, [ns[0]])]))
    _scripts(ctx, groups, intro, voice, movies, signature)
    return before, after


def resolve(ctx, step, following, reason):
    steps = ctx["definition"]["steps"]
    if reason == _WHY and steps[1] is step and steps[2]["seq"] == following:
        return _route(ctx)[0][1]
    return None


def bind_report_intro(ctx, stages):
    before, after = _route(ctx)
    return after if stages == before else None
