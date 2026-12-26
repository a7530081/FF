"""Apply the uninstalled proposal to a private checkout, compile the host and replay its in-process request interface."""
import json, os, shutil, subprocess, sys, tempfile, zipfile, io
from pathlib import Path
from make_patch import BASE, HERE, ROOT, build
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/"work/codex/hw-base/optional-quests"))
from project import module
full=module("all_named_inputs",HERE.parent/"full-named-catalog/verify.py")
run=full.run

def main():
    build()
    with tempfile.TemporaryDirectory(dir=HERE) as temp:
        tree=Path(temp)
        combined=tree/"combined";combined.mkdir()
        candidate,source,ledger,report=full.compose(combined)
        assert report["nativeNamed"]==5239
        files=["src/Reimagined.Runs","src/Reimagined.Geometry","src/Reimagined.Combat","src/Reimagined.Server","src/Reimagined.OriginalFront",
               "data/jobs","data/original-client/items","data/original-client/charamake-tc.json"]
        archive=run(["git","archive","--format=zip",BASE,*files],ROOT)
        with zipfile.ZipFile(io.BytesIO(archive)) as z:z.extractall(tree)
        run(["git","init","--quiet"],tree)
        assert run(["git","apply","--numstat",HERE/"admission.patch"],tree).decode().strip().split("\t")[1:]==["0","src/Reimagined.Runs/QuestCatalogAdmission.cs"]
        run(["git","apply","--check",HERE/"admission.patch"],tree)
        run(["git","apply",HERE/"admission.patch"],tree)
        # Current host and earlier merged book use the same approved rows and sibling experience table.
        actual=run(["git","show",BASE+":data/original-client/quests/playable.json"],ROOT)
        assert json.loads(actual)==json.loads((source/"playable.json").read_bytes())
        assert run(["git","show",BASE+":data/original-client/quests/quest-exp.json"],ROOT)==(source/"quest-exp.json").read_bytes()
        # Use the host's trusted path, not an arbitrary candidate, as the sole active catalog.
        published=tree/"data/original-client/quests";published.mkdir(parents=True,exist_ok=True)
        (published/"playable.json").write_bytes(actual)
        shutil.copy(source/"quest-exp.json",published/"quest-exp.json")
        probe=tree/"probe";probe.mkdir()
        shutil.copy(HERE/"Check.cs",probe/"Program.cs")
        (probe/"probe.csproj").write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><ImplicitUsings>enable</ImplicitUsings><Nullable>enable</Nullable></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.OriginalFront/Reimagined.OriginalFront.csproj"/></ItemGroup></Project>',encoding="utf8")
        cfg=tree/"offline.config";cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>')
        sdk=ROOT/"work/engine_route/dotnet/dotnet.exe"
        env=os.environ|dict(DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"),NUGET_PACKAGES=str(tree/"packages"),DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_NOLOGO="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
        run([sdk,"restore","--configfile",cfg,"--disable-build-servers"],probe,env)
        args=[sdk,"run","--no-restore","--disable-build-servers","-p:UseSharedCompilation=false","--",tree,published/"playable.json",candidate/"catalog.json"]
        result=json.loads(run(args,probe,env).decode("utf8").splitlines()[-1])
    report=dict(base=BASE,nativeNamed=5239,candidateSource=full.BASE,registered=False,replay=result)
    (HERE/"verified.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    print(result)
if __name__=="__main__":main()
