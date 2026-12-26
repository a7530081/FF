"""Run the full loader and two kinds of kill controls in one temporary local project."""
import hashlib,io,json,os,subprocess,zipfile
from tempfile import TemporaryDirectory
from pathlib import Path
from project import project
from audit import HERE,ROOT,SOURCE,build,read
def run(args,cwd,env=None):
    p=subprocess.run(list(map(str,args)),cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    if p.returncode:raise RuntimeError(p.stdout.decode("utf8","replace")[-2400:])
    return p.stdout.decode("utf8").strip()
base=run(["git","rev-parse","origin/main"],ROOT)
delta=build();assert json.loads(json.dumps(delta))==read(HERE/"delta.json")
orig=read(SOURCE)["quests"]
with TemporaryDirectory(dir=HERE) as td:
    tree=Path(td)
    path=tree/"full.json";doc=project(ROOT,path);assert len(doc["quests"])==518
    for before,after in zip(orig,doc["quests"]):
        assert before["questId"]==after["questId"] and len(before["steps"])==len(after["steps"])
        assert {k:v for k,v in before.items() if k not in ("steps","enabled")}=={k:v for k,v in after.items() if k not in ("steps","enabled")}
        for old,new in zip(before["steps"],after["steps"]):
            if (before["questId"],old["seq"]) in {(r["quest"],r["seq"]) for r in delta["stages"]}:
                assert old["kills"]==new["unresolvedKillEvidence"]["originalKills"] and new["type"]=="unresolved" and new["kills"]==[]
            else:assert new==old
    prior=HERE.parent/"arr-kill-load"
    run(["git","init","-q"],tree);run(["git","apply",prior/"six-quests.patch"],tree)
    six=read(tree/"data/original-client/quests/proposals/arr-six-kill-definitions.json")
    lookup={q["questId"]:q for q in doc["quests"]}
    for q in six["quests"]:
        for old,new in zip(q["steps"],lookup[q["questId"]]["steps"]):
            if old["type"]=="unresolved":assert new["type"]=="unresolved" and old["unresolvedKillEvidence"]["originalKills"]==new["unresolvedKillEvidence"]["originalKills"]
            else:assert old==new
    archive=subprocess.check_output(["git","archive","--format=zip",base,"src/Reimagined.Runs"],cwd=ROOT)
    with zipfile.ZipFile(io.BytesIO(archive)) as z:z.extractall(tree)
    probe=tree/"probe";probe.mkdir();(probe/"Program.cs").write_bytes((HERE/"Checks.cs").read_bytes())
    cs=probe/"Probe.csproj";cs.write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>',encoding="utf8")
    cfg=probe/"NuGet.Config";cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>',encoding="utf8")
    sdk=ROOT/"work/engine_route/dotnet/dotnet.exe";env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"),NUGET_PACKAGES=str(tree/"nuget"),DOTNET_NOLOGO="1",DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
    run([sdk,"restore","--configfile",cfg,"--disable-build-servers"],probe,env)
    out=run([sdk,"run","--no-restore","--disable-build-servers","-p:UseSharedCompilation=false","--",path,HERE/"delta.json"],probe,env)
    print(json.dumps(dict(base=base,definitions=len(orig),blockedQuests=len({r["quest"] for r in delta["stages"]}),heldStages=len(delta["stages"]),projectionSha256=hashlib.sha256(path.read_bytes()).hexdigest(),result=out),indent=2))
