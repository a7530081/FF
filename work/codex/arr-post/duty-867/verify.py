"""Regenerate from pinned ARR tools, apply in isolation, load with the current main DutyCatalog."""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
sys.path.insert(0,str(ROOT/"work/codex/systems/solo-round2"))
from native import rows
def git(*args):
    return subprocess.check_output(["git","-C",ROOT,*args]).decode("utf8")
def load(p):
    return json.loads(p.read_bytes())
def save(p,d):
    p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
def run(cmd,at,env=None):
    proc=subprocess.run(list(map(str,cmd)),cwd=at,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    if proc.returncode:raise RuntimeError(proc.stdout.decode("utf8","replace")[-2200:])
    return proc.stdout.decode("utf8","replace")
def source(path):
    return git("show","c7c326c:"+path)
obs=source("work/codex/arr-base/15-duty-coverage/observations.py").replace(
    "{q['cfc'] for q in read('work/codex/arr-base/roadmap.json')['duties']}","{867}")
gen=source("work/lane-duty/tools/build_duties.py").replace('DUTIES = [r["cfc"] for r in route["duties"]]','DUTIES = [867]')
gen=gen[:gen.index('    indexed = {d["cfc"]: d for d in index["duties"]}')]
base=git("rev-parse","origin/main").strip()
prod_index=json.loads(git("show",base+":data/original-client/duties/index.json"))
assert all(r["cfc"]!=867 for r in prod_index["duties"])
with TemporaryDirectory(dir=HERE) as td:
    temp=Path(td)
    for name,code,args in [("obs",obs,["--root",ROOT,"--output",temp/"obs.json"]),
                           ("gen",gen,["--source",ROOT,"--arr-coverage","--observations",temp/"obs.json","--output",temp/"data"])]:
        f=temp/(name+".py")
        f.write_text(code,encoding="utf8")
        run([sys.executable,"-B","-X","utf8",f,*args],temp)
    d=load(temp/"data/cfc-867.json")
    duty=d["duty"]
    keys=("cfc","tcName","territoryType","instanceContentRow","contentMemberTypeId","totalPlayers","parties","levelRequired","levelSync","timeLimitMin")
    facts={k:duty[k] for k in keys}
    assert list(facts.values())==[867,"拉哈布雷亞討伐戰",1052,5061,1,1,1,50,50,60]
    assert not duty["unlock"]["cfcUnlockQuest"] and not duty["unlock"]["msqQuest"]
    assert not d["bosses"] and d["entrance"]["marker"] is None and not d["exit"]["observedExitObjects"]
    candidates=[{"base":v["bnpcBase"],"nameId":v["bnpcNameId"],"name":v["tcName"],"observations":v["rows"]} for v in d["observedOnlyNames"] if v["bnpcNameId"]==2143]
    bnpc=rows("BNpcBase",["Rank","ModelChara"],{c["base"] for c in candidates})
    for c in candidates:c.update(bnpc[c["base"]])
    assert {(c["base"],c["Rank"],c["ModelChara"]) for c in candidates}=={(9020,0,480),(14643,2,3632)}
    assert rows("InstanceContent",["BNpcBaseBoss","ContentFinderCondition"],{5061})[5061]=={"BNpcBaseBoss":0,"ContentFinderCondition":867}
    duty_obj={"duty":facts,"bosses":[],"evidence":{"quest":70058,"nativeArgument":"QUESTBATTLE0","sequenceForDirectorResult":6,
        "nativeUnlockQuest":0,"entranceZoneCandidate":1053,"searchActor":1039201,"entrySceneCandidate":24,
        "objectiveTextRow":33708,"objective":"打倒無影拉哈布雷亞","bossCandidates":candidates,
        "entrancePosition":None,"exitPosition":None,"registered":False}}
    text=json.dumps(duty_obj,ensure_ascii=False,indent=2).splitlines()
    rel="work/codex/arr-post/duty-867/proposal/cfc-867.json"
    diff=f"diff --git a/{rel} b/{rel}\nnew file mode 100644\n--- /dev/null\n+++ b/{rel}\n@@ -0,0 +1,{len(text)} @@\n"+"".join("+"+v+"\n" for v in text)
    patch=HERE/"cfc-867.patch"
    patch.write_text(diff,encoding="utf8",newline="\n")
    run(["git","init","-q"],temp)
    run(["git","apply",patch],temp)
    proposal=(temp/rel).parent
    save(proposal/"index.json",{"duties":[{"cfc":867,"file":"cfc-867.json"}]})
    probe=temp/"probe"
    probe.mkdir()
    (probe/"Program.cs").write_bytes((HERE/"Checks.cs").read_bytes())
    source_file="src/Reimagined.Runs/ClientDuties.cs"
    (probe/"ClientDuties.cs").write_text(git("show",base+":"+source_file),encoding="utf8")
    (probe/"Probe.csproj").write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><ImplicitUsings>enable</ImplicitUsings><Nullable>enable</Nullable></PropertyGroup></Project>',encoding="utf8")
    cfg=probe/"NuGet.Config"
    cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>',encoding="utf8")
    sdk=ROOT/"work/engine_route/dotnet/dotnet.exe"
    env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(temp/"cli"),NUGET_PACKAGES=str(temp/"nuget"),DOTNET_NOLOGO="1",DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
    run([sdk,"restore","--configfile",cfg,"--disable-build-servers"],probe,env)
    result=run([sdk,"run","--no-restore","--disable-build-servers","-p:UseSharedCompilation=false","--",proposal],probe,env)
    assert "PASS CFC 867" in result
    print(json.dumps(dict(base=base,catalogBlob=git("rev-parse",base+":"+source_file).strip(),candidate=duty_obj,
        layoutCounts=d["counts"],loaderReplay=result.strip()),ensure_ascii=False,indent=2))
