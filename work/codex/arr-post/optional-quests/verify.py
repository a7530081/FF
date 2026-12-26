"""Reuse the audited common catalog and official offline test fixture without writing to another edition."""
import argparse
from collections import Counter
import hashlib,io,json,os,subprocess,tempfile,zipfile,sys
from pathlib import Path
from project import HERE,WORK,ROOT,build,read,load,shared

def test(export=None):
    if export:
        export=Path(export).resolve()
        if export.exists() or export.suffix!=".json" or HERE not in export.parents or not export.parent.is_dir():
            raise ValueError("specify a new JSON file inside arr-post/optional-quests")
    common=WORK/"hw-base/optional-quests"
    # The common baseline is a pure reader of prior proposals and writes only into the given temporary tree.
    saved=sys.modules["project"]
    try:
        sys.modules["project"]=shared
        harness=load("hw_optional_harness",common/"verify.py")
    finally:
        sys.modules["project"]=saved
    doc,records,excluded,scope=build()
    base="870d82a51661b860d715dbdb10ec96b18753f7b2"
    with tempfile.TemporaryDirectory(dir=HERE) as td:
        tree=Path(td);run=harness.run
        run(["git","init","--quiet"],tree)
        prior,aliases=harness.baseline(tree,base)
        priorids={r["questId"] for r in prior}
        assert len(priorids)==1411 and priorids.isdisjoint(records) and set(excluded)<=priorids
        single=tree/"optional.json";combo=tree/"combined.json"
        shared.write(single,doc);shared.write(combo,dict(registered=False,quests=prior+doc["quests"],aliases=aliases))
        with zipfile.ZipFile(io.BytesIO(run(["git","archive","--format=zip",base,"src/Reimagined.Runs"],ROOT))) as z:z.extractall(tree)
        probe=tree/"probe";probe.mkdir()
        (probe/"probe.csproj").write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/><Compile Include="'+(common/"Check.cs").as_posix()+'" Link="Program.cs"/></ItemGroup></Project>')
        cfg=tree/"offline.config";cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>')
        sdk=ROOT/"work/engine_route/dotnet/dotnet.exe";env=os.environ|dict(DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=td,NUGET_PACKAGES=str(tree/"nuget"),DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_NOLOGO="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
        run([sdk,"restore","--configfile",cfg,"--disable-build-servers"],probe,env)
        report=json.loads(run([sdk,"run","--no-restore","--disable-build-servers","-p:UseSharedCompilation=false","--",single,combo],probe,env).decode().splitlines()[-1])
        digest=hashlib.sha256(single.read_bytes()).hexdigest()
    assert report["tested"]==len(records) and report["combined"]==len(records)+len(priorids)
    results=dict(base=base,nativeNamed=len(records)+len(excluded),excluded=len(excluded),new=len(records),scopeEvidence=scope,
                 byNativeGenre=[dict(id=g,name=n,count=c) for (g,n),c in sorted(Counter((v["genre"],v["genreName"]) for v in records.values()).items())],byRewardType=Counter(v["nativeRewardType"] for v in records.values()),
                 stages=Counter(s["type"] for q in doc["quests"] for s in q["steps"]),openReasons=Counter(k for v in records.values() for k in v["open"]),
                 replay=report,projectedSha256=digest)
    shared.write(HERE/"inventory.json",dict(scopeEvidence=scope,excluded=excluded,new=records))
    (HERE/"verified.json").write_text(json.dumps(results,ensure_ascii=False,indent=1)+"\n","utf8")
    if export:
        with export.open("x",encoding="utf8") as f:json.dump(doc,f,ensure_ascii=False,separators=(",",":"));f.write("\n")
    print(results["new"],results["stages"],results["byRewardType"],results["openReasons"],results["replay"])
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--export");test(p.parse_args().export)
