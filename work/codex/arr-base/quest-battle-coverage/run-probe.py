"""Build and run only the offline domain probe in a prepared B2 checkout."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("checkout",type=Path)
a=p.parse_args()
tree=a.checkout.resolve(strict=True)
if not tree.is_relative_to(HERE) or not (tree/"b2-base.json").is_file():p.error("Private B2 checkout required")
out=tree/"probe"
out.mkdir(exist_ok=False)
shutil.copyfile(HERE/"RuleProbe.cs",out/"Program.cs")
(out/"probe.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings><Nullable>enable</Nullable></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>""",encoding="utf8")
cfg=out/"NuGet.Config"
cfg.write_text("<configuration><packageSources><clear/></packageSources></configuration>",encoding="utf8")
tmp=out/"tmp";tmp.mkdir()
env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(out/"cli"),NUGET_PACKAGES=str(out/"nuget"),TEMP=str(tmp),TMP=str(tmp),
         DOTNET_NOLOGO="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1",DOTNET_CLI_TELEMETRY_OPTOUT="1",MSBUILDDISABLENODEREUSE="1",MSBuildEnableWorkloadResolver="false")
sdk=ROOT/"work/engine_route/dotnet/dotnet.exe"
subprocess.run([sdk,"build",out/"probe.csproj","--configfile",cfg,"--artifacts-path",tree/"probe-art","-c","Release","-m:1","--disable-build-servers","-p:UseSharedCompilation=false"],cwd=tree,check=True,env=env)
subprocess.run([sdk,tree/"probe-art/bin/probe/release/probe.dll",tree,tree/"rule-probe.json"],cwd=tree,check=True,env=env)
