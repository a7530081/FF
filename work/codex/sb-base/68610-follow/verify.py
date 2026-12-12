"""Static continuation evidence after 68610/5. Does not execute any game script."""
from pathlib import Path
from hashlib import sha256
import gzip
import importlib.util
import json
import sys

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1]
HAND = WORK / "expansion-handoff"
Q = 68610
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("receivers", HAND/"duty-receivers/verify.py")
receiver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(receiver)
sys.path.insert(0, str(HAND/"duty-post-talk"))
import collect_post

links = receiver.links
c = links.c
read = c.read
u = c.src
ARCH = c.branch.ARCHIVE


def collect():
    book = links.added_json(HERE.parent/"definitions/definitions.patch")
    q, = [r for r in book["quests"] if r["questId"] == Q]
    assert q["nativeId"] == "StmBdd105_03074" and not q["enabled"]
    link, = [r for r in read(HAND/"duty-stage-links/verified.json")["plan"] if r["quest"] == Q]
    assert link["sha256"] == links.digest(q) and link["cfc"] == 537 and link["seq"] == 3
    old, = [r for r in read(HAND/"duty-post-talk/verified.json")["rows"] if r["quest"] == Q]
    assert [old[k] for k in ("stage","npc","level","zone","nextStage")] == [5,1025528,7394028,786,6]
    assert old["listener"]["slot"] == 16 and old["scene"]["number"] == 18
    assert [(r["seq"],r["type"]) for r in q["steps"][-4:]] == [
        (5,"talk"),(6,"unresolved"),(7,"talk"),(255,"report")]
    native = u.native("Quest",{Q})[Q]
    tab = u.params(native,"QuestParams",50,"ScriptArg")
    seqs = {r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert "SEQ_0" not in seqs and seqs["SEQ_FINISH"] == 255
    ev = u.native("EventSystemDefine", None)
    assert [(ev[i]["Column0"],ev[i]["Column1"]) for i in (428,476)] == [
        ("BASE_ID_TERRITORY_TYPE",5020000),("OBJ_KIND_PC",1)]
    meta = read(HAND/"objective-args/sources.json")[str(Q)]
    file = (ARCH/meta["raw"]).resolve()
    assert (ARCH/"raw/luac").resolve() in file.parents and file.suffix == ".luac"
    raw = file.read_bytes()
    assert sha256(raw).hexdigest() == old["sha256"] == meta["sha256"]
    with gzip.open(c.branch.ROUTES,"rt",encoding="utf8") as stream:
        line, ref = next((i,r) for i,s in enumerate(stream,1) if (r:=json.loads(s))["quest_id"] == Q)
    assert line == 3075 and meta["sha256"] in ref["callback_source_hashes"]
    assert ref["official_server_progression_verified"] is False
    reg, reward = receiver.script(raw)
    events, prompts = links.functions(q,meta)
    doc = read(u.ROOT/f"data/story/scenes/{Q}.json")
    scenes = {r["scene"]:r["steps"] for r in doc["scenes"]}
    levels = u.native("Level",{7370785,7394028,7348672,7348673,7348679,7350474,7226675,7348680,7394052},
                      {"Object","Territory","Type"})
    steps = {r["seq"]:r for r in q["steps"]}
    for seq,i,markers,who in [(5,4,[7394028],1025528),(6,5,[7370785,7394028],1025528),
                              (7,6,[7348672],1025538),(255,7,[7350474],1025597)]:
        step = steps[seq]
        assert links.targets(step) == [who]
        assert step["areaRows"] == [dict(todoIndex=i,rows=markers)]
        assert [j for j in range(24) if native[f"TodoParams[{j}].ToDoCompleteSeq"] == seq] == [i]
        base = f"TodoParams[{i}]."
        assert [val for j in range(8) if (val:=native[base+f"ToDoLocation[{j}]"])] == markers
        assert native[base+"ToDoQty"] == step["todos"][0]["qty"] == 1
        assert meta["arms"][str(i)]["pair"] == ["AL",0]
    listeners = {}
    for slot,seq,actor in [(16,5,1025528),(20,6,5020000),(21,6,1025528),(23,6,1025530),
                           (24,7,1025538),(26,7,1025539),(27,7,1025540),
                           (28,255,1025597),(31,255,1024974)]:
        row = c.listener(native,ref,seq,actor)
        assert row["slot"] == slot and row["condition"] and not row["accept"]
        listeners[slot] = dict(stage=seq,listener=actor,**row)
    for name,value in dict(ACTOR12=1025528, ACTOR15=1025538, ACTOR19=1025597, ACTOR20=1024974,
                           LOC_LEVEL_ALI_DOMA=7348673, LOC_LEVEL_YUU_DOMA=7348679, LOC_LEVEL_YUU_FUL=7394052,
                           NCUT_05=1704).items():
        assert tab[name] == value == doc["defines"][name]["value"]
    for lv,npc,zone in [(7394028,1025528,786),(7394052,1025530,786),(7348672,1025538,759),
                        (7348673,1025539,759),(7348679,1025540,759),(7226675,1024974,759),
                        (7350474,1025597,744)]:
        assert levels[lv] == dict(Type=8,Object=npc,Territory=zone)
    assert levels[7370785] == dict(Type=51,Object=0,Territory=759)
    assert tab["POPRANGE4"] == 7348680 and levels[7348680] == dict(Type=40,Object=0,Territory=759)
    branch = c.branch.analyze(Q,reg["IsAcceptEvent"].path,251,meta,native,seqs)
    prev, = [r for r in read(HAND/"territory-branches/verified.json")["rows"] if r["quest"] == Q and r["stage"] == 6]
    assert json.loads(json.dumps(branch)) == {k:v for k,v in prev.items() if k!="r10"}
    assert branch["predicate"] == "territory_and_unset_bit" and branch["territory"] == 759
    assert branch["needsSeqZero"] and branch["bit"] == 1 and branch["slots"] == [20]
    assert old["extra"] == dict(areaPC=251,areaSlots=[20])
    def paths(seq,npc):
        return {k:links.path_for(events,k,seq,npc,tab,seqs) for k in ("IsAcceptEvent","IsAnnounce")}
    fallback = paths(6,1025528)
    assert fallback["IsAcceptEvent"]["result"] == "UI8AL<1" and fallback["IsAnnounce"]["result"] == "true"
    assert fallback["IsAcceptEvent"]["actorPC"] == 275
    announce = events["IsAnnounce"][1]
    assert c.old.selector(announce,194,6) == ("SEQ_6",221)
    assert announce[197:203] == c.callbacks.plain("BASE_ID_TERRITORY_TYPE",True,203,len(announce)-3)
    assert not any(r["sequence"] == 6 for r in ref["steps"])
    area = dict(stage=6,level=7370785,area=759,slot=20,listener=5020000,kind=1,bit=1,flag=False,
                needsZero=True,acceptPC=251,announcePC=197,popRange=7348680,secondary=dict(
                    npc=1025528,level=7394028,area=786,slot=21,events=fallback),nextStage=7)
    events7 = {k:collect_post.branch(reg[k],7,"ACTOR15",seqs,tab) for k in events}
    assert [events7[k]["pc"] for k in ("IsAcceptEvent","IsAnnounce")] == [299,221]
    assert all("SEQ_0" in r["prior"] for r in events7.values())
    talk = dict(stage=7,npc=1025538,area=759,level=7348672,slot=24,scene=26,needsZero=True,
                ui8AL=0,bit=1,flag=False,events=events7,nextStage=255,bindings=[7348673,7348679])
    finish_events = {k:receiver.endpoint(reg[k],seqs,tab,"ACTOR19") for k in events}
    assert all(t["needsZero"] for t in finish_events.values())
    assert [finish_events[k]["stagePC"] for k in ("IsAcceptEvent","IsAnnounce")] == [341,263]
    assert native["TargetEnd"] == q["receiver"]["enpcBaseId"] == 1025597
    assert native["GilReward"] == q["rewards"]["gil"] == 3000
    assert not q["rewards"]["items"] and not q["rewards"]["optionalItems"]
    assert reward["scene"] == old["finish"]["rewardScene"] == 30
    finish = dict(stage=255,npc=1025597,level=7350474,area=744,slot=28,needsZero=True,events=finish_events,
                  gil=native["GilReward"],other=native["OtherReward"],**reward)
    gate_events = paths(255,1024974)
    assert [gate_events[k]["result"] for k in ("IsAcceptEvent","IsAnnounce")] == ["true","false"]
    gate = dict(stage=255,npc=1024974,area=759,level=7226675,slot=31,needsZero=True,events=gate_events,
                promptScenes=[5,33],destinationHint=744,dispatch="OPEN")
    text = {key:i for i,key,_ in read(ARCH/"tables/quest/030/StmBdd105_03074.json")["rows"]}
    def scene(n):
        return reg[f"OnScene{n:05d}"]
    def ids(n):
        keys = [r["textKey"] for r in scenes[n] if r.get("actor") == "target" and r.get("textKey")]
        assert keys and all(k in scene(n).consts and k in text for k in keys)
        return [text[k] for k in keys]
    assert ids(18) == ids(23) and len(ids(18)) == 3
    assert len(ids(26)) == 2 and ids(5) == ids(33)
    for n,expected in [(23,["LOC_LEVEL_YUU_FUL"]),(26,["LOC_LEVEL_ALI_DOMA","LOC_LEVEL_YUU_DOMA"])]:
        assert [v["args"][0]["define"] for v in scenes[n] if v["method"] == "BindCharacter"] == expected
        assert {"BindCharacter","Talk",*expected} <= set(scene(n).consts)
    assert "NCUT_05" in scene(22).consts and "PlayCutScene" in scene(22).consts
    assert [r["cutsceneIds"] for r in scenes[22] if r["method"] == "PlayCutScene"] == [[1704]]
    assert any(r[:2] == [1704,"ex2/stmbdd/stmbdd10550/stmbdd10550"] for r in read(ARCH/"tables/Cutscene.json")["rows"])
    for n in [5,18,22,23,26,33]:
        assert not {"QuestReward","QuestCompleted"} & set(scene(n).consts)
    hints = {(r["sequence"],r["interaction"]):r["remaining_consumers"] for r in ref["steps"] if r["sequence"] >= 6}
    assert set(hints) == {(7,"Interact"),(255,"Interact"),(255,"CompleteQuest")}
    assert [r["actor_id"] for r in hints[7,"Interact"] if "actor_id" in r] == [1025538]
    assert any(r.get("actor_id") == 1025597 and r.get("value") == "CompleteQuest" for r in hints[255,"CompleteQuest"])
    warp = {r["field"]:r for r in hints[255,"Interact"]}
    prompt = "TEXT_STMBDD105_03074_EVENTAREA_WARP_100_004"
    assert warp["DataId"]["actor_id"] == 1024974 and warp["TargetTerritoryId"]["value"] == 744
    assert warp["DialogueChoices"]["value"] == [dict(Prompt=prompt,Type="YesNo",Yes=True)]
    gate["promptPC"] = [r for r in prompts["yesNo"] if r["textKey"] == prompt]
    assert sorted(r["scene"] for r in gate["promptPC"]) == [5,33]
    for n in gate["promptScenes"]:
        assert {prompt,"DEFAULT_NO","YesNo"} <= set(scene(n).consts)
        assert [r["args"][-1] for r in scenes[n] if r["method"] == "YesNo"] == [dict(define="DEFAULT_NO")]
    return dict(quest=Q,cfc=537,sha256=meta["sha256"],definitionHash=link["sha256"],raw=meta["raw"],r10Line=line,
                area=area,talk=talk,gate=gate,finish=finish,levels=levels,listeners=listeners,
                sceneEvidence=dict(shared18and23=ids(18),scene26=ids(26),shared5and33=ids(5),cutscene22=1704),
                open=["SEQ_0","areaArrival","sceneDispatch","sceneSuccess","hostProgress","rewardSettlement"],
                live=False,registered=False)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    result = collect()
    (HERE/"verified.json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode("utf8"))
    print(Q,"759/20 -> 759/24 -> 744/28",result["finish"]["rewardPC"],result["finish"]["completePC"],
          "gate",result["gate"]["promptScenes"],"OPEN",result["open"])
