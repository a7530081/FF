import io,json,os,subprocess,sys,zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
from generate import HERE,ROOT,build
def run(cmd,cwd,env=None):
    p=subprocess.run(list(map(str,cmd)),cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    if p.returncode:raise RuntimeError(p.stdout.decode("utf8","replace")[-2000:])
    return p.stdout.decode("utf8").strip()
base=run(["git","rev-parse","origin/main"],ROOT)
jobs,quests=build()
with TemporaryDirectory(dir=HERE) as td:
    tree=Path(td)
    run(["git","init","-q"],tree)
    archive=subprocess.check_output(["git","archive","--format=zip",base,"src/Reimagined.Runs"],cwd=ROOT)
    with zipfile.ZipFile(io.BytesIO(archive)) as z:z.extractall(tree)
    for patch in (HERE.parent/"job-quests/job-quests.patch",HERE/"eligibility.patch"):
        run(["git","apply",patch],tree)
    native=tree/"native.json";native.write_text(json.dumps(dict(jobs=jobs,quests=quests),ensure_ascii=False),encoding="utf8")
    probe=tree/"probe";probe.mkdir();(probe/"Program.cs").write_bytes((HERE/"Checks.cs").read_bytes())
    cs=probe/"Check.csproj";cs.write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>',encoding="utf8")
    cfg=probe/"NuGet.Config";cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>',encoding="utf8")
    sdk=ROOT/"work/engine_route/dotnet/dotnet.exe"
    env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"),NUGET_PACKAGES=str(tree/"nuget"),DOTNET_NOLOGO="1",DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
    run([sdk,"restore","--configfile",cfg,"--disable-build-servers"],probe,env)
    result=run([sdk,"run","--no-restore","--disable-build-servers","-p:UseSharedCompilation=false","--",tree/"data/original-client/quests/proposals/new-job-definitions.json",native],probe,env)
    print(json.dumps(dict(base=base,quests=len(quests),jobs=len(jobs),secondaryConditions=sum(bool(r["secondaryCategory"] or r["secondaryLevel"]) for r in quests),explicitRequired=sum(bool(r["required"]) for r in quests),result=result),indent=2))
