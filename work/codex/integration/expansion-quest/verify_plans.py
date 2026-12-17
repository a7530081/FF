from pathlib import Path
import json
import math

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
DATA = ROOT / "data"
QUESTS = DATA / "original-client" / "quests"
LANES = {67125: "hw-1", 67127: "hw-1", 67132: "hw-1", 67136: "hw-1", 67149: "hw-1",
         67178: "hw-2",
         67778: "hw-4", 67891: "hw-4", 69546: "shb-4", 69549: "shb-4", 69550: "shb-4",
         70062: "ew-3", 67122: "hw-1", 67129: "hw-1", 67121: "hw-1", 67128: "hw-1"}

def read(path):
    return json.loads(path.read_bytes())

# Explicit exceptions to the dialogue-only routes below. Each site pins a distinct
# Level placement, Lua actor and NPC handler role. Emote targets share one sequence.
SITES = {
    67122: ((1011241, 5787644, "ACTOR0", "issuer"),
            (1011903, 5789834, "ACTOR1", "involved"),
            (1011231, 5787359, "ACTOR2", "target")),
    67129: ((1012060, 5814139, "ACTOR0", "issuer+target"),
            (1013498, 5885258, "ACTOR1", "involved"),
            (1012359, 5857497, "ACTOR3", "involved"),
            (1012360, 5857501, "ACTOR4", "involved"),
            (1012060, 5814139, "ACTOR0", "issuer+target")),
}

def check_item(x, scenes, source, native, script):
    items = x["items"]
    item, = source["itemsUsed"]
    assert item["instruction"] == "ITEM0" and item["eventItemId"] == native["defines"]["ITEM0"]["value"] == 2001573
    exported, = items["eventItems"]
    assert all(exported[k] == item[k] for k in ("instruction", "eventItemId", "name"))
    counter, = x["steps"][1]["counters"]
    assert (counter["todoIndex"], counter["var"], counter["max"]) == (0, "UI8AL", 0)
    assert items["tradeScenes"] == [2]
    delivery, = items["trade"]
    assert (delivery["sequence"], delivery["actorDefine"], delivery["scenes"]) == (1, "ACTOR1", [2])
    assert delivery["items"] == [dict(define="ITEM0", eventItemId=2001573, name=item["name"])]
    assert items["eventItemVars"] == scenes["eventItemVars"]
    assert [(s["sequence"], s["items"]) for s in items["eventItemVars"]] == [
        (seq, [dict(define="ITEM0", eventItemId=2001573, var="UI8BH")]) for seq in (0, 1)]
    hooks = native["hooks"]
    event = hooks["GetEventItems"]["steps"]
    assert [s["args"] for s in event] == [[{"define":"ITEM0"}, {"expr":"p1:GetQuestUI8BH(p0:GetQuestId())"}, False]]*2 + [[]]
    seq = "p1:GetQuestSequence(p0:GetQuestId())"
    assert event[0]["condition"] == f"{seq} == SEQ_0"
    assert event[1]["condition"] == f"not ({seq} == SEQ_0) and {seq} == SEQ_1"
    info, end = hooks["getNpcTradeItemInfo"]["steps"]
    assert info["condition"] == "not (p2 == SEQ_0) and p2 == SEQ_1 and p3 == ACTOR1"
    assert info["args"] == [{"expr":"{1={1=ITEM0, 2=1, 3=false, 4=0, 5=0, 6=0, 7=0, 8=0}}[p1]"}] and not end["args"]
    trade, = (a for a in script[2] if a["method"] == "NpcTrade")
    assert trade["args"] == [{"define":"NPC_TRADE_INVENTORY_MODE_EVENT"}, None, None, 1]
    assert [a["method"] for a in script[2][-6:]] == ["getNpcTradeItemInfo","unpack","SetNpcTradeItem","NpcTrade","return","return"]
    answer = script[2][-2]
    assert answer["condition"] == f"ret#{trade['id']} == 1" and answer["args"] == [{"result":trade["id"]}]
    assert script[2][-1]["args"] == [] and not x["steps"][1]["emotes"]

def check_emote(x, scenes, source, native):
    middle = x["steps"][1]
    binding, = middle["emotes"]
    emotes = read(DATA / "original-client/e27-sys-emotes/emotes.json")["emotes"]
    assert binding["status"] == "bound" and binding["todoIndex"] == 0 and binding["emoteRows"] == [30]
    assert binding["name"] == emotes["30"]["name"] == "激勵" and emotes["30"]["unlockLink"] == 0
    assert [key for key, row in emotes.items() if row["name"] == binding["name"]] == ["30"]
    assert f'「{binding["name"]}」' in source["objectives"]["todos"][0]["text"]
    assert [t["enpcBaseId"] for t in binding["targets"]] == [t[0] for t in SITES[67129][1:-1]]
    assert not source["itemsUsed"] and not scenes["eventItemVars"]
    assert not any(x["items"][key] for key in ("eventItems","tradeScenes","trade","eventItemVars"))
    assert native["defines"]["ACTOR2"]["value"] == 1013499
    count = native["hooks"]["GetTodoArgs"]["steps"][1]
    assert count["condition"] == "p2 == 0" and count["args"] == [{"expr":"p1:GetQuestUI8AH(p0:GetQuestId())"}, 3]
    assert [(c["todoIndex"], c["var"], c["max"]) for c in middle["counters"]] == [(0, "UI8AH", 3)]

def check_dialogue(step, interactions, script, npc, actor, ordered, roles, after, trade):
    action, = (a for a in step["interactions"] if a["completesStep"])
    it, = (a for a in interactions if a["completesStep"])
    assert action["actorId"] == it["actor"]["id"] == npc and action["actorDefine"] == it["actor"]["define"] == actor
    assert action["pinned"] and not action["isAcceptConflict"] and it["stepType"] == step["type"]
    assert action["listenerKind"] == it["actor"]["listenerKind"] == ("offer" if step["seq"] == 0 else "npc")
    assert action["trigger"] == it["trigger"] == ("talk-issuer" if step["seq"] == 0 else "talk")
    assert it["actor"]["condition"] == (None if step["seq"] == 0 else [0, 0])
    assert action["nextSequenceOnComplete"] == it["nextSequenceOnComplete"] == after
    assert action["confidence"] == it["confidence"] == ("order-exact" if trade else "structure")
    assert action["scenes"] == [c["scene"] for c in it["scenes"]] == ordered
    assert action["sceneRoles"] == [c["role"] for c in it["scenes"]] == roles
    assert action["headScene"] == it["headScene"] == ordered[0]
    assert action["tradeItems"] == it["tradeItems"] == trade
    assert action["handsOverItems"] == it["handsOverItems"] == bool(trade)
    assert [c["scene"] for c in it["scenes"] if c["handsOverItems"]] == ([2] if trade else [])
    assert not any(c["isCutscene"] or c["cutscenes"] or c["startsQuestBattle"] or c["fadeOutWithoutFadeIn"] for c in it["scenes"])
    for scene in it["scenes"]:
        calls = script[scene["scene"]]
        assert [(r["cond"], json.loads(r["args"])) for r in scene["returns"]] == [
            (a.get("condition"), a["args"]) for a in calls if a["method"] == "return"]
        for flag, method in (("offer","QuestOffer"), ("accepted","QuestAccepted"),
                             ("reward","QuestReward"), ("completed","QuestCompleted")):
            assert scene[flag] == any(a["method"] == method for a in calls)
    plan = action["playPlan"]
    assert plan == it["playPlan"] and [p["scene"] for p in plan] == ordered
    assert plan[0] == dict(scene=ordered[0], playAfter=None, when=None)
    if len(ordered) == 2:
        assert plan[1]["playAfter"] == ordered[0]
        when = plan[1]["when"]
        assert (when["returnIndex"], when["op"], when["value"]) == (0, "==", 1)
        assert type(when["returnIndex"]) is type(when["value"]) is int
    return plan

def interaction_route(q, directory, x, scenes, source):
    delivery = q == 67122
    zone, previous, native_id, gil, prizes, final = (
        (397, 67121, "HeaVna107_01586", 517, [10684,10726,10768,10852,5825], 5) if delivery else
        (401, 67128, "HeaVna114_01593", 545, [10705,10747,10789,10873,5825], 13))
    native = read(DATA / "story/scenes" / f"{q}.json")
    assert directory.name == "e28-xdef-hw-1" and native["questId"] == q and native["nativeId"] == x["nativeId"] == native_id
    assert x["capabilities"] == (["hand-over"] if delivery else ["emote"])
    # The original export does not support emotes. Only this exact three-target
    # trial can supply the missing operation, without changing the global list.
    assert x["closedCapabilities"] == x["playGates"]["closedCapabilities"] == ([] if delivery else ["emote"])
    assert not any(x["playGates"][k] for k in ("territoriesNotServed","territoriesWithoutNpcTable","items"))
    req = source["requirements"]
    assert x["level"] == x["requirements"]["classJobLevel"] == 50 and x["requirements"]["previous"] == [previous]
    assert req["previousQuestJoin"] == 1 and req["previousQuests"][0]["isMsq"] and not req["classJobLevel2"]
    assert not any(req[k] for k in ("classJobCategory1","classJobRequired","grandCompany","grandCompanyRank","startClassVariant"))
    assert not any(x["requirements"][k] for k in ("startClassJobId","questLock","acceptChecks"))
    assert scenes["sequences"] == [0, 1, 255] and not scenes["readiness"]["mappedButUnconfirmed"]
    assert not scenes["questBattleIds"] and not scenes["noScene"] and not source["cutscenes"]
    assert [s["type"] for s in x["steps"]] == ["accept", "deliver-item" if delivery else "use-emote", "report"]
    rewards = source["rewards"]
    assert all(x["items"]["rewards"][k] == rewards[k] for k in ("gil","expFactor","items","optionalItems"))
    assert (rewards["gil"], rewards["expFactor"], rewards["items"]) == (gil, 400, [])
    assert [(p["itemId"], p["count"], p["hq"]) for p in rewards["optionalItems"]] == [
        (i, 5 if i == 5825 else 1, i != 5825) for i in prizes]
    assert not any(rewards[k] for k in ("currency","emote","action","generalActions","systemReward","otherReward","instanceContentUnlock","unlocks"))
    script = {a["scene"]: a["steps"] for a in native["scenes"]}
    assert len(script) == len(native["scenes"]) and set(script) == set(range(7 if delivery else 14))
    assert [a["args"] for a in script[0] if a["method"] == "return"] == [[1], [0], []]
    assert [a["method"] for a in script[0][-4:]] == ["QuestOffer","return","return","return"]
    assert [a["condition"] for a in script[0][-3:-1]] == ["ret#1","not (ret#1)"] and script[0][-4]["id"] == 1
    assert sum(a["method"] == "QuestAccepted" for a in script[1]) == 1
    assert [a["method"] for a in script[final][-4:]] == ["QuestReward","QuestCompleted","return","return"]
    assert script[final][-3]["condition"] == f"ret#{script[final][-4]['id']}"
    assert script[final][-2]["args"] == [{"result":4},{"expr":"ret#4[1]"}] and script[final][-4]["id"] == 4
    if delivery:
        check_item(x, scenes, source, native, script)
    else:
        check_emote(x, scenes, source, native)
    gates = [("ACTOR1", "AL")] if delivery else [("ACTOR1", "BL"), ("ACTOR3", "AL"), ("ACTOR4", "BH")]
    checks = native["hooks"]["IsAcceptEvent"]["steps"]
    denies = [c for c in checks if c["args"] == [False] and c.get("condition")]
    assert len(denies) == len(gates)
    for guard, (actor, var) in zip(denies, gates):
        allowed = checks[guard["i"] + 1]
        assert allowed["args"] == [True] and allowed["condition"].endswith(f" and p3 == {actor}")
        assert allowed["condition"].startswith("p1:GetQuestSequence(p0:GetQuestId()) == SEQ_1 and ")
        assert guard["condition"] == allowed["condition"] + f" and 1 <= p1:GetQuestUI8{var}(p0:GetQuestId())"
    return interaction_steps(q, zone, final, x, scenes, source, native, script)

def interaction_steps(q, zone, final, x, scenes, source, native, script):
    delivery = q == 67122
    sites = SITES[q]
    route = []
    table = read(DATA / "original-client/npcs" / f"{zone}.json")
    tasks = source["objectives"]
    assert tasks["todoCount"] == len(tasks["todos"]) == len(tasks["sequences"]) == 2
    assert all(i["sequence"] in (0, 1, 255) for i in scenes["interactions"])
    for index, step in enumerate(x["steps"]):
        seq = step["seq"]
        emote = not delivery and seq == 1
        targeted = (sites[:1], sites[1:-1], sites[-1:])[index]
        ids = [t[0] for t in targeted]
        rows = [t[1] for t in targeted]
        assert not any(step[k] for k in ("targetEobj","areaRows","kills","alsoTypes"))
        assert emote == bool(step["emotes"]) and [t["enpcBaseId"] for t in step["targetEnpc"]] == ids
        assert [t["levelRow"] for t in step["targetEnpc"]] == rows
        if seq:
            todo, listeners = tasks["todos"][index-1], tasks["sequences"][index-1]
            assert todo["index"] == index-1 and todo["completesSeq"] == listeners["seq"] == seq
            assert todo["qty"] == len(ids) and todo["levels"] == rows and not todo["standingBy"]
            assert [(t["index"], t["qty"]) for t in step["todos"]] == [(index-1, len(ids))]
            assert [(t["id"],t["kind"],t["role"]) for t in todo["targets"]] == [(n,"ENpcResident","target") for n in ids]
            assert [(t["id"],t["todoIndex"],t["uint8A"]) for t in listeners["listeners"] if t["role"] == "target"] == [
                (n,index-1,2 if emote else 1) for n in ids]
            positions = todo["levelDetails"]
        else:
            positions = [source["issuer"]["placement"]]
        assert len(positions) == len(ids)
        if seq != 1:
            book = source["issuer" if seq == 0 else "target"]
            obj = x["issuer" if seq == 0 else "receiver"]
            assert book["id"] == obj["enpcBaseId"] == ids[0] and book["placement"] == positions[0]
            assert (obj["levelRow"],obj["territoryId"],obj["position"]) == (rows[0],zone,positions[0]["position"])
        interactions = [i for i in scenes["interactions"] if i["sequence"] == seq]
        assert [(a["actorId"],a["headScene"],a["completesStep"]) for a in step["interactions"]] == [
            (a["actor"]["id"],a["headScene"],a["completesStep"]) for a in interactions]
        assert all(not a["hasCutscene"] and not a["needsFadeOrZoneMove"] and not a["startsQuestBattle"]
                   for a in step["interactions"] + interactions)
        assert sum(a["completesStep"] for a in interactions) == (0 if emote else 1)
        for other in step["interactions"] + interactions:
            if not other["completesStep"]:
                assert other["nextSequenceOnComplete"] is None and not other["handsOverItems"] and not other["tradeItems"]
        for target, pos, (npc, row, actor, role) in zip(step["targetEnpc"], positions, targeted):
            assert native["defines"][actor]["value"] == pos["object"] == npc
            assert target["territoryId"] == pos["territoryId"] == zone and pos["levelId"] == row
            assert target["role"] == ("issuer" if seq == 0 else "target")
            assert target["position"] == pos["position"] and len(pos["position"]) == 3
            placement, = (t for t in x["sceneActors"] if t["enpcBaseId"] == npc)
            assert (placement["levelRow"], placement["territoryId"], placement["position"]) == (row, zone, pos["position"])
            site, = (n for n in table["npcs"] if n["instanceId"] == row)
            assert site["enpcBaseId"] == npc and (site["levelRow"]["row"],site["levelRow"]["territory"]) == (row,zone)
            assert math.dist(site["position"], pos["position"]) < 0.001
            policy = "quest-gated" if emote else "standing"
            ref = target["npcTable"]
            assert (ref["status"], ref["territory"], ref["instanceId"]) == ("ok", zone, row)
            assert site["spawn"]["policy"] == ref["policy"] == policy
            assert site["spawn"]["questIds"] == ([q] if emote else [])
            link, = (h for h in site["handlers"] if h.get("questId") == q)
            assert (link["handlerId"],link["kind"],link["level"],link["role"]) == (q,"Quest",50,role)
            if emote:
                op, ordered, plan = "emote", [], []
            else:
                op, ordered, roles, after = {
                    0: ("accept",[0,1],["offer","accepted"],1),
                    1: ("hand-over",[2,3],["item-hand-over","talk"],255),
                    255: ("complete",[final],["reward"],None)
                }[seq]
                trade = x["items"]["trade"][0]["items"] if seq == 1 else []
                plan = check_dialogue(step, interactions, script, npc, actor, ordered, roles, after, trade)
            route.append(dict(seq=seq, op=op, npc=npc, instance=row, territory=zone, position=target["position"],
                              scenes=ordered, playPlan=plan, cutscenes=[]))
    return route

# A field kill has no NPC site. A patrol click proves neither a kill nor a
# completed quest step. Keep these trials separate from dialogue-only routes.
FIELD_NPCS = {
    67121: ((1011236, 5787491), (1011241, 5787644)),
    67128: ((1011952, 5811436), (1012060, 5814139)),
}
PATROL = (
    # Event object, placement, listener row, player scene, enemy placements
    (2005409, 5857517, 2, 5, ((5857532, 4381), (5857533, 4382))),
    (2005410, 5857520, 5, 11, ((5857535, 4380), (5857536, 4382))),
    (2005411, 5857522, 8, 17, ()),
)

def field_plan(step, scenes, native, actor, define, slot, ordered, roles, trade=()):
    seq = step["seq"]
    action, = (a for a in step["interactions"] if a["actorId"] == actor)
    entry, = (i for i in scenes["interactions"] if i["sequence"] == seq and i["actor"]["id"] == actor)
    obj = seq == 2
    kind, trigger, confidence = {
        0: ("offer","talk-issuer","structure"), 1: ("npc","talk","join"),
        2: ("eobj","interact-eobj","order-exact"), 255: ("npc","talk","structure")
    }[seq]
    assert native["defines"][define]["value"] == actor and action["actorDefine"] == entry["actor"]["define"] == define
    assert action["listenerKind"] == entry["actor"]["listenerKind"] == kind and entry["actor"]["listenerRow"] == slot
    assert entry["actor"]["condition"] == (None if seq == 0 else [0,0])
    assert action["trigger"] == entry["trigger"] == trigger and action["confidence"] == entry["confidence"] == confidence
    assert action["pinned"] and not action["isAcceptConflict"] and entry["stepType"] == step["type"]
    assert action["completesStep"] is entry["completesStep"] is (not obj)
    assert action["nextSequenceOnComplete"] == entry["nextSequenceOnComplete"] == {0:1, 1:2}.get(seq)
    assert action["scenes"] == [s["scene"] for s in entry["scenes"]] == ordered
    assert action["sceneRoles"] == [s["role"] for s in entry["scenes"]] == roles
    assert action["headScene"] == entry["headScene"] == ordered[0]
    assert action["tradeItems"] == entry["tradeItems"] == list(trade)
    assert action["handsOverItems"] is entry["handsOverItems"] is bool(trade)
    assert [s["scene"] for s in entry["scenes"] if s["handsOverItems"]] == ([5] if trade else [])
    for scene in entry["scenes"]:
        assert not any(scene[k] for k in ("isCutscene","cutscenes","startsQuestBattle","fadeOutWithoutFadeIn"))
        raw, = (s["steps"] for s in native["scenes"] if s["scene"] == scene["scene"])
        assert [(r["cond"],json.loads(r["args"])) for r in scene["returns"]] == [
            (c.get("condition"), c["args"]) for c in raw if c["method"] == "return"]
    plan = action["playPlan"]
    assert plan == entry["playPlan"] and [v["scene"] for v in plan] == ordered
    assert plan[0] == dict(scene=ordered[0], playAfter=None, when=None)
    if len(ordered) == 2:
        gate = plan[1]["when"]
        assert plan[1]["playAfter"] == ordered[0] and (gate["returnIndex"], gate["op"], gate["value"]) == (0, "==", 1)
        assert type(gate["returnIndex"]) is type(gate["value"]) is int
    return plan

def check_field_kill(x, scenes, source, native, script, spawn):
    stage = x["steps"][2]
    assert stage["kinds"] == ["kill"] and not stage["alsoTypes"] and not stage["targetEobj"]
    kill, = stage["kills"]
    assert (kill["bnpcBaseId"], kill["qty"], kill["listenerRows"], kill["todoIndex"]) == (4803, 3, [2], 1)
    assert kill["listenerConditionValues"] == [3471] and [m["bnpcNameId"] for m in kill["names"]] == [3471]
    assert kill["placement"]["levelRows"] == [] and kill["placement"]["territoryCandidates"] == [397]
    assert [(m["sheet"],m["id"]) for m in stage["todos"][0]["textMacros"]] == [("BNpcName",3471),("EventItem",2001572)]
    assert native["defines"]["ENEMY0"]["value"] == 4803 and native["defines"]["ITEM0"]["value"] == 2001572
    listener, = (l for l in source["objectives"]["sequences"][1]["listeners"] if l["role"] != "present")
    assert (listener["id"],listener["kind"],listener["role"],listener["todoIndex"],listener["uint8A"]) == (
        4803, "BNpcBase", "enemy-target", 1, 9)
    assert source["objectives"]["todos"][1]["levels"] == [5856617]
    assert source["objectives"]["todos"][1]["targets"][0]["id"] == 4803
    empty, = scenes["noScene"]
    assert (empty["sequence"], empty["actor"]["listenerKind"], empty["actor"]["id"]) == (2, "kill", 4803)
    # Type 51 is a search circle. It cannot supply a spawn instance or an NPC.
    circle, = source["objectives"]["todos"][1]["levelDetails"]
    area, = stage["areaRows"]
    assert (circle["levelId"],circle["levelType"],circle["object"],circle["territoryId"],circle["radius"]) == (5856617,51,0,397,304)
    assert (area["levelRow"],area["levelType"],area["territoryId"],area["radius"],area["position"]) == (
        5856617,51,397,304,circle["position"])
    group, = (g for g in spawn["ambient"] if g["bnpcBase"]["value"] == 4803 and g["bnpcName"]["id"]["value"] == 3471)
    assert group["count"] == len(group["points"]) == len({p["instanceId"] for p in group["points"]}) == 14
    cx, _, cz = circle["position"]
    assert all(p["instanceId"] != 5856617 and math.hypot(p["position"][0]-cx, p["position"][2]-cz) < 304
               for p in group["points"])
    item, = source["itemsUsed"]
    assert (item["instruction"], item["eventItemId"]) == ("ITEM0", 2001572)
    exported, = x["items"]["eventItems"]
    assert (exported["instruction"], exported["eventItemId"], x["items"]["tradeScenes"]) == ("ITEM0",2001572,[5])
    trade, = x["items"]["trade"]
    assert (trade["sequence"], trade["actorDefine"], trade["scenes"]) == (255, "ACTOR1", [5])
    assert trade["items"] == [dict(define="ITEM0",eventItemId=2001572,name=item["name"])]
    assert x["items"]["eventItemVars"] == scenes["eventItemVars"]
    assert [(s["sequence"], s["items"]) for s in scenes["eventItemVars"]] == [
        (seq, [dict(define="ITEM0",eventItemId=2001572,var="UI8BH")]) for seq in (2,255)]
    first, second, end = native["hooks"]["GetEventItems"]["steps"]
    assert first["args"] == second["args"] == [{"define":"ITEM0"},{"expr":"p1:GetQuestUI8BH(p0:GetQuestId())"},False]
    assert first["condition"].endswith(" == SEQ_2") and second["condition"].endswith(" == SEQ_FINISH") and not end["args"]
    info, end = native["hooks"]["getNpcTradeItemInfo"]["steps"]
    assert info["condition"] == "not (p2 == SEQ_0) and not (p2 == SEQ_1) and not (p2 == SEQ_2) and p2 == SEQ_FINISH and p3 == ACTOR1"
    assert info["args"] == [{"expr":"{1={1=ITEM0, 2=3, 3=false, 4=0, 5=0, 6=0, 7=0, 8=0}}[p1]"}] and not end["args"]
    assert [a["method"] for a in script[5][-6:]] == ["getNpcTradeItemInfo","unpack","SetNpcTradeItem","NpcTrade","return","return"]
    assert script[5][-3]["args"] == [{"define":"NPC_TRADE_INVENTORY_MODE_EVENT"},None,None,1]
    assert script[5][-2]["condition"] == "ret#10 == 1" and script[5][-3]["id"] == 10
    assert script[6][-3]["method"] == "CancelNpcTrade" and script[6][-3]["condition"] == "not (ret#12)"
    return [dict(seq=2, op="field-kill", territory=397, base=4803, nameId=3471, quantity=3, item=2001572,
                 scenes=[], playPlan=[], cutscenes=[])]

def check_patrol(x, scenes, source, native, script, table, spawn):
    stage = x["steps"][2]
    assert stage["kinds"] == ["interact-eobj","kill"] and stage["alsoTypes"] == ["interact-eobj"]
    assert not stage["areaRows"] and not source["itemsUsed"] and not scenes["eventItemVars"] and not scenes["noScene"]
    # Preserve the two unresolved joins and three unknown names on the source.
    # No other incomplete definition, placement or name mapping is accepted.
    details = x["definition"]
    assert details["complete"] is False and details["openCount"] == len(details["open"]) == 5
    assert [(e["kind"],e.get("eobjId"),e.get("bnpcBaseId")) for e in details["open"]] == [
        ("eobj-not-placed",2005410,None),("eobj-not-placed",2005411,None),
        ("kill-name-open",None,4381),("kill-name-open",None,4382),("kill-name-open",None,4380)]
    assert all(e["status"] == "unresolved" and not e["candidates"] for e in details["open"][2:])
    assert all([(r["eobjObject"],r["levelRow"],r["levelType"]) for r in e["levelRows"]] ==
               [(v[0],v[1],45) for v in PATROL] for e in details["open"][:2])
    todo = source["objectives"]["todos"][1]
    assert todo["levels"] == [v[1] for v in PATROL] and len(todo["levelDetails"]) == 3
    assert [t["eobjId"] for t in stage["targetEobj"]] == [v[0] for v in PATROL]
    actions = [i for i in scenes["interactions"] if i["sequence"] == 2]
    assert [(i["actor"]["listenerRow"],i["headScene"]) for i in actions] == list(enumerate([5,7,9,11,13,15,17,18],2))
    assert all(not a["completesStep"] and a["nextSequenceOnComplete"] is None for a in actions)
    listeners = source["objectives"]["sequences"][1]["listeners"]
    assert len(listeners) == len(actions) and [l["id"] for l in listeners] == [i["actor"]["id"] for i in actions]
    assert [l for l in listeners if l["role"] != "present"] == [
        dict(t, todoIndex=1 if t["kind"] == "EObj" else 255, uint8A=1 if t["kind"] == "EObj" else 5)
        for t in todo["targets"]]
    groups = read(ROOT / "work/codex/hw-base/encounter-routes/verified.json")["placements"]["67128"]["groups"]
    bindings = read(DATA / "story/msq/enemy-bindings.json")["quests"]["67128"]["enemies"]
    assert len(groups) == 3 and len(bindings) == 4
    assert [(k["bnpcBaseId"],k["listenerRows"]) for k in stage["kills"]] == [(4381,[3]),(4382,[4,7]),(4380,[6])]
    assert all(k["nameStatus"] == "unresolved" and not k["names"] for k in stage["kills"])
    enemies = [v for k in stage["kills"] for v in k["placement"]["levelRows"]]
    assert len(enemies) == 4
    route = []
    for index, (obj, row, slot, scene, pairs) in enumerate(PATROL):
        t = stage["targetEobj"][index]
        pos = todo["levelDetails"][index]
        assert (t["role"], t["todoIndex"], len(t["levelRows"])) == ("target",1,3)
        ref, = t["npcTable"]
        assert ref["status"] == ("ok" if index == 0 else "base-present-other-instance")
        assert ref["instanceMatch"] is (index == 0) and (ref["territory"], ref["rows"]) == (401,1)
        assert (pos["object"],pos["levelId"],pos["levelType"],pos["territoryId"]) == (obj,row,45,401)
        # All three candidates are repeated under each XDEF object. Match Object
        # AND Level row, never the first candidate or the nearest area marker.
        level, = (v for v in t["levelRows"] if v["eobjObject"] == obj)
        assert (level["levelRow"],level["levelType"],level["territoryId"],level["position"]) == (row,45,401,pos["position"])
        actual, = (v for v in table["eobjs"] if v["instanceId"] == row or v["eobjBaseId"] == obj)
        assert (actual["eobjBaseId"],actual["instanceId"],actual["layer"]) == (obj,row,"QST_HeaVna113")
        assert math.dist(actual["position"],pos["position"]) < 0.001
        group = groups[index]
        assert (group["actor"],group["instance"],group["area"],group["slot"],group["flag"]) == (obj,row,401,slot,index+1)
        assert len(group["enemies"]) == len(pairs)
        for n, (instance, base) in enumerate(pairs):
            enemy_index = 2*index+n
            target = slot+1+n
            tag = f"ENEMY{enemy_index}"
            assert native["defines"][tag]["value"] == instance
            assert group["enemies"][n][:5] == [instance,base,target,("GetQuestUI8BL","GetQuestUI8BH")[index],2]
            assert actions[target-2]["actor"]["condition"] == [3,instance] and actions[target-2]["trigger"] == "area-enter"
            assert (listeners[target-2]["id"], listeners[target-2]["layoutInstanceId"]) == (base, instance)
            enemy, = (e for e in enemies if e["levelRow"] == instance)
            assert (enemy["listenerRow"],enemy["levelObject"],enemy["levelType"],enemy["territoryId"]) == (target,base,9,401)
            match, = (r for r in spawn["separate"]["levelSheet"] if r["levelRowId"] == instance)
            bound = bindings[tag]
            assert match["bnpcBase"]["value"] == bound["bNpcBaseId"] == base
            assert bound["territory"]["id"] == 401 and bound["layoutInstanceId"] == instance and bound["levelRowType"] == 9
            assert math.dist(bound["position"],enemy["position"]) < 0.001 and math.dist(match["position"],enemy["position"]) < 0.001
            assert math.dist(pos["position"],enemy["position"]) < 23
            assert all(math.dist(v["position"],enemy["position"]) > 90 for v in todo["levelDetails"] if v != pos)
        calls = script[scene]
        assert [a["method"] for a in calls] == ["LogMessage" if pairs else "SystemTalk","return"]
        if pairs:
            assert calls[0]["args"] == [{"define":"LOG_MSG_EVENT_POP_MESSAGE"}]
            assert calls[0]["condition"] == "not p0:IsBattleNpcOwner(p1, true) == true and not (p0:IsBattleNpcTriggerOwner(p1, p2, false) == true)"
        else:
            assert calls[0]["textKey"] == "TEXT_HEAVNA113_01592_SYSTEM_000_020"
            assert any(a["args"] == [False] and a.get("condition","").endswith("p3 == EOBJECT2 and 1 <= p1:GetQuestUI8AL(p0:GetQuestId())")
                       for a in native["hooks"]["IsAcceptEvent"]["steps"])
        plan = field_plan(stage, scenes, native, obj, f"EOBJECT{index}", slot, [scene], ["other" if pairs else "system-message"])
        route.append(dict(seq=2, op="interact-eobj", eobj=obj, instance=row, territory=401, position=pos["position"],
                          scenes=[scene], playPlan=plan, cutscenes=[]))
    return route

def field_route(q, directory, x, scenes, source):
    kill = q == 67121
    zone, previous, native_id, count_var, gil, options, reward_id = (
        (397,67120,"HeaVna106_01585","UI8BH",545,[10803,10887,10929,5825],12) if kill else
        (401,67127,"HeaVna113_01592","UI8AH",658,[10824,10908,10950,5825],8))
    assert directory.name == "e28-xdef-hw-1" and x["level"] == x["requirements"]["classJobLevel"] == 50
    assert x["requirements"]["previous"] == [previous] and x["nativeId"] == native_id
    assert not any(x["requirements"][k] for k in ("startClassJobId","questLock","acceptChecks"))
    req = source["requirements"]
    assert req["previousQuestJoin"] == 1 and req["previousQuests"][0]["isMsq"]
    assert not any(req[k] for k in ("questLock","acceptChecks","classJobLevel2","classJobCategory1","classJobRequired",
                                    "grandCompany","grandCompanyRank","startClassVariant"))
    assert x["capabilities"] == (["event-enemies","hand-over"] if kill else ["eobj-interact","event-enemies"])
    assert x["closedCapabilities"] == x["playGates"]["closedCapabilities"] == (["event-enemies"] if kill else x["capabilities"])
    assert not any(x["playGates"][k] for k in ("territoriesNotServed","territoriesWithoutNpcTable","items"))
    if kill:
        assert x["definition"]["complete"] is True and not x["definition"]["open"] and x["definition"]["openCount"] == 0
    rewards = source["rewards"]
    assert all(x["items"]["rewards"][k] == rewards[k] for k in ("gil","expFactor","items","optionalItems"))
    assert (rewards["gil"],rewards["expFactor"],rewards["items"]) == (gil,400,[])
    assert [(p["itemId"],p["count"],p["hq"]) for p in rewards["optionalItems"]] == [
        (n,5 if n == 5825 else 1,n != 5825) for n in options]
    assert not any(rewards[k] for k in ("currency","emote","action","generalActions","systemReward","otherReward","instanceContentUnlock","unlocks"))
    assert scenes["readiness"]["mappedForPlay"] and not scenes["readiness"]["mappedButUnconfirmed"]
    assert not scenes["questBattleIds"] and not source["cutscenes"]
    assert [s["seq"] for s in x["steps"]] == scenes["sequences"] == [0,1,2,255]
    assert [s["type"] for s in x["steps"]] == ["accept","talk","kill","report"]
    assert not x["steps"][2]["targetEnpc"] and not any(s["emotes"] for s in x["steps"])
    tasks = source["objectives"]
    assert tasks["todoCount"] == 3 and [s["seq"] for s in tasks["sequences"]] == [1,2,255]
    assert [(t["index"], t["completesSeq"], t["qty"]) for t in tasks["todos"]] == [(0,1,1),(1,2,3),(2,255,1)]
    assert [[(t["index"],t["qty"]) for t in s["todos"]] for s in x["steps"]] == [[],[(0,1)],[(1,3)],[(2,1)]]
    assert [(c["todoIndex"],c["var"],c["max"]) for c in x["steps"][2]["counters"]] == [(1,count_var,3)]
    native = read(DATA / "story/scenes" / f"{q}.json")
    assert native["questId"] == q and native["nativeId"] == native_id
    count = native["hooks"]["GetTodoArgs"]["steps"][2]
    assert count["condition"] == "not (p2 == 0) and p2 == 1" and count["args"] == [{"expr":f"p1:GetQuest{count_var}(p0:GetQuestId())"},3]
    script = {s["scene"]: s["steps"] for s in native["scenes"]}
    assert len(script) == len(native["scenes"]) and set(script) == set(range(7 if kill else 20))
    assert script[0][-4]["method"] == "QuestOffer" and script[0][-4]["id"] == 1
    assert [(c.get("condition"),c["args"]) for c in script[0][-3:]] == [("ret#1",[1]),("not (ret#1)",[0]),(None,[])]
    assert sum(c["method"] == "QuestAccepted" for c in script[1]) == 1 and any(c["method"] == "Talk" for c in script[2])
    last = script[6 if kill else 19]
    assert [(c["method"],c.get("id"),c.get("condition")) for c in last if c["method"].startswith("Quest")] == [
        ("QuestReward",reward_id,None),("QuestCompleted",None,f"ret#{reward_id}")]
    assert last[-2]["args"] == [{"result":reward_id},{"expr":f"ret#{reward_id}[1]"}]
    table = read(DATA / "original-client/npcs" / f"{zone}.json")
    spawn = read(DATA / "original-client/e27-xter-hw/spawns" / f"{zone}.json")
    assert spawn["territory"]["territoryType"] == zone
    assert all(i["sequence"] in scenes["sequences"] for i in scenes["interactions"])
    route = []
    for step in x["steps"]:
        seq = step["seq"]
        entries = [i for i in scenes["interactions"] if i["sequence"] == seq]
        assert [(a["actorId"],a["headScene"],a["completesStep"]) for a in step["interactions"]] == [
            (i["actor"]["id"],i["headScene"],i["completesStep"]) for i in entries]
        assert sum(i["completesStep"] for i in entries) == (0 if seq == 2 else 1)
        assert not any(a["hasCutscene"] or a["startsQuestBattle"] or a["needsFadeOrZoneMove"] for a in entries + step["interactions"])
        if seq == 2:
            if kill:
                route.extend(check_field_kill(x, scenes, source, native, script, spawn))
            else:
                route.extend(check_patrol(x, scenes, source, native, script, table, spawn))
            continue
        assert not any(step[k] for k in ("targetEobj","areaRows","kills","alsoTypes"))
        npc, row = FIELD_NPCS[q][0 if seq == 0 else 1]
        target, = step["targetEnpc"]
        assert (target["enpcBaseId"],target["levelRow"],target["territoryId"]) == (npc,row,zone)
        book = source["issuer" if seq == 0 else "target"]
        pos = book["placement"]
        assert book["id"] == pos["object"] == npc and (pos["levelId"],pos["territoryId"],pos["levelType"]) == (row,zone,8)
        assert target["position"] == pos["position"] and len(pos["position"]) == 3
        if seq:
            idx = 0 if seq == 1 else 2
            assert tasks["todos"][idx]["levelDetails"] == [pos]
            link, = (t for t in tasks["sequences"][idx]["listeners"] if t["role"] == "target")
            assert (link["id"],link["kind"],link["todoIndex"],link["uint8A"]) == (npc,"ENpcResident",idx,1)
        site, = (v for v in table["npcs"] if v["instanceId"] == row)
        handler, = (h for h in site["handlers"] if h.get("questId") == q)
        assert (site["enpcBaseId"],site["levelRow"]["row"],site["levelRow"]["territory"]) == (npc,row,zone)
        assert site["spawn"]["policy"] == "standing" and math.dist(site["position"],pos["position"]) < 0.001
        assert (handler["handlerId"],handler["kind"],handler["level"],handler["role"]) == (
            q,"Quest",50,"issuer" if seq == 0 else "target")
        op, actor, slot, order, roles = {
            0: ("accept","ACTOR0",None,[0,1],["offer","accepted"]),
            1: ("talk","ACTOR1",0,[2],["talk"]),
            255: ("complete","ACTOR1",4 if kill else 10,[5,6] if kill else [19],["item-hand-over","reward"] if kill else ["reward"])
        }[seq]
        trade = x["items"]["trade"][0]["items"] if kill and seq == 255 else []
        plan = field_plan(step, scenes, native, npc, actor, slot, order, roles, trade)
        route.append(dict(seq=seq,op=op,npc=npc,instance=row,territory=zone,position=target["position"],
                          scenes=order,playPlan=plan,cutscenes=[]))
    return dict(questId=q, lane=directory.name, level=x["level"], previous=[previous],
                capabilities=x["capabilities"], optionalItems=options, steps=route)

def candidate(q, lane):
    directory = QUESTS / ("e28-xdef-" + lane)
    x = read(directory / f"{q}.json")
    scenes = read(directory / "scenes" / f"{q}.json")
    source = read(DATA / "story" / "msq" / "quests" / f"{q}.json")
    assert x["questId"] == q == source["id"] == scenes["questId"]
    assert x["nativeId"] == source["nativeId"] == scenes["nativeId"]
    assert x["level"] == source["requirements"]["classJobLevel"] == scenes["level"]
    assert x["requirements"]["previous"] == [r["id"] for r in source["requirements"]["previousQuests"]]
    assert x["requirements"]["previousJoin"] == source["requirements"]["previousQuestJoinMeaning"] == "all"
    assert x["requirements"]["categoryId"] == source["requirements"]["classJobCategory"]["id"] == 142
    if q in FIELD_NPCS:
        return field_route(q, directory, x, scenes, source)
    assert x["missing"] == [] if q == 67178 else x["definition"]["complete"]
    assert not source["requirements"]["questLock"] and not source["requirements"]["acceptChecks"]
    assert len(x["requirements"]["previous"]) == 1 and scenes["readiness"]["mappedForPlay"]
    seqs = [s["seq"] for s in x["steps"]]
    assert len(seqs)>=2 and seqs == [*range(len(seqs)-1),255] == scenes["sequences"]
    if q in SITES:
        route = interaction_route(q, directory, x, scenes, source)
        return dict(questId=q, lane=directory.name, level=x["level"], previous=x["requirements"]["previous"],
                    capabilities=x["capabilities"], optionalItems=[i["itemId"] for i in source["rewards"]["optionalItems"]],
                    steps=route)
    assert x["capabilities"] in ([], ["cutscene"]) and not x.get("closedCapabilities")
    assert [s["type"] for s in x["steps"]] == ["accept", *(["talk"]*(len(seqs)-2)), "report"]
    route = []
    for index,s in enumerate(x["steps"]):
        assert not any(s.get(key) for key in ("targetEobj","areaRows","kills","emotes","alsoTypes"))
        target, = s["targetEnpc"]
        npc = target["enpcBaseId"]
        row = target["levelRow"]
        zone = target["territoryId"]
        where = target["position"]
        table = read(DATA / "original-client" / "npcs" / f"{zone}.json")
        site, = (r for r in table["npcs"] if r["instanceId"] == row and r["enpcBaseId"] == npc)
        assert site["spawn"]["policy"] in ("standing", "quest-gated")
        assert site["levelRow"]["row"] == row and site["levelRow"]["territory"] == zone
        assert site["spawn"]["policy"]=="standing" or q in site["spawn"]["questIds"]
        link, = (h for h in site["handlers"] if h.get("questId")==q)
        assert link["handlerId"] == q and link["kind"] == "Quest" and link["level"] == x["level"]
        assert link["role"] in {"accept":("issuer","issuer+target"),"talk":("involved","target"),
                                "report":("target","issuer+target")}[s["type"]]
        assert math.dist(site["position"], where) < 0.02
        action, = (i for i in s["interactions"] if i["completesStep"])
        assert action["actorId"] == npc and action.get("pinned", q == 67178)
        check, = (i for i in scenes["interactions"] if i["sequence"] == s["seq"] and i["actor"]["id"] == npc)
        assert not action.get("isAcceptConflict") and not action["tradeItems"] and not action["startsQuestBattle"]
        assert check["stepType"] == s["type"] and check["completesStep"]
        assert check["playPlan"] == action["playPlan"]
        assert not check["needsFadeOrZoneMove"] or (q,s["seq"])==(70062,0)
        if check["confidence"]=="order-dp":
            assert action.get("isAcceptPin") and action["isAcceptPin"]["scenes"]==action["scenes"]
        # 67178 has just offer and report. Its source omits the next sequence on both sides.
        expected = seqs[index+1] if index+1 < len(seqs) and q!=67178 else None
        assert action.get("nextSequenceOnComplete")==check.get("nextSequenceOnComplete")==expected
        plan = action["playPlan"]
        ordered = [p["scene"] for p in plan]
        assert ordered == [p["scene"] for p in check["scenes"]]
        if q==67149:
            assert zone==398 and x["requirements"]["previous"]==[67148]
            assert x["level"]==52 and link["role"]=={"accept":"issuer","talk":"involved","report":"target"}[s["type"]]
            assert ordered=={0:[0,1],1:[4],255:[8]}[s["seq"]]
            native=read(DATA / "story/scenes/67149.json")
            assert native["questId"]==q and native["nativeId"]==x["nativeId"]
            assert native["defines"][check["actor"]["define"]]["value"]==npc
            assert check["actor"]["listenerKind"]==("offer" if index==0 else "npc")
            assert all(sum(a["scene"]==n for a in native["scenes"])==1 for n in ordered)
            prizes=source["rewards"]
            assert prizes["expFactor"]==400 and prizes["gil"]==473 and not prizes["items"]
            assert [p["itemId"] for p in prizes["optionalItems"]]==[10983,11007,11031,11055,11079]
            assert all(p["hq"] and p["count"]==1 for p in prizes["optionalItems"])
        if (q,s["seq"])==(67778,2):
            clip, = check["scenes"]
            assert ordered==[4] and clip["role"]=="cutscene" and clip["isCutscene"]
            assert [i["id"] for i in clip["cutscenes"]]==[1171,1172]
            assert [i["cutsceneId"] for i in source["cutscenes"]]==[1171,1172]
            native=read(DATA / "story/scenes/67778.json")
            assert native["questId"]==q and native["nativeId"]==x["nativeId"]
            scene,=(z for z in native["scenes"] if z["scene"]==4)
            assert [m["method"] for m in scene["steps"]]==[
                "BeginCutScene","PlayCutScene","PlayBGM","PlayCutScene","EndCutScene","Skip","return"]
            assert [m["cutsceneIds"] for m in scene["steps"] if m["method"]=="PlayCutScene"]==[[1171],[1172]]
            assert scene["steps"][-1]["args"]==[] and clip["returns"]==[{"cond":None,"args":"[]"}]
        else:
            assert check["scenes"][-1]["role"] == {"accept":"accepted", "talk":"talk", "report":"reward"}[s["type"]]
        route.append(dict(seq=s["seq"], op="complete" if s["type"] == "report" else s["type"],
                          npc=npc, instance=row, territory=zone, position=where, scenes=ordered, playPlan=plan,
                          cutscenes=[p["scene"] for p in check["scenes"] if p["isCutscene"]]))
    return dict(questId=q, lane=directory.name, level=x["level"], previous=x["requirements"]["previous"],
                capabilities=x["capabilities"], optionalItems=[i["itemId"] for i in source["rewards"]["optionalItems"]],
                steps=route)

def render():
    result = dict(schema=1, quests=[candidate(q, lane) for q, lane in LANES.items()])
    return json.dumps(result, indent=2, ensure_ascii=False) + "\n"

def check_refusals():
    """Only for the explicit offline check. Change one value per freshly read table in memory."""
    from unittest.mock import patch

    lane = QUESTS / "e28-xdef-hw-1"
    trials = 0

    def reject(q, table, path, value):
        nonlocal trials
        zone = 397 if q in (67121,67122) else 401
        file = {
            "x": lane / f"{q}.json",
            "s": lane / "scenes" / f"{q}.json",
            "m": DATA / "story/msq/quests" / f"{q}.json",
            "r": DATA / "story/scenes" / f"{q}.json",
            "npc": DATA / "original-client/npcs" / f"{zone}.json",
            "spawn": DATA / "original-client/e27-xter-hw/spawns" / f"{zone}.json",
            "groups": ROOT / "work/codex/hw-base/encounter-routes/verified.json",
            "binding": DATA / "story/msq/enemy-bindings.json",
            "e": DATA / "original-client/e27-sys-emotes/emotes.json"
        }[table]
        original = read
        edited = current = original(file)
        *parts, key = path.split("/")
        for part in parts:
            if part.startswith("@"):
                current, = (n for n in current if n["instanceId"] == int(part[1:]))
            else:
                current = current[int(part) if isinstance(current, list) else part]
        if isinstance(current, list):
            key = int(key)
        assert current[key] != value, (q, table, path)
        current[key] = value
        with patch(__name__ + ".read", lambda p: edited if p == file else original(p)):
            try:
                candidate(q, LANES[q])
            except (AssertionError, ValueError):
                trials += 1
            else:
                raise RuntimeError(f"Accepted altered {q} {table} {path}")

    for q in (67122,67129):
        for table, path, replacement in [
            ("m","requirements/classJobCategory/id",0),("m","requirements/previousQuests/0/id",67116),
            ("m","requirements/classJobLevel",1),("m","requirements/questLock",[1]),
            ("x","steps/1/targetEnpc/0/position/1",999),("x","steps/1/targetEnpc/0/levelRow",1),
            ("x","steps/1/targetEnpc/0/territoryId",123),("s","interactions/0/playPlan/1/when/value",0),
            ("m","rewards/optionalItems/4/count",1),("m","rewards/optionalItems/0/hq",False),
            ("r","hooks/IsAcceptEvent/steps/0/condition","wrong-gate"),("r","scenes/0/steps/2/args",[0]),
            ("x","capabilities",["emote","hand-over"]),("s","interactions/0/scenes/0/returns/0/cond","always"),
            ("x","definition/complete",False)]:
            reject(q, table, path, replacement)
    for table, path, replacement in [
        ("x","items/trade/0/items/0/eventItemId",2001574),("m","objectives/todos/0/qty",2),
        ("s","interactions/1/playPlan/1/when/value",0),("s","interactions/1/actor/id",1011241),
        ("s","interactions/1/scenes/0/handsOverItems",False),("s","interactions/2/completesStep",True),
        ("r","hooks/getNpcTradeItemInfo/steps/0/args/0/expr","{1={1=ITEM0, 2=2}}"),
        ("r","scenes/2/steps/7/args/0/define","ordinary-inventory"),
        ("r","hooks/GetEventItems/steps/1/args/1/expr","UI8AL"),("npc","npcs/@5789834/position/0",0)]:
        reject(67122, table, path, replacement)
    for table, path, replacement in [
        ("x","steps/1/emotes/0/emoteRows",[29]),("x","steps/1/emotes/0/targets/1/enpcBaseId",1013498),
        ("m","objectives/todos/0/targets/1/id",1013499),("m","objectives/todos/0/qty",2),
        ("s","interactions/1/completesStep",True),("x","steps/1/counters/0/var","UI8BH"),
        ("r","defines/ACTOR3/value",1013499),("npc","npcs/@5857497/spawn/questIds",[]),
        ("npc","npcs/@5857501/spawn/policy","standing"),("e","emotes/30/name","invalid")]:
        reject(67129, table, path, replacement)
    reject(67125,"x","capabilities",["emote"])
    reject(67127,"x","capabilities",["hand-over"])
    assert trials == 52
    for q in FIELD_NPCS:
        for table, path, replacement in [
            ("m","requirements/classJobCategory/id",0),("m","requirements/previousQuests/0/id",67116),
            ("m","requirements/classJobLevel",1),("m","requirements/questLock",[1]),
            ("x","steps/1/targetEnpc/0/levelRow",1),("s","interactions/0/playPlan/1/when/value",0),
            ("x","steps/2/counters/0/max",1),("x","closedCapabilities",[]),
            ("m","rewards/optionalItems/3/count",1),("s","interactions/2/completesStep",True)]:
            reject(q, table, path, replacement)
    for table, path, replacement in [
        ("x","steps/2/kills/0/bnpcBaseId",3471),("x","steps/2/kills/0/names/0/bnpcNameId",4803),
        ("x","steps/2/kills/0/qty",1),("x","steps/2/areaRows/0/levelType",9),
        ("x","steps/2/kills/0/placement/levelRows",[5856617]),
        ("m","itemsUsed/0/eventItemId",2001573),("s","eventItemVars/1/items/0/var","UI8AL"),
        ("s","interactions/4/playPlan/1/when/value",0),("r","scenes/5/steps/7/args/0/define","ordinary"),
        ("r","hooks/getNpcTradeItemInfo/steps/0/args/0/expr","{1={1=ITEM0, 2=1}}"),
        ("r","scenes/6/steps/14/condition","ret#12"),("spawn","territory/territoryType",401)]:
        reject(67121, table, path, replacement)
    for table, path, replacement in [
        ("x","definition/complete",True),("x","definition/open/0/eobjId",2005409),
        ("x","definition/open/2/status","named"),("x","steps/2/targetEobj/1/levelRows/1/levelRow",5857517),
        ("m","objectives/todos/1/levelDetails/2/levelType",51),("m","objectives/todos/1/levelDetails/0/object",0),
        ("s","interactions/3/headScene",7),("s","interactions/6/completesStep",True),
        ("s","interactions/9/actor/listenerRow",7),("r","scenes/17/steps/0/method","LogMessage"),
        ("r","defines/ENEMY3/value",5857533),("npc","eobjs/@5857520/layer","other"),
        ("npc","eobjs/@5857517/position/0",0),("npc","eobjs/@5857522/eobjBaseId",2005410),
        ("groups","placements/67128/groups/2/enemies",[[5857536,4382,7,"GetQuestUI8BH",2,103]]),
        ("binding","quests/67128/enemies/ENEMY3/layoutInstanceId",5857533)]:
        reject(67128, table, path, replacement)
    assert trials == 100
    return trials

if __name__ == "__main__":
    import sys
    # Verification only. Refreshing the reviewed manifest is a separate decision.
    if not __debug__ or render() != (HERE / "plans.json").read_text(encoding="utf-8"):
        raise SystemExit("Expansion quest manifest does not match its reviewed source tables")
    print(f"{len(LANES)} reviewed expansion routes match local MSQ, XDEF, scene and NPC tables")
    if "--check-refusals" in sys.argv[1:]:
        print(f"{check_refusals()} altered source cases rejected")
        assert render() == (HERE / "plans.json").read_text(encoding="utf-8")
