"""Verify the terminal turn-in in a private copy of the pinned source with synthetic characters."""
import io
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
BASE="870d82a51661b860d715dbdb10ec96b18753f7b2"
sys.path.insert(0,str(ROOT/"work/codex/systems/solo-round2"))
from native import rows

def run(args,where,env=None):
    p=subprocess.run(list(map(str,args)),cwd=where,env=env,capture_output=True)
    if p.returncode:
        raise RuntimeError((p.stdout+p.stderr).decode("utf8","replace")[-3000:])
    return p.stdout.decode("utf8").strip()

def historical(path):
    return json.loads(subprocess.check_output(["git","show",BASE+":"+path],cwd=ROOT))

def evidence():
    fixture={r["questId"]:r for r in historical("data/original-client/quests/definitions-e25d.json")["quests"] if r["questId"] in (70058,66711)}
    a,b=(fixture[q] for q in (70058,66711))
    assert b["requirements"]["previous"]==[70058] and b["level"]==50
    info=[historical(f"data/story/msq/quests/{q}.json") for q in (70058,66711)]
    assert info[0]["target"]["id"]==a["receiver"]["enpcBaseId"]==1006692
    assert info[1]["issuer"]["id"]==b["issuer"]["enpcBaseId"]==1006693
    assert info[1]["requirements"]["previousQuests"][0]["id"]==70058
    slots=[f"{k}[{i}]" for i in range(7) for k in ("Reward","ItemCountReward","RewardStain")]
    opts=[f"OptionalItemReward[{i}]" for i in range(5)]
    q=rows("Quest",["GilReward","ExpFactor","ItemRewardType"]+slots+opts,{70058})[70058]
    assert (q["GilReward"],q["ExpFactor"],q["ItemRewardType"])==(15000,20,1) and not any(q[k] for k in opts)
    pairs=[(q[f"Reward[{i}]"],q[f"ItemCountReward[{i}]"]) for i in range(7) if q[f"Reward[{i}]"]]
    assert pairs==[(6008,1),(6221,1)]
    item=rows("Item",["Name"],{i for i,n in pairs})
    names=[(i,n,item[i]["Name"]) for i,n in pairs]
    assert names==[(x["itemId"],x["count"],x["name"]) for x in a["rewards"]["items"]]==[(x["itemId"],x["count"],x["name"]) for x in info[0]["rewards"]["items"]]
    assert [s["seq"] for s in a["steps"] if s["type"]=="report"]==[255]
    assert a["steps"][-1]["targetEnpc"][0]["enpcBaseId"]==1006692
    return fixture,dict(gil=q["GilReward"],expFactor=q["ExpFactor"],items=names,receiver=info[0]["target"],nextIssuer=info[1]["issuer"])

def main():
    fixture,proof=evidence()
    if "--static" in sys.argv:
        print(json.dumps(proof,ensure_ascii=False));return
    with TemporaryDirectory(dir=HERE) as td:
        tree=Path(td)
        files=["src/Reimagined.Runs","data/jobs","data/original-client/travel","data/original-client/items","data/original-client/charamake-tc.json","data/original-client/quests/quest-exp.json"]
        blob=subprocess.check_output(["git","archive","--format=zip",BASE,*files],cwd=ROOT)
        with zipfile.ZipFile(io.BytesIO(blob)) as archive:archive.extractall(tree)
        patch=HERE.parent/"arr-flight/arr-flight.patch"
        run(["git","init","--quiet"],tree);run(["git","apply","--check",patch],tree);run(["git","apply",patch],tree)
        (tree/"data/original-client/quests/turn-in.json").write_text(json.dumps({"quests":list(fixture.values())},ensure_ascii=False),"utf8")
        shutil.copy(HERE/"Fixture.cs",tree/"src/Reimagined.Runs/Fixture.cs")
        probe=tree/"probe";probe.mkdir();shutil.copy(HERE/"Check.cs",probe/"Program.cs")
        proj=probe/"Check.csproj"
        proj.write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><Nullable>enable</Nullable><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>')
        cfg=tree/"offline.config";cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>')
        sdk=ROOT/"work/engine_route/dotnet/dotnet.exe"
        env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=td,NUGET_PACKAGES=str(tree/"nuget"),DOTNET_NOLOGO="1",DOTNET_CLI_TELEMETRY_OPTOUT="1",MSBUILDDISABLENODEREUSE="1",OF_QUEST_EXP_V0="0")
        run([sdk,"restore",proj,"--configfile",cfg,"--disable-build-servers","-p:NuGetAudit=false"],tree,env)
        run([sdk,"run","--project",proj,"--no-restore","--disable-build-servers","-p:UseSharedCompilation=false","--",tree],tree,env)
        result=dict(base=BASE,native=proof,replay=json.loads((tree/"result.json").read_bytes()))
        (HERE/"verified.json").write_text(json.dumps(result,ensure_ascii=False,indent=1)+"\n","utf8")
        print(json.dumps(result["replay"],ensure_ascii=False))

if __name__=="__main__":main()
