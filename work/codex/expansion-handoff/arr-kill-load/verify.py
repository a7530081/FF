from pathlib import Path
from tempfile import TemporaryDirectory
import io,json,os,subprocess,zipfile
from generate import HERE,ROOT,IDS,SOURCE,TARGET,read,save,build
def run(cmd,cwd,env=None):
    p=subprocess.run(list(map(str,cmd)),cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    if p.returncode:raise RuntimeError(p.stdout.decode("utf8","replace")[-1600:])
    return p.stdout.decode("utf8").strip()
base=run(["git","rev-parse","origin/main"],ROOT)
doc,audit=build()
assert json.loads(json.dumps(audit))==read(HERE/"evidence.json")
original={q["questId"]:q for q in read(SOURCE)["quests"] if q["questId"] in IDS}
with TemporaryDirectory(dir=HERE) as td:
    tree=Path(td);run(["git","init","-q"],tree);run(["git","apply",HERE/"six-quests.patch"],tree)
    result=read(tree/TARGET)
    assert result==doc
    baseline=tree/"originals";baseline.mkdir()
    for q in result["quests"]:
        src=original[q["questId"]]
        save(baseline/f"{q['questId']}.json",dict(quests=[src]))
        assert {k:v for k,v in q.items() if k not in ("steps","enabled")}=={k:v for k,v in src.items() if k not in ("steps","enabled")}
        assert len(src["steps"])==len(q["steps"])
        for old,new in zip(src["steps"],q["steps"]):
            if any(k["bnpcNameId"] is None for k in old["kills"]):
                assert old["kills"]==new["unresolvedKillEvidence"]["originalKills"] and new["type"]=="unresolved" and new["kills"]==[]
                assert {k:v for k,v in new.items() if k not in ("kills","type","unresolvedKillEvidence")}=={k:v for k,v in old.items() if k not in ("kills","type")}
            else:assert old==new
    archive=subprocess.check_output(["git","archive","--format=zip",base,"src/Reimagined.Runs"],cwd=ROOT)
    with zipfile.ZipFile(io.BytesIO(archive)) as z:z.extractall(tree)
    probe=tree/"probe";probe.mkdir();(probe/"Program.cs").write_bytes((HERE/"Checks.cs").read_bytes())
    cs=probe/"Probe.csproj";cs.write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>',encoding="utf8")
    cfg=probe/"NuGet.Config";cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>',encoding="utf8")
    sdk=ROOT/"work/engine_route/dotnet/dotnet.exe"
    env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"),NUGET_PACKAGES=str(tree/"nuget"),DOTNET_NOLOGO="1",DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
    run([sdk,"restore","--configfile",cfg,"--disable-build-servers"],probe,env)
    out=run([sdk,"run","--no-restore","--disable-build-servers","-p:UseSharedCompilation=false","--",tree/TARGET,HERE/"evidence.json",baseline],probe,env)
    print(json.dumps(dict(base=base,quests=sorted(IDS),source=SOURCE.name,positiveNewNameBindings=0,result=out),indent=2))
