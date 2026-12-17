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
         70062: "ew-3", 67122: "hw-1", 67129: "hw-1"}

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
        file = {
            "x": lane / f"{q}.json",
            "s": lane / "scenes" / f"{q}.json",
            "m": DATA / "story/msq/quests" / f"{q}.json",
            "r": DATA / "story/scenes" / f"{q}.json",
            "npc": DATA / "original-client/npcs" / ("397.json" if q == 67122 else "401.json"),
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
