"""Bind script continuations, scene anchors and held objectives to the supplied TC rows.

The ordinary compiler supplies the complete input plan. A changed script, target,
stage or evidence pin invalidates the whole override, never just the harder step.
"""
import json
import math

import msq_landing as landing
import msq_sites as sites


# Digest over decoded local script, story, definition, dispatch and source route.
# Each record supplies the exact stage(s) replaced; all others must be unchanged.
_RECIPES = {
    65965: ("df9ee18440247b92378d2ce0f0e7e8590b92c5b58d64d89aaf72cc3d0ace56c3",
            [(1, "interact", 2005045, 5580959, 156, (6, 7), (734,))]),
    67204: ("8d7c515c2f0b21e5b753ff535d57373c2e8cf178555e7ce7c42d7df917e80950",
            [(255, "complete", 2005465, 5854603, 402, (2, 3), (897, 898, 899))]),
    68828: ("8314501594fca47e438ae5ac52e537042ec102005138eccb5505a7a097f081d3",
            [(2, "talk", 1027873, 7810825, 815, (4, 5, 6), ())]),
    69156: ("e45c3cc25da84ba5af1c53ea2b46a597febe9f5567a6538de8609d7b0db853d4",
            [(1, "wait", 2009921, 7931508, 815, (2, 3), (2031, 2032)),
             (2, "wait", 1029777, 7931510, 815, (5, 6), ())]),
    69600: ("b109009394c66921461bb33eaff23883f402d1b77c63b6c44bc8177927eabc08",
            [(2, "talk", 1036325, 8658053, 621, (12,), ())]),
    70446: ("47d5ca907048fdf35c66922605e67d680ccaa24f3d8bd273b75de1cafd27a050",
            [(255, "complete", 1047726, 10306545, 1185, (3, 4), (3324,))]),
}
_LANDINGS = {
    # stage, label, map SHA-256, marker, layer, coordinates, rotation
    67204: (255, "a2f2", "8e10655e6436ea343057d17303e9e282758294fdad00764218dba76a34502783",
            5860307, "QST_HeaVna706", (-691.727, 225.718, 320.466), 2.11446201),
    69600: (2, "g3f3", "f1136949757431e5f39e2c610126f32163a80bbe2640d6e81d8f2701642e3942",
            8777044, "QST_LucKml101_001", (740.365, 70.0, 532.233), -0.20886983),
    70446: (0, "y6t1", "ef28ac06c884e58189a6d3a1e2f245ece0594fe2ff22349fb16f7c9149789a34",
            10306541, "QST_KinGmc114", (-83.867, 100.0, -167.87), -1.0042404),
}


def _need(test):
    if not test:
        raise ValueError("unverified contact sequence")


def _contact(ctx, seq, actor, instance, zone, scenes):
    todo, = (r for r in ctx["story"]["objectives"]["todos"] if r["completesSeq"] == seq)
    point, = todo["levelDetails"]
    _need(todo["qty"] == 1 and point["territoryId"] == zone)
    kind = "npc" if actor < 2_000_000 else "eobj"
    if point["object"]:
        _need((point["object"], point["levelId"]) == (actor, instance))
        position = point["position"]
    else:
        # Search circle. The marker is neither the target nor a teleport.
        listeners = ctx["dispatch"]["interactions"]
        listener, = (e for e in listeners if e["sequence"] == seq and e["actor"]["id"] == actor)
        _need(kind == "npc" and listener["trigger"] == "talk" and listener["headScene"] == scenes[-1])
        path, _ = sites._zone_file(ctx, zone)
        row, = (t for t in json.loads(path.read_bytes())["npcs"] if t["enpcBaseId"] == actor
                and math.dist(t["position"], point["position"]) <= point["radius"])
        _need(instance == row["instanceId"])
        position = row["position"]
    return sites.validate_site(ctx, kind, actor, instance, zone, position, list(scenes))


def _land(ctx, out, calls):
    q = ctx["id"]
    seq, bg, digest, pop, layer, pos, yaw = _LANDINGS[q]
    index = seq if seq != 255 else -1
    stage = out[index]
    site, = stage["sites"]
    zone = site["territory"]
    (key, observed), = landing.review_pops(ctx).items()
    _need(pop == key and observed["terrain"][0] == bg and observed["terrain"][-1] == digest
          and observed["pin"] == (zone, pop, layer, pos, yaw)
          and layer.startswith("QST_" + ctx["story"]["nativeId"].split("_")[0])
          and ctx["raw"]["defines"]["POPRANGE0"]["value"] == pop)
    if seq == 0:
        # A town transition between the two introduction films and the report.
        _need(stage["op"] == "accept" and site["clips"] == [2] and
              any(a["method"] == "ContinueEventBGMUntilWarp" for a in calls[2])
              and math.dist(out[-1]["sites"][0]["position"], pos) < 4)
    elif seq == 255:
        _need(stage["op"] == "complete" and site["kind"] == "eobj" and site["fade"] and
              pos[1] > site["position"][1] + 200 and any(a["method"] == "QuestCompleted" for a in calls[3]))
        # Film-only airborne marker. No ground support or scripted warp.
        # Stay at the report until an explicit mounted landing is observed.
        _need(q == 67204 and ctx["raw"]["defines"]["MOUNT0"]["value"] == 50 and
              not any("Warp" in a["method"] or "Move" in a["method"] for scene in (2, 3) for a in calls[scene]))
        return
    else:
        # LCUT_POS0 stages actors. The quest's sole POPRANGE is the playable exit.
        _need(site["fade"] and math.dist(site["position"], pos) < 3
              and math.dist(out[index+1]["sites"][0]["position"], pos) < 5
              and calls[12][0]["method"] == "LoadMovePosition"
              and calls[12][0]["args"] == [{"define": "LCUT_POS0"}])
    move = dict(territory=zone, pop=pop, position=list(pos), yaw=yaw)
    out[index] = dict(stage, sites=[dict(site, move=move)])


def _bind(ctx, route):
    q = ctx["id"]
    digest, recipe = _RECIPES[q]
    _need(landing._digest([ctx[k] for k in ("raw", "story", "definition", "dispatch")] + [route]) == digest)
    raw = ctx["raw"]
    calls = {v["scene"]: v["steps"] for v in raw["scenes"]}
    _need(len(calls) == len(raw["scenes"]))
    out = list(route)
    for seq, op, actor, instance, zone, scenes, movies in recipe:
        index = seq if seq != 255 else -1
        _need(out[index]["seq"] == seq)
        site = _contact(ctx, seq, actor, instance, zone, scenes)
        played = tuple(k for n in scenes for a in calls[n] if a["method"] == "PlayCutScene" for k in a["cutsceneIds"])
        _need(played == movies)
        if op == "complete":
            _need(ctx["story"]["target"]["id"] == actor and
                  [n for n in scenes for a in calls[n] if a["method"] == "QuestReward"] == [scenes[0]])
        if q == 65965:
            _need(site["fade"] and any(a["method"] == "PlayQuestGimmickReaction" for a in calls[6]))
        if op == "wait":
            # One blank command head followed by the actual conversation.
            _need([v["method"] for v in calls[scenes[0]]] == ["return"])
            site["eventAction"] = raw["defines"][f"EVENTACTION{seq-1}"]["value"]
            _need(site["eventAction"] == (50 if seq == 1 else 35))
        if q == 68828:
            # Item 0 exists in UI8BH before the purchase. The snipe cancels on
            # failure and the normal tail consumes it, with no NpcTrade call.
            items = raw["hooks"]["GetEventItems"]["steps"]
            _need([v["args"] for v in items] ==
                  [[{"define":"ITEM0"}, {"expr":"p1:GetQuestUI8BH(p0:GetQuestId())"}, False]] * 3 + [[]])
            _need(raw["defines"]["ITEM0"]["value"] == 2002543 and raw["defines"]["SNP0"]["value"] == 27)
            aim, = (a for a in calls[5] if a["method"] == "Snipe")
            cancel, = (a for a in calls[5] if a["method"] == "CancelEventScene")
            _need(aim["args"][0] == {"define":"SNP0"} and cancel["condition"] == "not ret#1 == SNIPE_RESULT_SUCCESS"
                  and all(not any(a["method"] == "NpcTrade" for a in v) for v in calls.values()))
            site.update(snipeScene=5, consumeItem=2002543)
        out[index] = dict(seq=seq, op=op, sites=[site], block="")
    if q in _LANDINGS:
        _land(ctx, out, calls)
    _need(all(not st["block"] for st in out))
    return out


def _festival(ctx, route):
    # The receiver and the opening question share a speaker. The parallel
    # order-only NPC assignments for 25/26 disagree with the target and text.
    _need(landing._digest([ctx[k] for k in ("raw", "story", "definition", "dispatch")] + [route]) ==
          "b58ffed30189ab1f26efac9db99d18469757b0a27fe697816eff3b588df2ad4c")
    calls = {s["scene"]: s["steps"] for s in ctx["raw"]["scenes"]}
    offer, = route[0]["sites"]
    report, = route[-1]["sites"]
    following, = route[1]["sites"]
    who, = ctx["definition"]["steps"][-1]["targetEnpc"]
    _need((who["enpcBaseId"], who["levelRow"], who["territoryId"]) ==
          (report["actor"], report["instance"], report["territory"]) == (1016590, 6185329, 397))
    for scene in (25, 27):
        _need({v["speaker"] for v in calls[scene] if v["method"] == "Talk"} == {who["name"]})
    _need([v["condition"] for v in calls[25] if v["method"] == "CancelEventScene"] == ["not ret#4 == 1"]
          and calls[25][4]["method"] == "Menu"
          and [v["cutsceneIds"] for v in calls[26] if v["method"] == "PlayCutScene"] == [[1170], [1153]]
          and [v["method"] for v in calls[27] if v["method"].startswith("Quest")] ==
          ["QuestReward", "QuestCompleted"])
    # The only player landing is at the next NPC after the introduction,
    # not the two LOC_MARKERs used for actors during the final celebration.
    (pop, r), = landing.review_pops(ctx).items()
    zone, anchor, layer, pos, yaw = r["pin"]
    _need((zone, anchor, layer) == (418, 6197372, "QST_HeaVnc110")
          and r["terrain"][-1] == "bb2f455db2dbd56e34f005df5f89d5d7642fa4ca73d6736b44c60e533f1f7783"
          and pop == anchor == ctx["raw"]["defines"]["POPRANGE0"]["value"]
          and offer["territory"] == 155 and offer["clips"] == [2] and offer["fade"]
          and following["territory"] == zone and math.dist(pos, following["position"]) < 4)
    move = dict(territory=zone, pop=pop, position=list(pos), yaw=yaw)
    out = list(route)
    out[0] = dict(route[0], sites=[dict(offer, move=move)])
    out[-1] = dict(route[-1], sites=[dict(report, scenes=[25,26,27], clips=[26],
                                           prompt="normal", rewardScene=27)])
    return out


def bind(ctx, route):
    if ctx.get("id") not in _RECIPES and ctx.get("id") != 67776:
        return None
    try:
        if ctx["id"] == 67776:
            return _festival(ctx, route)
        return _bind(ctx, route)
    except (ValueError, TypeError, KeyError, AttributeError, OSError, IndexError, OverflowError):
        return None
