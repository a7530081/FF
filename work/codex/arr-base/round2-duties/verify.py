"""Regenerate each layer and replay QuestRules, DutyCatalog and FieldTerritory in a fresh private checkout."""
import argparse,json,os,shutil,subprocess,sys
from pathlib import Path
from build import HERE,ROOT,ORDER
from fixture import fixture
from terrain.copy import copy_geometry

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("--base",required=True)
    cli.add_argument("--label",required=True)
    args=cli.parse_args()
    if not args.label.isascii() or not args.label.isalnum(): cli.error("simple label required")
    out=HERE/"local"/args.label
    out.mkdir(parents=True,exist_ok=False)
    tree=out/"tree"
    env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(out/"cli"),NUGET_PACKAGES=str(out/"packages"),DOTNET_NOLOGO="1",
             DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1",PYTHONDONTWRITEBYTECODE="1",PYTHONUTF8="1")
    def run(*cmd,cwd=out):
        subprocess.run(list(map(str,cmd)),env=env,cwd=cwd,check=True)
    run("git","clone","--local","--shared","--no-checkout",ROOT,tree)
    run("git","sparse-checkout","set","--no-cone","/src/","/data/original-client/duties/","/data/original-client/quests/definitions-e25d.json",cwd=tree)
    run("git","checkout","--detach",args.base,cwd=tree)
    if not (HERE/"local/rebuilt").is_dir():
        py=sys.executable
        obs=out/"observations.json"
        run(py,"-B",HERE.parent/"15-duty-coverage/observations.py","--root",ROOT,"--output",obs)
        run(py,"-B",ROOT/"work/lane-duty/tools/build_duties.py","--source",ROOT,"--arr-coverage","--observations",obs,"--output",HERE/"local/rebuilt")
    for cfc in ORDER:
        run(sys.executable,"-B",HERE/"apply.py",tree,cfc)
        generated=json.loads((HERE/"local/rebuilt"/f"cfc-{cfc}.json").read_bytes())
        patched=json.loads((tree/f"data/original-client/duties/cfc-{cfc}.json").read_bytes())
        from build import normalize_source
        normalize_source(generated)
        if patched!=generated: raise ValueError(f"native candidate changed: {cfc}")
    run("git","apply","--ignore-space-change",HERE/"result-rule/result-rule.patch",cwd=tree)
    fixture(tree)
    copy_geometry(ROOT,tree)
    sdk=ROOT/"work/engine_route/dotnet/dotnet.exe"
    config=out/"NuGet.Config"
    config.write_text("<configuration><packageSources><clear /></packageSources></configuration>")
    for folder,project in (("replay","Replay"),("terrain","Terrain"),("result-rule","Result"),("titan","Titan")):
        d=tree/folder
        d.mkdir()
        for file in (HERE/folder).iterdir():
            if file.suffix in (".csproj",".cs"):shutil.copyfile(file,d/file.name)
        run(sdk,"restore",d,"--configfile",config,"--disable-build-servers","-p:NuGetAudit=false",cwd=tree)
        run(sdk,"run","--project",d,"--no-restore","--disable-build-servers","-p:UseSharedCompilation=false","--",tree,cwd=tree)
if __name__=="__main__":
    main()
