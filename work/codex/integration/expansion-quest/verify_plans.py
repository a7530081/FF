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
         70062: "ew-3"}

def read(path):
    return json.loads(path.read_bytes())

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
    assert x["capabilities"] in ([], ["cutscene"]) and not x.get("closedCapabilities")
    assert not source["requirements"]["questLock"] and not source["requirements"]["acceptChecks"]
    assert len(x["requirements"]["previous"]) == 1 and scenes["readiness"]["mappedForPlay"]
    seqs = [s["seq"] for s in x["steps"]]
    assert len(seqs)>=2 and seqs == [*range(len(seqs)-1),255] == scenes["sequences"]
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

if __name__ == "__main__":
    # Verification only. Refreshing the reviewed manifest is a separate decision.
    if not __debug__ or render() != (HERE / "plans.json").read_text(encoding="utf-8"):
        raise SystemExit("Expansion quest manifest does not match its reviewed source tables")
    print(f"{len(LANES)} reviewed expansion routes match local MSQ, XDEF, scene and NPC tables")
