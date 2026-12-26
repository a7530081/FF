"""Cross-check all 33 reviewed definitions; compile the fixed snapshot and main DutyCatalog in isolation."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib,json,os,subprocess,sys
HERE=Path(__file__).resolve().parent
CODEX=HERE.parents[1]
ROOT=CODEX.parents[1]
sys.path.insert(0,str(CODEX/"systems/solo-round2"))
from native import rows
def run(cmd,cwd,env=None):
    p=subprocess.run(list(map(str,cmd)),cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    if p.returncode:raise RuntimeError(p.stdout.decode("utf8","replace")[-2300:])
    return p.stdout.decode("utf8").strip()
base=run(["git","rev-parse","origin/main"],ROOT)
with TemporaryDirectory(dir=HERE) as tmp:
    tree=Path(tmp)
    run(["git","init","-q"],tree)
    for patch in [CODEX/"arr-post/duty-867/cfc-867.patch",HERE.parent/"solo-instances/solo-instances.patch",HERE/"solo-party.patch"]:
        run(["git","apply",patch],tree)
    paths=sorted(tree.rglob("cfc-*.json"))
    files={json.loads(f.read_bytes())["duty"]["cfc"]:f for f in paths}
    assert len(paths)==len(files)==33 and 867 in files
    cfc=rows("ContentFinderCondition",["Content","ContentMemberType","TerritoryType","Name","ClassJobLevelRequired","ClassJobLevelSync"],set(files))
    members=rows("ContentMemberType",["MembersPerParty","PartyCount"],{r["ContentMemberType"] for r in cfc.values()})
    instances=rows("InstanceContent",["ContentFinderCondition","TimeLimitmin"],{r["Content"] for r in cfc.values()})
    terrain=rows("TerritoryType",["ContentFinderCondition"],{r["TerritoryType"] for r in cfc.values()})
    for n,f in files.items():
        d=json.loads(f.read_bytes());duty=d["duty"];r=cfc[n]
        assert members[r["ContentMemberType"]]=={"MembersPerParty":1,"PartyCount":1}
        instance=r["Content"];zone=r["TerritoryType"]
        assert d.get("instanceContent",duty.get("instanceContentRow"))==instance
        assert instances[instance]["ContentFinderCondition"]==terrain[zone]["ContentFinderCondition"]==n
        assert (zone,r["Name"],instances[instance]["TimeLimitmin"],r["ClassJobLevelRequired"],r["ClassJobLevelSync"],1)==tuple(duty[k] for k in ("territoryType","tcName","timeLimitMin","levelRequired","levelSync","totalPlayers"))
    (tree/"index.json").write_text(json.dumps({"duties":[{"file":str(f.relative_to(tree))} for f in paths]}),encoding="utf8")
    src=tree/"src/Reimagined.Runs";cs=src/"Probe.csproj"
    tracked="src/Reimagined.Runs/ClientDuties.cs"
    (src/"ClientDuties.cs").write_bytes(subprocess.check_output(["git","show",base+":"+tracked],cwd=ROOT))
    (src/"Program.cs").write_bytes((HERE/"Checks.cs").read_bytes())
    cs.write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><ImplicitUsings>enable</ImplicitUsings><Nullable>enable</Nullable></PropertyGroup></Project>',encoding="utf8")
    cfg=src/"NuGet.Config";cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>',encoding="utf8")
    sdk=ROOT/"work/engine_route/dotnet/dotnet.exe"
    env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"),NUGET_PACKAGES=str(tree/"nuget"),DOTNET_NOLOGO="1",DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
    run([sdk,"restore","--configfile",cfg,"--disable-build-servers"],src,env)
    result=run([sdk,"run","--no-restore","--disable-build-servers","-p:UseSharedCompilation=false","--",tree],src,env)
    print(json.dumps(dict(base=base,sourceBlob=run(["git","rev-parse",base+":"+tracked],ROOT),duties=sorted(files),result=result),indent=2))
