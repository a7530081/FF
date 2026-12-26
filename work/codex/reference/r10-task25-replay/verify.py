"""Rebuild the 14 local review patches in an isolated copy. Do not install or register them."""
import ast
import gzip
import hashlib
import importlib.util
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
W=HERE.parents[1]
ROOT=W.parents[1]
BASE="2272f52d0133ddc7e7bfb77dc4965ec309a88b5c"
SDK=ROOT/"work/engine_route/dotnet/dotnet.exe"
R10=ROOT.parent/"FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10"
BOOK=Path("data/original-client/quests")
CODEX=Path("work/codex")
PATCHES=[
    "expansion-handoff/stable-books/stable.patch",
    "arr-post/ultima-evidence/first-outside.patch",
    "expansion-handoff/quest-link-markers/links.patch",
    "arr-post/waking-sands-doors/observation.patch",
    "arr-post/two-step-zero/zero.patch",
    "arr-post/five-sages/five.patch",
    "arr-post/three-talks/three.patch",
    "hw-base/relic-scene-route/relic-route.patch",
    "hw-base/relic-first-step/relic.patch",
    "hw-base/two-step-trades/trade.patch",
    "hw-base/ordinary-trades/ordinary.patch",
    "hw-base/two-step-scenes/scenes.patch",
    "hw-base/quest-unlocks/effects.patch",
    "expansion-handoff/class-job-identity/identity.patch",
]


def run(args,cwd,env=None):
    p=subprocess.run(list(map(str,args)),cwd=cwd,env=env,capture_output=True)
    if p.returncode:
        raise RuntimeError((p.stdout+p.stderr).decode("utf8","replace")[-2200:])
    return p.stdout


def read(path):
    return json.loads(path.read_bytes())


def source_lines():
    cases={}
    for folder,key in [("arr-post/two-step-zero","source"),("hw-base/two-step-scenes","r10Line")]:
        for i,v in read(W/folder/"cases.json").items():
            line=v["source"]["progress"] if key=="source" else v[key]
            cases[int(i)]=(line,v["name"])
    for i,r in read(W/"arr-post/three-talks/verified.json")["native"].items():
        cases[int(i)]=(r["r10Line"],r["name"])
    for v in read(W/"arr-post/waking-sands-doors/doors.json")["steps"].values():
        key=v["quest"]
        expected=v["line"],v["name"]
        assert cases.setdefault(key,expected)==expected
    found={}
    with gzip.open(R10/"modules/quest_execution/data/quest_progress_execution.jsonl.gz","rt",encoding="utf8") as f:
        for line,text in enumerate(f,1):
            r=json.loads(text)
            k=r["quest_id"]
            if k in cases:
                assert k not in found and cases[k]==(line,r["name_tc"])
                assert r["official_server_progression_verified"] is False
                found[k]=dict(line=line,name=r["name_tc"],steps=len(r["steps"]))
    assert found.keys()==cases.keys()
    return found


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def isolate(tree,env):
    src=Path("src/Reimagined.Runs")
    files=[src,"data/jobs","data/original-client/items","data/original-client/charamake-tc.json",
           BOOK/"quest-exp.json",BOOK/"playable.json",BOOK/"definitions-e25d.json",
           CODEX/"hw-base/optional-quests/project.py",*[CODEX/p for p in PATCHES]]
    with zipfile.ZipFile(io.BytesIO(run(["git","archive","--format=zip",BASE,*files],ROOT))) as z:
        z.extractall(tree)
    unchanged={f:hashlib.sha256(f.read_bytes()).hexdigest() for folder in (tree/src,tree/BOOK)
               for f in folder.rglob("*") if f.is_file()}
    manifest={}
    outputs=set()
    for name in PATCHES:
        path=tree/CODEX/name
        patch=path.read_bytes()
        assert patch==(W/name).read_bytes().replace(b"\r\n",b"\n"),name
        changed=[line[6:].decode("utf8") for line in patch.splitlines() if line.startswith(b"+++ b/")]
        assert changed and not outputs.intersection(changed)
        outputs.update(changed)
        for opts in (["--check"],[]):
            run(["git","apply","--no-index",*opts,path],tree,env)
        manifest[name]=dict(sha256=hashlib.sha256(patch).hexdigest(),targets=changed)
    for f,h in unchanged.items():
        assert hashlib.sha256(f.read_bytes()).hexdigest()==h
    for p in sorted(outputs):
        if p.endswith(".json"):read(tree/p)
        if p.endswith(".py"):ast.parse((tree/p).read_text(encoding="utf8"))
    # Overlapping candidates must remain isolated. 67747 occurs in two proposals.
    assert read(tree/"tools/relic-scene-route/trial/67747.json")["enabled"] is False
    records=read(tree/"tools/two-step-scenes/candidates.json")["quests"]
    assert len(records)==11 and 67747 in {r["questId"] for r in records}
    assert all(q["enabled"] is False for q in records)
    assert len(read(tree/BOOK/"playable.json")["quests"])==187
    return manifest,len(unchanged)


def compile_replay(tree,env):
    # The only test hooks are added to this copy after checking the pristine sources.
    src=tree/"src/Reimagined.Runs"
    shutil.copyfile(W/"expansion-handoff/ultima-turn-in/Fixture.cs",src/"InitialStageFixture.cs")
    shutil.copyfile(W/"hw-base/two-step-scenes/Fixture.cs",src/"PriorFixture.cs")
    five=load("room_five",W/"arr-post/five-sages/verify.py")
    three=load("room_three",W/"arr-post/three-talks/verify.py")
    contacts,_=five.proof(tree)
    five.core.write(tree/"contacts.json",contacts)
    five.core.write(tree/"doors.json",[five.at_doors(tree,f"test-{i}") for i in range(4)])
    doc=read(W/"arr-post/three-talks/verified.json")
    plans={k:v["plan"] for k,v in doc["native"].items()}
    five.core.write(tree/"plans.json",plans)
    arr=five.core.module("cohort_projection",W/"expansion-handoff/arr-catalog/project.py").project(ROOT,tree/"arr.json")
    selected={r["questId"]:r for r in arr["quests"] if str(r["questId"]) in plans}
    for q in read(tree/BOOK/"playable.json")["quests"]:
        if str(q["questId"]) in plans:
            selected[q["questId"]]=q
    assert len(selected)==5
    five.core.write(tree/BOOK/"check.json",dict(registered=False,quests=list(selected.values())))
    cfg=tree/"offline.config"
    cfg.write_text("<configuration><packageSources><clear/></packageSources></configuration>",encoding="utf8")
    report={}
    for suite in ("five-sages","three-talks"):
        probe=tree/suite
        probe.mkdir()
        folder=W/"arr-post"/suite
        shutil.copyfile(folder/"Probe.cs",probe/"Program.cs")
        (probe/"probe.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk">
          <PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><ImplicitUsings>enable</ImplicitUsings></PropertyGroup>
          <ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/>
          <Compile Include="../tools/relic-scene-route/RelicGate.cs" Link="RelicGate.cs"/></ItemGroup>
        </Project>""",encoding="utf8")
        run([SDK,"restore","--configfile",cfg,"--disable-build-servers","-p:NuGetAudit=false"],probe,env)
        run([SDK,"build","--disable-build-servers","--no-restore","-p:UseSharedCompilation=false"],probe,env)
        result=json.loads(run([SDK,probe/"bin/Debug/net8.0/probe.dll"],tree,env).decode().splitlines()[-1])
        assert result==read(folder/"verified.json")["replay"]
        report[suite]=result
    return report


def main():
    with TemporaryDirectory(dir=HERE) as folder:
        tree=Path(folder)
        env={k:v for k,v in os.environ.items() if not k.startswith("OF_")}
        env.update(GIT_CEILING_DIRECTORIES=str(HERE),DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"),NUGET_PACKAGES=str(tree/"packages"),
                   DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_NOLOGO="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
        lines=source_lines()
        manifest,untouched=isolate(tree,env)
        suites=compile_replay(tree,env)
    data=dict(base=BASE,live=False,registered=False,unchangedFiles=untouched,order=manifest,r10=lines,suites=suites)
    (HERE/"verified.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
    print(len(manifest),len(lines),untouched,{s:r["checks"] for s,r in suites.items()})


if __name__=="__main__":
    main()
