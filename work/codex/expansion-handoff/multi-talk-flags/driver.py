"""Small offline builder used by the supplemental, unregistered contact rules."""
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import zipfile

WORK=Path(__file__).resolve().parents[2]
ROOT=WORK.parents[1]
SDK=ROOT/"work/engine_route/dotnet/dotnet.exe"
BOOK=Path("data/original-client/quests")


def patch(here,dest,template,rows):
    body=(here/template).read_text(encoding="utf8")
    assert body.count("{{ROWS}}")==1
    source=body.replace("{{ROWS}}","\n".join(rows)).rstrip().splitlines()
    p="src/Reimagined.Runs/"+template.split(".")[0]+".cs"
    text="\n".join([f"diff --git a/{p} b/{p}","new file mode 100644","--- /dev/null","+++ b/"+p,
                    f"@@ -0,0 +1,{len(source)} @@",*["+"+s for s in source]])+"\n"
    path=here/dest
    if path.is_file():
        assert path.read_text(encoding="utf8")==text,"patch drift"
    else:
        path.write_text(text,encoding="utf8",newline="\n")
    return path


def replay(here,base,patches,setup,extra=()):
    with TemporaryDirectory(dir=here) as loc:
        tree=Path(loc)
        env={k:v for k,v in os.environ.items() if not k.startswith("OF_")}
        env.update(GIT_CEILING_DIRECTORIES=str(here),DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"),NUGET_PACKAGES=str(tree/"packages"),
                   DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_NOLOGO="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
        def invoke(cmd,where=tree):
            res=subprocess.run(cmd,cwd=where,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            if res.returncode:
                raise RuntimeError(res.stdout.decode("utf8",errors="replace")[-1700:])
            return res.stdout
        with zipfile.ZipFile(io.BytesIO(invoke(["git","archive","--format=zip",base,"src/Reimagined.Runs",*extra],ROOT))) as z:
            z.extractall(tree)
        for file in patches:
            for flags in (["--check"],[]):
                invoke(["git","apply","--no-index",*flags,file])
        setup(tree)
        probe=tree/"probe"
        probe.mkdir()
        shutil.copyfile(here/"Probe.cs",probe/"Program.cs")
        (probe/"probe.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk">
          <PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><ImplicitUsings>enable</ImplicitUsings></PropertyGroup>
          <ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup>
        </Project>""",encoding="utf8")
        config=tree/"offline.config"
        config.write_text("<configuration><packageSources><clear/></packageSources></configuration>",encoding="utf8")
        invoke([SDK,"restore","--configfile",config,"--disable-build-servers"],probe)
        invoke([SDK,"build","--disable-build-servers","--no-restore","-p:UseSharedCompilation=false"],probe)
        return json.loads(invoke([SDK,probe/"bin/Debug/net8.0/probe.dll"]).decode().splitlines()[-1])
