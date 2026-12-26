"""Replay formal rule transitions in a private copy after checking the TC quest and R10 evidence."""
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory
import zipfile

HERE = Path(__file__).resolve().parent
HW = HERE.parent
WORK = HW.parent
ROOT = WORK.parents[1]
BASE = "90b6ccb9d3a2fac592daf33924579672d00aa626"
sys.dont_write_bytecode = True
sys.path.insert(0, str(HW / "optional-quests"))
import project as core
from routes import scan

prior = core.module("prior_talk", HW / "optional-talk-route/verify.py")
reward = core.module("item_preview", WORK / "expansion-handoff/class-reward-preview/verify.py")
native = prior.native
run = prior.run


def instructions(handler):
    for pc, word in enumerate(handler.code):
        op, a, b, c = native.decode_ins(word)
        if op in ("GETTABLE", "SETTABLE", "SELF", "EQ", "LT"):
            if b >= 256:
                b = handler.consts[b-256]
            if c >= 256:
                c = handler.consts[c-256]
        if op == "LOADK":
            b = handler.consts[b]
        if op == "JMP":
            b += pc+1
        yield op, a, b, c


def check_source():
    doc, _, _ = core.build()
    evidence = prior.source(doc)[67748]
    sources = core.read(ROOT / "data/story/scenes/67748.json")
    story = core.read(ROOT / "data/story/quests/quests/67748.json")
    raw = (ROOT.parent / "nj4h96" / sources["source"]["raw"]).read_bytes()
    assert sha256(raw).hexdigest() == evidence["rawSHA256"]
    all_functions = {f.path:f for f in native.iter_protos(native.parse(raw))}
    def code(name):
        f, = native.registered(all_functions, name)
        return list(instructions(f))
    qualified = code("IsQualified")
    for pc, name in [(5,"SEQ_OFFER"), (9,"SEQ_1"), (13,"SEQ_2")]:
        assert qualified[pc:pc+4] == [("GETTABLE",9,0,name), ("EQ",0,8,9), ("JMP",0,pc+4,0), ("JMP",0,42,0)]
    assert qualified[17:23] == [("GETTABLE",9,0,"SEQ_FINISH"), ("EQ",0,8,9), ("JMP",0,42,0),
                                 ("GETTABLE",9,0,"ACTOR0"), ("EQ",0,3,9), ("JMP",0,42,0)]
    for pc, field, invert, dest in [(23,"RITEM0",1,39), (31,"RITEM1",0,42)]:
        assert qualified[pc:pc+8] == [("SELF",9,1,"GetNumOfItems"), ("GETTABLE",11,0,field),
            ("GETTABLE",12,0,"NUM_OF_ITEMS_FILTER_NQ_OR_HQ"), ("LOADBOOL",13,0,0), ("LOADBOOL",14,1,0),
            ("CALL",9,6,2), ("LT",invert,9,1), ("JMP",0,dest,0)]
    assert qualified[39:45] == [("LOADBOOL",9,0,0), ("GETTABLE",10,0,"QUALIFICATION_ITEM"), ("RETURN",9,3,0),
                                ("LOADBOOL",9,1,0), ("LOADK",10,0,0), ("RETURN",9,3,0)]
    sequences = {name:value for _,(name,value) in scan("QuestSystemDefine",[0,1])}
    assert [sequences[x] for x in ("SEQ_OFFER","SEQ_1","SEQ_2","SEQ_FINISH")] == [0,1,2,255]
    assert "SEQ_0" not in sequences
    info = code("getNpcTradeItemInfo")
    for pos, name in [(3,"SEQ_0"),(7,"SEQ_1"),(11,"SEQ_2")]:
        assert info[pos:pos+4] == [("GETTABLE",6,0,name),("EQ",0,2,6),("JMP",0,pos+4,0),("JMP",0,57,0)]
    assert info[15:21] == [("GETTABLE",6,0,"SEQ_FINISH"),("EQ",0,2,6),("JMP",0,57,0),
                           ("GETTABLE",6,0,"ACTOR0"),("EQ",0,3,6),("JMP",0,57,0)]
    for offset, item, slot in [(21,"RITEM0",1), (38,"RITEM1",2)]:
        assert info[offset:offset+17] == [("NEWTABLE",6,14,0),("GETTABLE",7,0,item),("LOADK",8,1,0),
            ("LOADBOOL",9,0,0), *[("LOADK",r,0,0) for r in range(10,21)], ("SETLIST",6,14,1),("SETTABLE",5,slot,6)]
    for scene, speaker in [(2,"ROWENA"),(3,"SYNDONY")]:
        names = [x[3] for x in code(f"OnScene{scene:05d}") if x[0]=="GETTABLE" and str(x[3]).startswith("TEXT_")]
        assert sum(speaker in n for n in names) == {2:7,3:19}[scene]
        assert sum("_SYSTEM_" in n for n in names) == {2:0,3:8}[scene]
        assert len(names) == {2:7,3:27}[scene]
    trade = code("OnScene00004")
    assert trade[20] == ("LOADK",5,2,0) and trade[25] == ("SELF",10,0,"SetNpcTradeItem")
    assert trade[37:45] == [("SELF",6,0,"NpcTrade"), ("GETTABLE",8,0,"NPC_TRADE_INVENTORY_MODE_NORMAL"),
        ("LOADNIL",9,10,0), ("MOVE",11,5,0), ("CALL",6,6,2), ("EQ",0,6,1), ("JMP",0,46,0), ("RETURN",6,2,0)]
    finish = code("OnScene00005")
    assert finish[8] == ("SELF",7,0,"GetQuestAcceptClassJob")
    assert [finish[i][3] for i in (838,844)] == ["QuestReward","QuestCompleted"]
    assert finish[842:844] == [("TEST",12,0,0), ("JMP",0,878,0)]
    journal = core.read(ROOT.parent / "nj4h96" / sources["source"]["textSheet"])["rows"]
    assert "需要與接受任務時的職業相同" in journal[1][2]
    assert "各1個" in journal[3][2]
    refs = re.findall(r"02280bff054974656df2([0-9a-f]{4})0103",story["text"]["journal"][3]["rawHex"])
    ids = [int(value,16) for value in refs]
    assert ids == [13575,13576,13571,13570,13573,13569,13572,13574,13575,13571,13570,13573,13576,13569,13572,13574,13575,13576]
    params = core.rows("Quest",[f"QuestParams[{i}].{k}" for i in range(50) for k in ("ScriptArg","ScriptInstruction")],{67748})[67748]
    args = {params[f"QuestParams[{i}].ScriptInstruction"]:params[f"QuestParams[{i}].ScriptArg"] for i in range(50)}
    assert [args[k] for k in ("ACTOR0","ACTOR1","ACTOR2","RITEM0","RITEM1")] == [1016135,1001304,1016289,13575,13576]
    levels = core.rows("Level",["Object","Territory","Type"],{4374262,6149002,6111977,6084431})
    for lid, npc, zone, kind in [(4374262,1001304,156,8),(6149002,0,156,51),(6111977,1016289,156,8),(6084431,1016135,402,8)]:
        assert levels[lid] == {"Object":npc,"Territory":zone,"Type":kind}
    actors = core.rows("ENpcResident",["Singular"],{1001304,1016289,1016135})
    assert [actors[k]["Singular"] for k in (1001304,1016289,1016135)] == ["羅薇娜","辛冬妮","阿爾達希爾"]
    records = native.records(reward.DATA/"quest_progress_execution.jsonl.gz")
    line, ref = next((n,r) for n,r in enumerate(records,1) if r["quest_id"]==67748)
    assert not ref["steps"] and ref["official_server_progression_verified"] is False
    assert ref["callback_source_hashes"] == [evidence["rawSHA256"]]
    assert [(a["actor_spawn_seq"],a["listener_raw"]) for a in ref["raw_listeners"]] == [(1,1001304),(2,1016289),(255,1016135)]
    pair = [q for q in doc["quests"] if q["questId"] in (67747,67748)]
    q, = [q for q in pair if q["questId"]==67748]
    assert q["requirements"]["previous"]==[67747] and q["requirements"]["categoryId"]==107 and q["level"]==60
    assert [(s["seq"],s["type"]) for s in q["steps"]] == [(0,"accept"),(1,"unresolved"),(2,"unresolved"),(255,"report")]
    assert [s["todos"][0]["levels"] for s in q["steps"][1:]]==[[4374262],[6149002],[6084431]]
    q["steps"][-1]["type"]="unresolved"
    q["openReasons"].append("unverified-crystal-settlement")
    items = core.rows("Item",["Name"],set(ids))
    source = dict(quest=67748,script=evidence["script"],sha256=evidence["rawSHA256"],r10Line=line,
                  routeSteps=0,levels=levels,items=items,journalSuggestions={13575:ids[9:12],13576:ids[13:16]})
    return pair,source


def reward_preview(tree,env):
    data,names,digest,_,_ = reward.collect()
    assert data["quests"][67748] == 3
    jobs = {j:n for j,(n,) in scan("ClassJob",[1]) if n}
    members = core.rows("ClassJobCategory",list(jobs.values()),{107})[107]
    apply(tree,env,WORK / "expansion-handoff/class-reward-preview/preview.patch")
    module = core.module("relic_preview",tree/"tools/quest-class-reward-preview/rule.py")
    slots = {}
    for job,name in jobs.items():
        assert module.preview(67748,job) is None
        row = module.preview(67748,job,enabled=True)
        assert row["row"]==3 and row["required"]==[]
        assert bool(row["items"])==members[name]
        if members[name]:
            sub, = [r for r in data["rows"][3] if job in data["categories"][r["category"]]]
            assert row["subrow"]==sub["id"] and row["items"]==sub["items"]
            assert all(i==pos and qty==1 for pos,(i,_,qty) in enumerate(row["items"]))
            slots[str(job)] = dict(code=name,subrow=row["subrow"],items=[dict(id=item,name=names[item]) for _,item,_ in row["items"]])
        else:
            assert row["subrow"] is None
    assert len(slots)==13 and len(jobs)==42
    return dict(classJobCategory=107,headerSHA256=digest,rewardRow=3,checkedJobs=len(jobs),slots=slots)


def apply(tree,env,path):
    for flags in (["--check"],[]):
        run(["git","apply","--no-index","--whitespace=error",*flags,path],tree,env)


def new_file(path,source):
    lines=source.rstrip().splitlines()
    return (f"diff --git a/{path} b/{path}\nnew file mode 100644\n--- /dev/null\n+++ b/{path}\n"
            +f"@@ -0,0 +1,{len(lines)} @@\n"+"".join("+"+s+"\n" for s in lines))


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    pair,source=check_source()
    candidate,=[q for q in pair if q["questId"]==67748]
    target="data/original-client/quests/proposals/relic-first-step.json"
    payload=dict(registered=False,quests=[candidate])
    patch=new_file("src/Reimagined.Runs/RelicFirstStep.cs",(HERE/"RelicFirstStep.cs").read_text(encoding="utf8"))
    patch+=new_file(target,json.dumps(payload,ensure_ascii=False,indent=2))
    path=HERE/"relic.patch"
    path.write_bytes(patch.encode("utf8"))
    with TemporaryDirectory(dir=HERE) as td:
        tree=Path(td)
        files=["src/Reimagined.Runs","data/jobs","data/original-client/quests/quest-exp.json",
               "data/original-client/items","data/original-client/charamake-tc.json"]
        with zipfile.ZipFile(io.BytesIO(run(["git","archive","--format=zip",BASE,*files],ROOT))) as z:
            z.extractall(tree)
        env=os.environ|dict(DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"),NUGET_PACKAGES=str(tree/"packages"),
            DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_NOLOGO="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1",
            GIT_CEILING_DIRECTORIES=str(HERE),DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="true")
        apply(tree,env,path)
        proposal=core.read(tree/target)
        assert proposal==payload
        display=reward_preview(tree,env)
        manifest=tree/"data/original-client/quests/fixture.json"
        core.write(manifest,dict(registered=False,quests=[q for q in pair if q["questId"]==67747]+proposal["quests"]))
        shutil.copyfile(HW/"optional-talk-route/Fixture.cs",tree/"src/Reimagined.Runs/Veteran.cs")
        shutil.copyfile(HERE/"Fixture.cs",tree/"src/Reimagined.Runs/RelicTest.cs")
        probe=tree/"probe"
        probe.mkdir()
        shutil.copyfile(HERE/"Check.cs",probe/"Program.cs")
        (probe/"probe.csproj").write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>')
        cfg=tree/"offline.config"
        cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>')
        sdk=ROOT/"work/engine_route/dotnet/dotnet.exe"
        run([sdk,"restore","--configfile",cfg,"--disable-build-servers"],probe,env)
        out=run([sdk,"run","--no-restore","--disable-build-servers","-p:UseSharedCompilation=false",
                 "--",tree,manifest],probe,env)
        result=json.loads(out.decode().splitlines()[-1])
        assert result["displays"] == {k:[item["id"] for item in d["items"]] for k,d in display["slots"].items()}
    report=dict(base=BASE,registered=False,live="OPEN",source=source,rewardDisplay=display,rulesReplay=result)
    (HERE/"verified.json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode("utf8"))
    print(result)


if __name__ == "__main__":
    main()
