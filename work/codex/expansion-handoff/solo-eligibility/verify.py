"""Build and independently replay the reviewed single-player duty class/level gates."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
CODEX = HERE.parents[1]
ROOT = CODEX.parents[1]
sys.path.insert(0, str(CODEX / "systems/solo-round2"))
from native import rows

def run(args, cwd, env=None):
    return subprocess.run([str(a) for a in args], cwd=cwd, env=env, check=True,
                          stdout=subprocess.PIPE).stdout

def read(path):
    return json.loads(path.read_bytes())

links = read(HERE.parent / "director-families/bindings.json")
jobs = {i:r["Abbreviation"] for i,r in rows("ClassJob",["Abbreviation"]).items() if r["Abbreviation"]}
roles = {i:r["Role"] for i,r in rows("ClassJob",["Role"],set(jobs)).items()}
duties = rows("ContentFinderCondition",["AcceptClassJobCategory","ClassJobLevelRequired","ClassJobLevelSync",
              "ItemLevelRequired","ItemLevelSync","Content","ContentMemberType"],{b["cfc"] for b in links})
categories = rows("ClassJobCategory",list(jobs.values()),{d["AcceptClassJobCategory"] for d in duties.values()})
assert len(jobs)==42 and len(duties)==33
assert all(duties[b["cfc"]]["Content"]==b["content"] for b in links)
assert all(d["ContentMemberType"]==1 and d["ItemLevelRequired"]==0 for d in duties.values())

def alternatives(values):
    return " or ".join(str(v) for v in sorted(values))

limits = [f'            {cfc} => ({d["AcceptClassJobCategory"]}, {d["ClassJobLevelRequired"]}),' for cfc,d in sorted(duties.items())]
by_role = {1:"tank",2:"damage",3:"damage",4:"healer"}
patterns = []
for cat, flags in sorted(categories.items()):
    for role in ("tank","healer","damage"):
        ids=[i for i,abbr in jobs.items() if flags[abbr] and by_role.get(roles[i])==role]
        assert ids
        patterns.append(f'            ({cat}, {alternatives(ids)}) => "{role}",')
code = (HERE/"SoloRegistration.cs.in").read_text(encoding="utf8").replace("// LIMITS","\n".join(limits)).replace("// ROLES","\n".join(patterns))
target="src/Reimagined.Runs/NativeSoloRegistration.cs"
lines=code.splitlines()
patch=HERE/"eligibility.patch"
patch.write_text(f"diff --git a/{target} b/{target}\nnew file mode 100644\n--- /dev/null\n+++ b/{target}\n@@ -0,0 +1,{len(lines)} @@\n"+
                 "".join("+"+line+"\n" for line in lines),encoding="utf8",newline="\n")

base = run(["git","rev-parse",sys.argv[1] if len(sys.argv)>1 else "origin/main"],ROOT).decode().strip()
with TemporaryDirectory(dir=HERE) as tmp:
    tree=Path(tmp)
    run(["git","init","-q"],tree)
    for p in (CODEX/"arr-post/duty-867/cfc-867.patch",HERE.parent/"solo-instances/solo-instances.patch",
              HERE.parent/"solo-party/solo-party.patch",patch):
        run(["git","apply",p],tree)
    fixtures=[]
    for p in sorted(tree.rglob("cfc-*.json")):
        d=read(p)["duty"]
        c=d["cfc"]
        r=duties[c]
        assert d["levelRequired"]==r["ClassJobLevelRequired"] and d["levelSync"]==r["ClassJobLevelSync"]
        expected={i:by_role[roles[i]] for i,j in jobs.items() if categories[r["AcceptClassJobCategory"]][j]}
        fixtures.append(dict(cfc=c,level=d["levelRequired"],path=str(p),expected=expected))
    assert len(fixtures)==33
    (tree/"fixture.json").write_text(json.dumps(fixtures),encoding="utf8")
    src=tree/"src/Reimagined.Runs"
    main_file="src/Reimagined.Runs/ClientDuties.cs"
    (src/"ClientDuties.cs").write_bytes(run(["git","show",base+":"+main_file],ROOT))
    (src/"Program.cs").write_bytes((HERE/"Checks.cs").read_bytes())
    project=src/"Probe.csproj"
    project.write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><ImplicitUsings>enable</ImplicitUsings><Nullable>enable</Nullable></PropertyGroup></Project>',encoding="utf8")
    cfg=src/"Nuget.Config"
    cfg.write_text("<configuration><packageSources><clear/></packageSources></configuration>",encoding="utf8")
    env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"),NUGET_PACKAGES=str(tree/"nuget"),DOTNET_NOLOGO="1",
             DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
    sdk=ROOT/"work/engine_route/dotnet/dotnet.exe"
    run([sdk,"restore",project,"--configfile",cfg,"--disable-build-servers"],src,env)
    output=run([sdk,"run","--project",project,"--no-restore","--disable-build-servers","-p:UseSharedCompilation=false","--",tree/"fixture.json"],src,env)
    summary=json.loads(output.decode().strip().splitlines()[-1])
    summary.update(base=base,categories={k:{"jobs":[a for a in jobs.values() if f[a]],"duties":[c for c,d in duties.items() if d["AcceptClassJobCategory"]==k]} for k,f in categories.items()})
    (HERE/"verified.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf8")
    print({k:v for k,v in summary.items() if k!="categories"})
