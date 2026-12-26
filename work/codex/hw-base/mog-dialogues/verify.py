"""Isolated TC script/sheet checks and RunService replay, with no client and no quest registration."""
import gzip
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import zipfile

HERE=Path(__file__).resolve().parent
HW=HERE.parent
WORK=HW.parent
ROOT=WORK.parents[1]
BASE="a4bc1d55d4a2b278a35cfd16fd6b7c82b37490de"
SDK=ROOT/"work/engine_route/dotnet/dotnet.exe"
BOOK=Path("data/original-client/quests")
sys.path.insert(0,str(HW/"relic-scene-route"))
import generate as relic
core=relic.core
native=relic.prior.native
R10=native.SCHEMA.parents[3]/"modules"
read=core.read


def confirm(tree):
    q,=[q for q in read(tree/BOOK/"proposals/hw-300-definitions.json")["quests"] if q["questId"]==67159]
    proof=read(WORK/"expansion-handoff/multi-talk-evidence/verified.json")["results"]["67159"]
    raw=read(ROOT/"data/story/quests/quests/67159.json")
    sc=read(ROOT/"data/story/scenes/67159.json")
    root=ROOT.parent/"nj4h96"
    path=(root/sc["source"]["raw"]).resolve()
    assert (root/"raw/luac").resolve() in path.parents
    data=path.read_bytes()
    assert sha256(data).hexdigest()==proof["digest"]
    funcs={p.path:p for p in native.iter_protos(native.parse(data))}
    calls={}
    for s in sc["scenes"]:
        f,=native.registered(funcs,s["handler"])
        ops=[native.decode_ins(ins) for ins in f.code]
        calls[s["scene"]]={f.consts[c-256] for op,a,b,c in ops if op=="SELF" and c>=256}
        assert all(t["textKey"] in f.consts for t in s["steps"] if t.get("textKey"))
    for name,expected in {"QuestOffer":[0],"QuestAccepted":[1],"WalkOut":[2,3,4,5,6],"BindCharacter":[5],
            "PlayCutScene":[10],"QuestCompleted":[11],"QuestReward":[11]}.items():
        assert [n for n,items in calls.items() if name in items]==expected,(name,calls)
    assert [s["scene"] for s in sc["scenes"]]==list(range(20))
    assert [s["seq"] for s in q["steps"]]==[0,1,2,255]
    assert q["level"]==54 and q["requirements"]["previous"]==[67156,67157,67158]
    assert q["requirements"]["previousJoin"]=="all" and q["enabled"] is False
    assert not q["rewards"]["items"] and not q["rewards"]["optionalItems"] and not q["rewards"]["systemRewards"]
    tc=core.rows("Quest",core.fields(),{67159})[67159]
    assert tc["Name"]==q["name"]==sc["name"] and tc["GilReward"]==q["rewards"]["gil"]==485
    params={tc[f"QuestParams[{i}].ScriptInstruction"]:tc[f"QuestParams[{i}].ScriptArg"] for i in range(50)}
    assert [params[k] for k in ("LOC_ACTOR0","LOC_ACTOR1","CUT_SCENE_N_01")]==[5888314,5888313,823]
    assert [t["args"][0]["define"] for t in sc["scenes"][5]["steps"] if t["method"]=="BindCharacter"]==["LOC_ACTOR0","LOC_ACTOR1"]
    assert [t["args"][0]["define"] for t in sc["scenes"][10]["steps"] if t["method"]=="PlayCutScene"]==["CUT_SCENE_N_01"]
    todos=raw["objectives"]["todos"]
    levels=core.rows("Level",["Object","Type","Territory"],{5888313,5888314}|{t["levels"][0] for t in todos})
    assert levels[5888314]["Object"]==1013592 and levels[5888313]["Object"]==1013591
    assert all(v["Type"]==8 and v["Territory"]==400 for v in levels.values())
    names=core.rows("ENpcResident",["Singular"],{r["Object"] for r in levels.values()})
    assert names[1013591]==names[1013592]==dict(Singular="白蛇守護人")
    assert [levels[t["levels"][0]]["Object"] for t in todos[5:]]==[1012077,1012078]
    assert all(t["text"]=="和"+names[levels[t["levels"][0]]["Object"]]["Singular"]+"對話" for t in todos)
    roles=["ALPHINAUD","ESTINIEN","ICEHEART","KANESENNA","KUPLOKOPP"]
    rows=[]
    with gzip.open(R10/"quests/data/route_steps.jsonl.gz","rt",encoding="utf8") as inp:
        for no,line in enumerate(inp,1):
            if no>8266:break
            if no<8256:continue
            r=json.loads(line)
            assert r["quest_id"]==67159 and r["runtime_verified"] is False
            if r["sequence_value"]==1:
                t=r["step"]
                assert t["TerritoryId"]==400 and t["InteractionType"]=="Interact"
                rows.append((t["DataId"],no,t["CompletionQuestVariablesFlags"]))
    assert len(rows)==5 and [a for a,_,_ in rows]==[1013586,1013587,1013589,1013588,1013590]
    contacts=[]
    for i,(p,role) in enumerate(zip(proof["people"],roles,strict=True)):
        npc=p["npc"]
        assert p["todo"]==i and p["level"]==todos[i]["levels"][0] and levels[p["level"]]["Object"]==npc==params["ACTOR"+str(i+1)]
        assert p["decisions"]=={"IsAnnounce":[2*i],"IsAcceptEvent":[2*i]}
        for hook in p["decisions"]:
            st=sc["hooks"][hook]["steps"][2*i]
            assert st["args"]==[False] and "== SEQ_1 " in st["condition"]
            assert st["condition"].endswith(f"p3 == ACTOR{i+1} and 1 <= p1:GetQuest{p['counter']}(p0:GetQuestId())")
        assert sc["hooks"]["GetTodoArgs"]["steps"][i+1]["args"]==[{"expr":f"p1:GetQuest{p['counter']}(p0:GetQuestId())"},0]
        scenes=[s["scene"] for s in sc["scenes"] if any(t.get("actor")=="target" and
                      ("_"+role+"_") in t.get("textKey","") for t in s["steps"])]
        assert len(scenes)==2 and scenes[0]==2+i and scenes[1]>=12 and "WalkOut" not in calls[scenes[1]]
        _,no,flags=next(t for t in rows if t[0]==npc)
        assert flags==[None]*5+[128>>i]
        contacts.append(dict(npc=npc,name=names[npc]["Singular"],level=p["level"],counter=p["counter"],
                    speaker=role,scene=2+i,alternate=scenes[1],routeLine=no,routeByte6=flags[5]))
    return dict(sha256=proof["digest"],contacts=contacts,bindings=[5888314,5888313],sceneDispatchProven=False,
                cutscene=823,report=11,previous=q["requirements"]["previous"])


def run(tree):
    env={k:v for k,v in os.environ.items() if not k.startswith("OF_")}
    env.update(GIT_CEILING_DIRECTORIES=str(HERE),DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"),NUGET_PACKAGES=str(tree/"packages"),
               DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_NOLOGO="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
    def invoke(cmd,where=tree):
        res=subprocess.run(cmd,cwd=where,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        if res.returncode:
            raise RuntimeError(res.stdout.decode("utf8",errors="replace")[-1500:])
        return res.stdout
    with zipfile.ZipFile(io.BytesIO(invoke(["git","archive","--format=zip",BASE,"src/Reimagined.Runs",
             "data/jobs","data/original-client/items","data/original-client/charamake-tc.json",
             BOOK/"quest-exp.json",BOOK/"playable.json"],ROOT))) as z:
        z.extractall(tree)
    for patch in (HW/"01-definitions/01-definitions.patch",HERE/"independent.patch",HERE/"mog.patch",HERE/"counters.patch"):
        for extra in (["--check"],[]):
            invoke(["git","apply","--no-index",*extra,patch])
    proof=confirm(tree)
    core.write(tree/"proof.json",proof)
    shutil.copyfile(HW/"two-step-scenes/Fixture.cs",tree/"src/Reimagined.Runs/Fixture.cs")
    overlay=core.module("mog_counters",tree/"tools/quest-proposals/mog_counters.py")
    before=read(tree/BOOK/"proposals/hw-300-definitions.json")
    assert overlay.project(before) is before
    changed=overlay.project(before,True)
    assert overlay.project(changed,True)==changed and before==read(tree/BOOK/"proposals/hw-300-definitions.json")
    target=next(q for q in changed["quests"] if q["questId"]==67159)
    orig=next(q for q in before["quests"] if q["questId"]==67159)
    assert [t["counter"] for t in target["steps"][1]["todos"]]==[p["counter"] for p in proof["contacts"]]
    for n in (5,6):
        assert read(ROOT/"data/story/scenes/67159.json")["hooks"]["GetTodoArgs"]["steps"][n+1]["args"]==[{"expr":"p1:GetQuestUI8AL(p0:GetQuestId())"},0]
    assert [q for q in before["quests"] if q is not orig]==[q for q in changed["quests"] if q is not target]
    core.write(tree/BOOK/"catalog.json",changed)
    probe=tree/"probe"
    probe.mkdir()
    shutil.copyfile(HERE/"Probe.cs",probe/"Program.cs")
    (probe/"probe.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk">
      <PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><ImplicitUsings>enable</ImplicitUsings></PropertyGroup>
      <ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup>
    </Project>""",encoding="utf8")
    config=tree/"offline.config"
    config.write_text("<configuration><packageSources><clear/></packageSources></configuration>",encoding="utf8")
    invoke([SDK,"restore","--configfile",config,"--disable-build-servers"],probe)
    invoke([SDK,"build","--disable-build-servers","--no-restore","-p:UseSharedCompilation=false"],probe)
    result=json.loads(invoke([SDK,probe/"bin/Debug/net8.0/probe.dll"]).decode().splitlines()[-1])
    return dict(base=BASE,live=False,registered=False,quest=67159,evidence=proof,replay=result)


if __name__=="__main__":
    with TemporaryDirectory(dir=HERE) as tmp:
        data=run(Path(tmp))
    (HERE/"verified.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
    print(data["replay"])
