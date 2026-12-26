"""Scan the formally loaded, unregistered full book using fresh in-memory logs only."""
from collections import defaultdict,Counter
import gzip
import io
import json
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import zipfile

HERE=Path(__file__).resolve().parent
HAND=HERE.parent
WORK=HAND.parent
ROOT=WORK.parents[1]
BASE="c23f049d40417d052848f1288bdd884630465ae8"
SDK=ROOT/"work/engine_route/dotnet/dotnet.exe"
sys.path.insert(0,str(HAND/"stable-books"))
import replay as stable


def run_scan(tree):
    temp=tree/"scope"
    temp.mkdir()
    # Git must not discover the live checkout when applying the two fixture patches.
    shutil.copyfile(stable.HERE/"stable.patch",tree/"stable.patch")
    stable.HERE=tree
    shared=stable.isolate(temp)
    full=shared.module("entire",HAND/"full-named-catalog/verify.py")
    assert full.common is shared
    full.BASE=BASE
    dst=tree/"whole"
    dst.mkdir()
    book,_,_,report=full.compose(dst)
    orig=shared.read(HAND/"full-named-catalog/verified.json")
    assert report["sha256"]==orig["sha256"]
    catalog=book/"catalog.json"
    quests=shared.read(catalog)["quests"]
    assert len(quests)==5239
    run=full.run
    with zipfile.ZipFile(io.BytesIO(run(["git","archive","--format=zip",BASE,"src/Reimagined.Runs"],ROOT))) as z:
        z.extractall(tree)
    env={k:v for k,v in os.environ.items() if not k.startswith("OF_")}
    env.update(DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"),NUGET_PACKAGES=str(tree/"packages"),
               DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_NOLOGO="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
    probe=tree/"probe"
    probe.mkdir()
    shutil.copyfile(HERE/"Scan.cs",probe/"Program.cs")
    (probe/"probe.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk">
      <PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><ImplicitUsings>enable</ImplicitUsings></PropertyGroup>
      <ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup>
    </Project>""",encoding="utf8")
    config=tree/"offline.config"
    config.write_text("<configuration><packageSources><clear/></packageSources></configuration>",encoding="utf8")
    run([SDK,"restore","--configfile",config,"--disable-build-servers"],probe,env)
    run([SDK,"build","--disable-build-servers","--no-restore","-p:UseSharedCompilation=false"],probe,env)
    output=run([SDK,probe/"bin/Debug/net8.0/probe.dll",catalog],tree,env)
    by=defaultdict(list)
    for case in json.loads(output.decode().splitlines()[-1]):
        by[case["quest"],case["sequence"]].append(case)
    names={r["questId"]:r["name"] for r in quests}
    tc=shared.rows("Quest",shared.fields(),{i for i,s in by})
    source=ROOT.parent/"FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/modules/quest_execution/data/quest_progress_execution.jsonl.gz"
    prior={}
    with gzip.open(source,"rt",encoding="utf8") as fp:
        for no,line in enumerate(fp,1):
            r=json.loads(line)
            k=r["quest_id"]
            if k in tc:
                assert tc[k]["Name"]==names[k]==r["name_tc"] and r["official_server_progression_verified"] is False
                prior[k]=(no,r["steps"])
    result=[]
    for (k,seq),cases in sorted(by.items()):
        raw=tc[k]
        ids={c["npc"] for c in cases}
        bindings=defaultdict(set)
        for i in range(64):
            p=f"QuestListenerParams[{i}]."
            actor=raw[p+"Listener"]
            todo=raw[p+"ActorDespawnSeq"]
            if actor in ids and raw[p+"ActorSpawnSeq"]==seq and 0<=todo<24 and raw[f"TodoParams[{todo}].ToDoCompleteSeq"]==seq:
                bindings[actor].add(todo)
        slots={t for values in bindings.values() for t in values}
        qty={t:raw[f"TodoParams[{t}].ToDoQty"] for t in sorted(slots)}
        unique=(set(bindings)==ids and all(len(x)==1 for x in bindings.values()) and len(slots)==len(ids))
        first={c["advanced"] for c in cases}
        assert len(first)==1
        advanced=first.pop()
        no,steps=prior[k]
        actors={c.get("actor_id") for step in steps if step["sequence"]==seq and step["interaction"]=="Interact"
                for c in step["remaining_consumers"] if c.get("actor_id") in ids}
        if unique and advanced:
            label="independent-first"
        elif unique:
            label="independent-wait"
        elif len(slots)==1 and set(bindings)==ids:
            label="common-first" if advanced else "common-wait"
        else:
            label="partial-first" if advanced else "partial-wait"
        result.append(dict(quest=k,name=names[k],expansion=raw["Expansion"],seq=seq,tag=label,
                     bindings={a:sorted(x) for a,x in bindings.items()},todoQuantities=qty,
                     r10Line=no,interact=sorted(actors),r10CoversTargets=actors==ids,tests=cases))
    stats=Counter(r["tag"] for r in result)
    risk=[r["quest"] for r in result if r["tag"]=="independent-first"]
    assert {65855,66245,66433,66614,66638,66711}<=set(risk)
    return dict(base=BASE,fullDigest=report["sha256"],quests=len(quests),talkSteps=sum(
                s["type"]=="talk" for q in quests for s in q["steps"]),multi=len(result),
                tests=sum(len(a) for a in by.values()),counts=stats,live=False,rows=result)


if __name__=="__main__":
    with TemporaryDirectory(dir=HERE) as temp:
        data=run_scan(Path(temp))
    (HERE/"verified.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
    print({k:v for k,v in data.items() if k!="rows"})
    print([(r["quest"],r["seq"]) for r in data["rows"] if r["tag"]=="independent-first"][:45])
