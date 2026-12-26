"""Apply the eight Task 21 patches to one local sparse checkout, then check the composed tree."""
import argparse, hashlib, importlib.util, json, os, re, shutil, subprocess, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
PACKS=HERE.parent
ROOT=HERE.parents[3]
ORDER=[("housing","rules"),("gold-saucer","rules"),("shops","shops"),("teleport","teleport"),
       ("mounts","mounts"),("crafting","crafting"),("repair","rules"),("gathering","gathering")]
FIXTURES=["work/e25c/out/playable-before-e25c.json","work/e25d/out/playable-before-e25d.json","work/e24/quest-tools/out/playable.installed-before-e24.json","work/quest-data/cache/records.json"]
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--base",required=True)
    parser.add_argument("--label",required=True)
    parser.add_argument("--variant",choices=["original","default-off"],default="original",
                        help="choose the three mutually exclusive shop, teleport and mount proposals")
    args=parser.parse_args()
    if not re.fullmatch("[a-zA-Z0-9-]+",args.label):parser.error("simple label required")
    out=HERE/"local"/args.label
    out.mkdir(parents=True,exist_ok=False)
    tree=out/"tree"
    env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(out/"cli"),NUGET_PACKAGES=str(out/"packages"),DOTNET_NOLOGO="1",
             DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1",MSBUILDDISABLENODEREUSE="1",PYTHONDONTWRITEBYTECODE="1",
             PYTHONUTF8="1",REIMAGINED_QUESTS_TMP=str(out/"lane-events/quests"),REIMAGINED_TRAVEL_TMP=str(out/"lane-travel/travel"))
    def run(*cmd,cwd=out):
        p=subprocess.run(list(map(str,cmd)),cwd=cwd,env=env,capture_output=True)
        t=(p.stdout+p.stderr).decode("utf8","replace")
        if p.returncode:raise RuntimeError(t[-4000:])
        return t.strip()
    run("git","clone","--local","--shared","--no-checkout",ROOT,tree)
    patterns=["/src/","/tests/","/config/","/data/","/docs/MASTER-SPEC-V3.1.md","/work/original-client-run/","/work/e15/premerge-scenes/"]
    run("git","sparse-checkout","set","--no-cone",*patterns,cwd=tree)
    run("git","checkout","--detach",args.base,cwd=tree)
    for rel in FIXTURES:
        target=tree/rel
        target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists():shutil.copyfile(ROOT/rel,target)
    report={"variant":args.variant,"base":run("git","rev-parse","HEAD",cwd=tree),"patches":{},"checks":{}}
    for package,stem in ORDER:
        patch=PACKS/package/(stem+".patch")
        if args.variant=="default-off" and package in ("shops","teleport","mounts"):
            patch=HERE/"default-off"/(package+".patch")
        for extra in (["--check"],[]):
            run("git","apply","--ignore-space-change","--whitespace=nowarn",*extra,patch,cwd=tree)
        report["patches"][package]=hashlib.sha256(patch.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
    for package,module,method in [("housing","housing","export"),("gold-saucer","saucer","build"),("repair","repair","export")]:
        folder=out/package
        (folder/"checks").mkdir(parents=True)
        spec=importlib.util.spec_from_file_location("native_"+module,PACKS/package/"extract.py")
        extractor=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(extractor)
        extractor.HERE=folder
        from contextlib import redirect_stdout
        with (folder/"native.json").open("w",encoding="utf8") as stream, redirect_stdout(stream):
            getattr(extractor,method)()
        for source in (tree/(module+".py"),PACKS/package/"check.py"):
            shutil.copyfile(source,folder/"checks"/source.name)
        report["checks"][package]=run(sys.executable,"-B","check.py",cwd=folder/"checks")
    # Run the published pet control on the same front sources that are in the private checkout.
    folder=out/"minions"
    folder.mkdir()
    shutil.copyfile(PACKS/"mounts/sample.json",folder/"sample.json")
    check=(PACKS/"mounts/check-minions.py").read_text("utf8").replace('HERE/"local/work/original-client-run"',repr(str(tree/"work/original-client-run")))
    (folder/"check.py").write_text(check,encoding="utf8")
    report["checks"]["minions"]=run(sys.executable,"-B","check.py",cwd=folder)
    config=out/"NuGet.Config"
    config.write_text("<configuration><packageSources><clear/></packageSources></configuration>")
    sdk=ROOT/"work/engine_route/dotnet/dotnet.exe"
    for suite,fixture in [("Quests",None),("Travel",None),("Crafting","crafting"),("Gathering","gathering")]:
        project=tree/f"tests/Reimagined.{suite}.Checks"
        run(sdk,"restore",project,"--configfile",config,"--disable-build-servers","-p:NuGetAudit=false",cwd=tree)
        cmd=[sdk,"run","--project",project,"--no-restore","--disable-build-servers","-p:UseSharedCompilation=false"]
        if fixture:cmd+=["--",PACKS/fixture/"sample.json"]
        t=run(*cmd,cwd=tree)
        (out/(suite+".log")).write_text(t,encoding="utf8")
        summary=t.splitlines()[-1]
        totals=re.fullmatch(r".+ CHECKS (\d+)/(\d+)",summary)
        minimum={"Quests":56,"Travel":32,"Crafting":9,"Gathering":14}[suite]
        if not totals or totals[1]!=totals[2] or int(totals[1])<minimum:
            raise RuntimeError(f"{suite} did not run its expected checks: {summary}")
        report["checks"][suite]=summary
    (out/"results.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(report["checks"])
if __name__=="__main__":
    main()
