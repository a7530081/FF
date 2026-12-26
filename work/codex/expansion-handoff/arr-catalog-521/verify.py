import hashlib, io, json, os, subprocess, zipfile
from tempfile import TemporaryDirectory
from pathlib import Path
from project import HERE, ROOT, CODEX, IDS, module, read, project, additions
def run(args,cwd,env=None):
    p=subprocess.run(list(map(str,args)),cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    if p.returncode:raise RuntimeError(p.stdout.decode("utf8","replace")[-2400:])
    return p.stdout.decode("utf8").strip()
base=run(["git","rev-parse","origin/main"],ROOT)
assert additions()==read(HERE/"additions.json")
with TemporaryDirectory(dir=HERE) as td:
    tree=Path(td)
    path=tree/"full.json"
    full=project(ROOT,path)
    original=module(HERE.parent/"arr-catalog/project.py","old_arr").project(ROOT,tree/"original.json")
    assert read(path)["quests"][:518]==original["quests"]
    assert {k:v for k,v in full.items() if k not in ("quests","count")}=={k:v for k,v in original.items() if k not in ("quests","count")}
    ids=[q["questId"] for q in full["quests"]]
    assert len(set(ids))==len(ids)==521 and set(ids)=={r["id"] for r in read(CODEX/"arr-base/quest-status.json")}
    assert all(q["enabled"] is False for q in full["quests"]) and not full["registered"]
    archive=subprocess.check_output(["git","archive","--format=zip",base,"src/Reimagined.Runs"],cwd=ROOT)
    with zipfile.ZipFile(io.BytesIO(archive)) as z:z.extractall(tree)
    probe=tree/"probe";probe.mkdir();(probe/"Program.cs").write_bytes((HERE/"Checks.cs").read_bytes())
    cs=probe/"Probe.csproj";cs.write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>',encoding="utf8")
    cfg=probe/"NuGet.Config";cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>',encoding="utf8")
    sdk=ROOT/"work/engine_route/dotnet/dotnet.exe";env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"),NUGET_PACKAGES=str(tree/"nuget"),DOTNET_NOLOGO="1",DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
    run([sdk,"restore","--configfile",cfg,"--disable-build-servers"],probe,env)
    out=run([sdk,"run","--no-restore","--disable-build-servers","-p:UseSharedCompilation=false","--",path,HERE/"additions.json"],probe,env)
    print(json.dumps(dict(base=base,oldDefinitionsEqual=518,allDefinitions=521,extra=sorted(IDS),result=out),indent=2))
