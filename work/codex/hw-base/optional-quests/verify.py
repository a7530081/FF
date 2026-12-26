"""Rebuild the new book, then test it both alone and with the prior 1,411 quest definitions."""
import argparse
from collections import Counter
import hashlib
import io
import os
import subprocess
import tempfile
import zipfile
from project import HERE, WORK, ROOT, build, read, write, module
import json
from pathlib import Path

HANDOFF=WORK/"expansion-handoff"
def run(args,cwd,env=None):
    result=subprocess.run(list(map(str,args)),cwd=cwd,env=env,capture_output=True)
    if result.returncode:
        raise RuntimeError((result.stdout+result.stderr).decode("utf8","replace")[-2000:])
    return result.stdout

def baseline(tree,base):
    # Use the same committed quest source as playable, even during concurrent host edits.
    isolated=tree/"arr-source"
    rel="data/original-client/quests/definitions-e25d.json"
    (isolated/rel).parent.mkdir(parents=True,exist_ok=True)
    (isolated/rel).write_bytes(run(["git","show",base+":"+rel],ROOT))
    target=isolated/"work/codex/arr.json"
    target.parent.mkdir(parents=True,exist_ok=True)
    arr=module("arr_project",HANDOFF/"arr-catalog/project.py").project(isolated,target)
    (tree/"arr.json").write_bytes(target.read_bytes())
    published=json.loads(run(["git","show",base+":data/original-client/quests/playable.json"],ROOT))
    active={q["questId"]:q for q in published["quests"]}
    prior=[active.get(q["questId"],q) for q in arr["quests"]]
    prior+=read(HANDOFF/"arr-catalog-521/additions.json")["quests"]
    for tag in ("hw","sb","shb","ew","dt"):
        for patch in sorted((WORK/f"{tag}-base").glob("*definitions*/*definitions.patch")):
            run(["git","apply",patch],tree)
            paths=[l[6:] for l in patch.read_text(encoding="utf8").splitlines() if l.startswith("+++ b/data/original-client/quests/proposals/")]
            file,=paths
            prior+=read(tree/file)["quests"]
    job=HANDOFF/"job-quests/job-quests.patch"
    run(["git","apply",job],tree)
    prior+=read(tree/"data/original-client/quests/proposals/new-job-definitions.json")["quests"]
    assert len(prior)==1411==len({r["questId"] for r in prior})
    return prior,published["aliases"]

def main(export=None):
    if export:
        export=Path(export).resolve()
        if export.exists() or export.suffix!=".json" or HERE not in export.parents or not export.parent.is_dir():
            raise ValueError("choose a new .json path under this optional-quests folder")
    doc,records,excluded=build()
    assert len(doc["quests"])==len(records)==621
    base=run(["git","rev-parse","870d82a"],ROOT).decode().strip()
    with tempfile.TemporaryDirectory(dir=HERE) as td:
        tree=Path(td);run(["git","init","--quiet"],tree)
        prior,aliases=baseline(tree,base)
        previous={r["questId"] for r in prior}
        assert set(excluded)<=previous and not (previous & records.keys())
        with zipfile.ZipFile(io.BytesIO(run(["git","archive","--format=zip",base,"src/Reimagined.Runs"],ROOT))) as z:z.extractall(tree)
        single=tree/"optional.json";whole=tree/"combined.json"
        write(single,doc);write(whole,dict(registered=False,aliases=aliases,quests=prior+doc["quests"]))
        probe=tree/"probe";probe.mkdir()
        (probe/"probe.csproj").write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/><Compile Include="'+(HERE/"Check.cs").as_posix()+'" Link="Program.cs"/></ItemGroup></Project>',encoding="utf8")
        cfg=tree/"offline.config";cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>')
        sdk=ROOT/"work/engine_route/dotnet/dotnet.exe"
        env=os.environ|dict(DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"),NUGET_PACKAGES=str(tree/"packages"),DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_NOLOGO="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
        run([sdk,"restore","--configfile",cfg,"--disable-build-servers"],probe,env)
        result=json.loads(run([sdk,"run","--no-restore","--disable-build-servers","-p:UseSharedCompilation=false","--",single,whole],probe,env).decode("utf8").splitlines()[-1])
        digest=hashlib.sha256(single.read_bytes()).hexdigest()
    write(HERE/"inventory.json",dict(excluded=excluded,new=records))
    report=dict(base=base,nativeNamed=len(records)+len(excluded),excluded=len(excluded),projected=len(records),
                byGroup=Counter(v["group"] for v in records.values()),byRewardType=Counter(v["nativeRewardType"] for v in records.values()),
                stages=Counter(s["type"] for q in doc["quests"] for s in q["steps"]),openReasons=Counter(k for r in records.values() for k in r["open"]),
                projectedSha256=digest,replay=result)
    (HERE/"verified.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    if export:
        with export.open("x",encoding="utf8") as f:json.dump(doc,f,ensure_ascii=False,separators=(",",":"));f.write("\n")
    print(report)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--export");main(p.parse_args().export)
