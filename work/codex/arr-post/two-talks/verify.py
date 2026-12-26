"""Export clean copies, replay only the two observed stages. No host registration."""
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
WORK=HERE.parents[1]
ROOT=WORK.parents[1]
BASE="76090983f1bfc847c9e014bab69501b44d3518d7"
SDK=ROOT/"work/engine_route/dotnet/dotnet.exe"
BOOK=Path("data/original-client/quests")
sys.path.insert(0,str(WORK/"expansion-handoff/arr-catalog"))
import project


def run(tree):
    env={k:v for k,v in os.environ.items() if not k.startswith("OF_")}
    env.update(GIT_CEILING_DIRECTORIES=str(HERE),DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"),NUGET_PACKAGES=str(tree/"packages"),
               DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_NOLOGO="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
    def invoke(cmd,where=tree):
        res=subprocess.run(cmd,cwd=where,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        if res.returncode:
            raise RuntimeError(res.stdout.decode("utf8",errors="replace")[-1550:])
        return res.stdout
    with zipfile.ZipFile(io.BytesIO(invoke(["git","archive","--format=zip",BASE,"src/Reimagined.Runs",
                       BOOK/"quest-exp.json"],ROOT))) as z:
        z.extractall(tree)
    proof=json.loads((WORK/"expansion-handoff/multi-talk-evidence/verified.json").read_bytes())["results"]["65855"]
    assert (proof["seq"],proof["next"])==(2,3)
    assert [(p["npc"],p["level"],p["layout"]["Territory"],p["sceneCandidates"],p["counter"]) for p in proof["people"]]==[
        (1002686,4037153,135,[3],"UI8AL"),(1002713,4104708,135,[4],"UI8BH")]
    q,=[q for q in project.project(ROOT,tree/"projected.json")["quests"] if q["questId"]==65855]
    missing=[s["seq"] for s in q["steps"] if s.get("unresolvedKillEvidence")]
    assert missing==[3,4,5]
    (tree/BOOK/"check.json").write_text(json.dumps(dict(registered=False,quests=[q])),encoding="utf8")
    for patch in (HERE.parent/"three-talks/three.patch",HERE/"pair.patch"):
        for extra in (["--check"],[]):
            invoke(["git","apply","--no-index",*extra,patch])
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
    return dict(base=BASE,live=False,serviceRun=False,registered=False,quest=65855,replay=result,
                unresolvedInProjection=missing,unplayed=[3,4,5,6])


if __name__=="__main__":
    with TemporaryDirectory(dir=HERE) as tmp:
        data=run(Path(tmp))
    (HERE/"verified.json").write_text(json.dumps(data,indent=2)+"\n",encoding="utf8",newline="\n")
    print(data)
