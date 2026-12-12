"""Verify ARR two-stop quests with ToDoQty=0 from local TC sheets, bytecode and R10 data."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1]
ROOT = WORK.parents[1]
HW = WORK/"hw-base"
sys.dont_write_bytecode = True
sys.path.insert(0,str(HW/"two-step-scenes"))
import build as common
core = common.core
native = common.native
run = common.run
write = common.write
INDEX = WORK/"expansion-handoff/two-step-scope"
scope = core.module("zero_scope",INDEX/"audit.py")
IDS = (66543,66458,66482,66526,66551,66561,66583,66688)


def code(f):
    for pc,word in enumerate(f.code):
        op,a,b,c = native.decode_ins(word)
        if op in ("SELF","EQ","GETTABLE"):
            if b>=256:
                b = f.consts[b-256]
            if c>=256:
                c = f.consts[c-256]
        if op=="LOADK":
            b = f.consts[b]
        if op=="JMP":
            b += pc+1
        yield op,a,b,c


def objective(k,doc,digest,contracts):
    raw = (ROOT.parent/"nj4h96"/doc["source"]["raw"]).read_bytes()
    functions = dict(scope.registered(raw))
    lines = {}
    def body(name):
        f = functions[name]
        line, = [i for signature,i in contracts[digest].items() if signature[:2]==(name,f.path)]
        lines[name] = line
        return list(code(f))
    # The 0-index ToDo returns false, even when qty is zero. No implied completion.
    prefix = [("SELF",3,0,"GetQuestId"),("CALL",3,2,2),("SELF",4,1,"GetQuestSequence"),
              ("MOVE",6,3,0),("CALL",4,3,2),("GETTABLE",5,0,"SEQ_0"),("EQ",0,4,5)]
    assert body("IsTodoChecked")==prefix+[
        ("JMP",0,10,0),("LOADBOOL",5,0,0),("RETURN",5,2,0),("EQ",0,2,0),
        ("JMP",0,14,0),("LOADBOOL",5,0,0),("RETURN",5,2,0),("RETURN",0,1,0)]
    getter = "GetQuestUI8AH" if k==66543 else "GetQuestUI8AL"
    assert body("GetTodoArgs")==prefix+[
        ("JMP",0,11,0),("LOADK",5,0,0),("LOADK",6,0,0),("RETURN",5,3,0),
        ("EQ",0,2,0),("JMP",0,18,0),("SELF",5,1,getter),("MOVE",7,3,0),
        ("CALL",5,3,2),("LOADK",6,0,0),("RETURN",5,3,0),("RETURN",0,1,0)]
    if k==66543:
        for method,second in (("IsAcceptEvent",1),("IsAnnounce",0)):
            assert body(method)==[("SELF",5,0,"GetQuestId"),("CALL",5,2,2),("SELF",6,1,"GetQuestSequence"),
                ("MOVE",8,5,0),("CALL",6,3,2),("GETTABLE",7,0,"SEQ_FINISH"),("EQ",0,6,7),("JMP",0,19,0),
                ("GETTABLE",7,0,"ACTOR1"),("EQ",0,3,7),("JMP",0,14,0),("LOADBOOL",7,1,0),("RETURN",7,2,0),
                ("JMP",0,19,0),("GETTABLE",7,0,"ACTOR2"),("EQ",0,3,7),("JMP",0,19,0),
                ("LOADBOOL",7,second,0),("RETURN",7,2,0),("LOADBOOL",7,0,0),("RETURN",7,2,0),("RETURN",0,1,0)]
    else:
        assert not {"IsAcceptEvent","IsAnnounce"}.intersection(functions)
    return getter,lines



def transition(doc,n,refs):
    params = {n[f"QuestParams[{i}].ScriptInstruction"]:n[f"QuestParams[{i}].ScriptArg"] for i in range(50)}
    assert (params["ACTOR2"],params["TERRITORYTYPE0"],params["POPRANGE0"])==(1000423,204,3884000)
    pairs = core.rows("QuestLinkMarkerSet",[f"Unknown{i}" for i in range(7)])
    sets = {i:list(r.values()) for i,r in pairs.items() if r["Unknown0"] in IDS}
    assert sets[969][:4]==[66543,216,255,0]
    assert {i for i,r in sets.items() if r[1]==195}=={768,769,791,793,796}
    links = core.rows("QuestLinkMarker",["SourceMap","Level","TargetMap"],{195,216})
    assert [list(links[(216,i)].values()) for i in (0,1)]==[[2,3861082,68],[68,204,0]]
    assert [list(links[(195,i)].values()) for i in (0,1)]==[[20,4148333,80],[80,212,0]]
    maps = core.rows("Map",["TerritoryType"],{2,68,80})
    assert [maps[i]["TerritoryType"] for i in (2,68,80)]==[132,204,212]
    locations = core.rows("Level",["Type","Object","Territory","Map","X","Y","Z"],
                          {3861082,3884000,3883960,204})
    assert 204 not in locations
    for i,t,obj,zone,m in [(3861082,8,1000423,132,2),(3884000,40,0,204,68),(3883960,8,1003061,204,68)]:
        assert [locations[i][k] for k in ("Type","Object","Territory","Map")]==[t,obj,zone,m]
    npc = core.rows("ENpcBase",["ENpcData[3]","ENpcData[6]"],{1000423})[1000423]
    assert npc["ENpcData[3]"]==66543
    warp = core.rows("Warp",["PopRange","TerritoryType","WarpCondition","WarpLogic","ConditionSuccessEvent",
                             "ConditionFailEvent"],{131074})[131074]
    assert (warp["TerritoryType"],warp["PopRange"],warp["ConditionFailEvent"])==(204,3884000,npc["ENpcData[6]"])
    raw = (ROOT.parent/"nj4h96"/doc["source"]["raw"]).read_bytes()
    f = dict(scope.registered(raw))["OnScene00003"]
    text = core.read(ROOT.parent/"nj4h96"/doc["source"]["textSheet"])["rows"][53:56]
    assert [(r[0],r[2]) for r in text]==[(53,"要前往神勇隊司令室嗎？"),(54,"是"),(55,"否")]
    assert list(code(f))[8:15]==[("SELF",3,0,"YesNo"),*[("GETTABLE",i,0,r[1]) for i,r in enumerate(text,5)],
                                 ("GETTABLE",8,0,"DEFAULT_NO"),("CALL",3,6,2),("RETURN",3,2,0)]
    progress = refs[2][66543][1]
    assert [(s["sequence"],s["interaction"]) for s in progress["steps"]]==[
        (0,"AcceptQuest"),(255,"Interact"),(255,"CompleteQuest")]
    actor,target = progress["steps"][1]["remaining_consumers"]
    assert (actor["consumer"],actor["actor_id"],target["field"],target["value"])==(
        "actor_sequence_to_scene",1000423,"TargetTerritoryId",204)
    digest = progress["callback_source_hashes"][0]
    line, = [num for key,num in refs[1][digest].items() if key[:2]==("OnScene00003",f.path)]
    file = native.SCHEMA.parents[3]/"modules/world_server/data/travel_layout_resolutions.jsonl.gz"
    hints = {}
    for i,r in enumerate(native.records(file),1):
        if i in (38427,38428):
            assert (r["source_sheet"],r["source_row"],r["source_subrow"])==("QuestLinkMarker",216,i-38427)
            assert r["live_teleport_verified"] is False
            if i==38427:
                a=r["level_exd_candidate"]
                assert (r["reference_id"],a["object_id"],a["map_id"],a["territory_id"])==(3861082,1000423,2,132)
            else:
                assert r["reference_id"]==204 and not r["level_exd_candidate"] and not r["selected_world_position"]
            hints[i] = r["status"]
        if i==38428:
            break
    assert len(hints)==2
    return dict(r10Intermediate=dict(actor=actor["actor_id"],target=target["value"],needs=actor["needs"]),
                npc=npc,sets=sets,marker216=[links[(216,i)] for i in (0,1)],locations=locations,
                matchingWarp=warp,layoutR10=hints,scene3Callback=line,live="OPEN")


def transit_interaction(row):
    npc = row["bystander"]
    return dict(sequence=255,actor=dict(id=npc["enpcBaseId"],name=npc["name"],kind="ENpcResident"),
                confidence="inferred",trigger="talk",stepType="travel-preview",headScene=3,
                scenes=[dict(scene=3,role="talk",isCutscene=False,cutscenes=[],hasFade=False,
                             fadeOutWithoutFadeIn=False,handsOverItems=False,startsQuestBattle=None,
                             offer=False,accepted=False,reward=False)],
                playPlan=[dict(scene=3,playAfter=None,when=None)],handsOverItems=False,completesStep=False)


def assemble():
    before = [json.loads(line) for line in (INDEX/"records.ndjson").read_text("utf8").splitlines()]
    chosen = {r["quest"]:r for r in before if r["version"]==0 and r["risks"]==["ENDPOINT"]
              and all(r[e]["marker"] for e in ("issuer","target")) and not r["oneTarget"]}
    assert set(chosen)==set(IDS)
    fields = [f["name"] for f in core.read(native.SCHEMA/"Quest.json")["fields"]]
    source = core.rows("Quest",fields,set(IDS))
    raw = {q:core.read(ROOT/f"data/story/quests/quests/{q}.json") for q in IDS}
    ends = [r[k] for r in raw.values() for k in ("issuer","target")]
    levels = core.rows("Level",["Type","Object","Territory","X","Y","Z"],
                       {r["placement"]["levelId"] for r in ends}|{3861082})
    names = core.rows("ENpcResident",["Singular"],{r["id"] for r in ends}|{1000423})
    jobs = core.rows("ClassJob",["Abbreviation"],set(range(1,43)))
    cats = core.rows("ClassJobCategory",[j["Abbreviation"] for j in jobs.values()],{1,34})
    defines = {key:value for _,(key,value) in core.scan("QuestSystemDefine",[0,1])}
    assert defines["SEQ_FINISH"]==255 and "SEQ_0" not in defines
    refs = scope.reference(set(IDS))
    candidates,checks,docs = [],{},{}
    for k in IDS:
        n = source[k]
        evidence = scope.classify(k,0,n,raw[k],levels,names,refs)
        assert json.loads(json.dumps(evidence))==chosen[k]
        q = core.check_and_project(k,raw[k],n)
        assert not q["enabled"] and q["capabilities"]==["unverified-optional-quest"]
        assert q["requirements"]["previousJoin"]=="all" and not evidence["rewardFields"]
        assert [s["type"] for s in q["steps"]]==["accept","report"]
        assert not q["steps"][0]["todos"] and not q["unassignedTodos"]
        todo, = raw[k]["objectives"]["todos"]
        target, = todo["targets"]
        assert (todo["index"],todo["completesSeq"],todo["qty"],todo["countableNum"])==(0,255,0,255)
        assert target["id"]==q["receiver"]["enpcBaseId"] and todo["levels"]==[q["receiver"]["levelRow"]]
        for tag,out in (("issuer","issuer"),("target","receiver")):
            point = q[out]
            position = levels[point["levelRow"]]
            assert [round(position[c],3) for c in "XYZ"]==point["position"]
            assert raw[k][tag]["placement"]["sceneMarker"]["distanceToLevel"]<=0.001
        line,r = refs[2][k]
        assert r["official_server_progression_verified"] is False
        t, = r["raw_todos"]
        assert (t["completion_seq_raw"],t["qty_raw"],t["countable_num_raw"],t["todo_slot"])==(255,0,255,0)
        assert json.loads(t["world_location_slots_json"])==[[0,str(todo["levels"][0])]]
        route = [(s["sequence"],s["interaction"],c["actor_id"]) for s in r["steps"]
                 for c in s["remaining_consumers"] if c.get("consumer")=="accept_or_reward_scene_dispatch"]
        if k in (66482,66526,66688):
            assert not route and not r["steps"]
        else:
            assert route==[(0,"AcceptQuest",q["issuer"]["enpcBaseId"]),(255,"CompleteQuest",target["id"])]
        doc = core.read(ROOT/f"data/story/scenes/{k}.json")
        getter,lines = objective(k,doc,evidence["source"]["sha256"],refs[1])
        category = cats[q["requirements"]["categoryId"]]
        allowed = sorted(j for j,job in jobs.items() if category[job["Abbreviation"]])
        assert 19 in allowed
        listeners = q["steps"][1]["listeners"]
        assert listeners==[[target["id"],0,1]]+([[1000423,0,1]] if k==66543 else [])
        bystander = None
        if k==66543:
            params = {n[f"QuestParams[{i}].ScriptInstruction"]:n[f"QuestParams[{i}].ScriptArg"] for i in range(50)}
            assert (params["ACTOR1"],params["ACTOR2"])==(1003061,1000423)
            other = levels[3861082]
            assert (other["Object"],other["Territory"],other["Type"])==(1000423,132,8)
            bystander = dict(enpcBaseId=1000423,levelRow=3861082,territoryId=132,name=names[1000423]["Singular"])
        row = dict(name=q["name"],kind="service",level=q["level"],jobs=allowed,previous=q["requirements"]["previous"],
                   issuer=q["issuer"],receiver=q["receiver"],bystander=bystander,reward=q["rewards"],
                   todo=q["steps"][1]["todos"],getter=getter,canCancel=n["CanCancel"],callbacks=lines,
                   source=evidence["source"],roles=evidence["roles"],r10Route=route)
        assert row["todo"]==[dict(index=0,qty=0,levels=[q["receiver"]["levelRow"]])]
        assert row["source"]["progress"]==line
        scenes = {s["scene"]:s for s in doc["scenes"]}
        plans = [common.first.interaction(step,[scenes[i] for i in nums])
                 for step,nums in zip(q["steps"],((0,1),(2,)))]
        assert not any(sc["fadeOutWithoutFadeIn"] for it in plans for sc in it["scenes"])
        if k in (66551,66561,66583):
            objects = core.rows("EObj",["Data"],{2001711,2001717})
            assert [objects[j]["Data"] for j in (2001711,2001717)]==[852117,131091]
            if k==66583:
                assert core.rows("Warp",["PopRange","TerritoryType"],{131091})[131091]==dict(PopRange=4148350,TerritoryType=212)
                expected_seq,door = 255,2001717
            else:
                gate = core.rows("Level",["Type","Object","Territory","Map"],{4148333})[4148333]
                assert gate==dict(Type=45,Object=2001711,Territory=140,Map=20)
                expected_seq,door = 0,2001711
            step, = [s for s in r["steps"] if s["interaction"]=="Interact"]
            assert step["sequence"]==expected_seq
            assert any(c.get("actor_id")==door for c in step["remaining_consumers"])
            assert any(c.get("field")=="TargetTerritoryId" and c.get("value")==212 for c in step["remaining_consumers"])
            row["unverifiedDoor"]=dict(seq=expected_seq,targetTerritory=212,object=door,data=objects[door]["Data"])
        if k==66543:
            row["transit"]=transition(doc,n,refs)
            plans.append(transit_interaction(row))
        docs[k] = dict(schema=2,questId=k,nativeId=q["nativeId"],name=q["name"],interactions=plans)
        q.update(sceneSchema=2,trial=dict(order="INFERRED",live=False))
        for st in q["steps"]:
            st["scenesBlocked"]="unverified TC scene dispatch"
        candidates.append(q)
        checks[k]=row
    return candidates,checks,docs


def package():
    quests,groups,docs=assemble()
    contents={"candidates.json":dict(registered=False,quests=quests),"checkpoints.json":groups}
    contents.update({f"scenes/{k}.json":doc for k,doc in docs.items()})
    files={k:json.dumps(v,ensure_ascii=False,separators=(",",":")) for k,v in contents.items()}
    files["route_guard.py"]=(HERE/"guard.py").read_text(encoding="utf8")
    parts=[]
    for name,body in files.items():
        dest="tools/arr-two-step-zero/"+name
        lines=body.rstrip().splitlines()
        parts.extend([f"diff --git a/{dest} b/{dest}","new file mode 100644","--- /dev/null","+++ b/"+dest,
                      f"@@ -0,0 +1,{len(lines)} @@",*["+"+line for line in lines]])
    patch=HERE/"zero.patch"
    patch.write_bytes(("\n".join(parts)+"\n").encode())
    write(HERE/"cases.json",groups)
    return patch,groups
