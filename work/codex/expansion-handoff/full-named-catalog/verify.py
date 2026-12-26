"""Assemble local verified books, then replay the official loader and the ordinary progress guards."""
import argparse
from collections import Counter
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import zipfile

HERE=Path(__file__).resolve().parent
HAND=HERE.parent
WORK=HAND.parent
HW=WORK/"hw-base/optional-quests"
sys.dont_write_bytecode=True
sys.path.insert(0,str(HW))
import project as common
from project import read, module, ROOT
harness=module("full_baseline",HW/"verify.py")
run=harness.run
BASE="ce3589b3e6704b378a55754fed7d1473ed0322d7"
FOLDERS=["arr-post","hw-base","sb-base","shb-base","ew-base","dt-base"]

def write(path,data):
    path.write_bytes((json.dumps(data,ensure_ascii=False,separators=(",",":"))+"\n").encode("utf8"))

def compose(tree):
    run(["git","init","--quiet"],tree)
    prior,aliases=harness.baseline(tree,BASE)
    assert len(prior)==1411
    location="data/original-client/quests/"
    shipped=json.loads(run(["git","show",BASE+":"+location+"playable.json"],ROOT))
    exp=run(["git","show",BASE+":"+location+"quest-exp.json"],ROOT)
    assert aliases==shipped["aliases"]
    main=prior[:1258];jobs=prior[1258:]
    assert {q["questId"] for q in jobs}=={r["quest"] for r in read(HAND/"job-quests/scope.json")}
    for patch in [HAND/"solo-entry-progress/source-steps.patch",HAND/"job-battle-steps/job-battle.patch"]:
        run(["git","apply",patch],tree)
    solo_dir=tree/"tools/solo-source-quest-steps"
    solo=module("named_solo_guard",solo_dir/"entrance_projection.py")
    solo_data=read(solo_dir/"entries.json")
    guarded=[dict(quest=int(q),sequence=v["sequence"],actor=v["actor"]) for q,v in solo_data.items()]
    main=solo.project_entrances(dict(quests=main),enabled=True)["quests"]
    battle=tree/"proposals/job-battle-steps"
    job_guard=module("named_battle_guard",battle/"rule.py")
    bindings={int(k):v for k,v in read(battle/"bindings.json").items()}
    jobs=job_guard.protect(dict(quests=jobs),bindings,enabled=True)["quests"]
    guarded += [dict(quest=q,sequence=b["sequence"],actor=next(iter(b["targets"]),-2)) for q,b in bindings.items()]
    all_rows=main+jobs
    indexed={q["questId"]:q for q in all_rows}
    assert all(indexed[r["questId"]]==r for r in shipped["quests"])
    # Import only build functions. Each generator runs its own native comparison; no nested SDK test.
    arr=module("named_arr",WORK/"arr-post/optional-quests/project.py")
    sb=module("named_sb",WORK/"sb-base/optional-quests/verify.py")
    shb=module("named_shb",WORK/"shb-base/optional-quests/generate.py")
    ew=module("named_ew",WORK/"ew-base/optional-quests/project.py")
    sys.path.insert(0,str(WORK/"dt-base/optional-quests"))
    dt=module("named_dt",WORK/"dt-base/optional-quests/verify.py")
    born={q:(name,ex) for q,(name,ex) in common.scan("Quest",[0,2])}
    groups={}
    optional=set()
    for folder,build in zip(FOLDERS,[arr.build,common.build,sb.stormblood,shb.build,ew.build,dt.dawntrail],strict=True):
        result=build()
        book=result[0]
        source=WORK/folder/"optional-quests"
        listed={int(k) for k in read(source/"inventory.json")["new"]}
        ids={q["questId"] for q in book["quests"]}
        assert book["registered"] is False and len(ids)==len(book["quests"]) and ids==listed
        assert not ids.intersection(indexed) and not ids.intersection(optional)
        assert all(q["enabled"] is False and q["clientEvidenceComplete"] is False for q in book["quests"])
        if folder=="dt-base":
            for q in book["quests"]:
                evidence=q["versionEvidence"]
                assert evidence["questRelease"] is None and evidence["availableBy730"] is None
        groups[folder]=len(ids)
        optional.update(ids)
        all_rows.extend(book["quests"])
    all_ids={r["questId"] for r in all_rows};named={q for q,(n,_) in born.items() if n}
    assert len(all_rows)==len(all_ids) and all_ids<=born.keys()
    assert not (named-all_ids),sorted(named-all_ids)
    extras=sorted(all_ids-named)
    assert all(q in indexed for q in extras),"newly generated out-of-scope row"
    missing_names=[r["questId"] for r in all_rows if r["name"]!=born[r["questId"]][0]]
    assert not missing_names,missing_names
    optional_by_ex=Counter(born[q][1] for q in optional)
    assert all(groups[FOLDERS[i]]==optional_by_ex[i] for i in range(6))
    all_aliases={int(k) for k in aliases}|{q for other in aliases.values() for q in other}
    assert all_aliases<=all_ids
    output=dict(schema=shipped["schema"],registered=False,status="offline-full-named-proposal",
                count=len(all_rows),aliases=aliases,uiVarNibbles=shipped["uiVarNibbles"],quests=all_rows)
    candidate=tree/"export";candidate.mkdir()
    write(candidate/"catalog.json",output);(candidate/"quest-exp.json").write_bytes(exp)
    original=tree/"original";original.mkdir()
    write(original/"playable.json",shipped);(original/"quest-exp.json").write_bytes(exp)
    manifest=tree/"ledger.json"
    write(manifest,dict(native=[[q,born[q][0]] for q in sorted(all_ids)],optional=sorted(optional),guarded=guarded))
    # Compare labels without merging unrelated quests that share a translated name.
    names=Counter(n for n,_ in born.values() if n)
    core_by_ex=Counter(born[q][1] for q in indexed)
    counts=[dict(expansion=i,nativeNamed=sum(bool(n) and e==i for n,e in born.values()),nativeUnnamed=sum(not n and e==i for n,e in born.values()),
                 core=core_by_ex[i],optional=optional_by_ex[i]) for i in range(6)]
    report=dict(base=BASE,counts=counts,nativeNamed=len(named),unnamedNativeRows=sorted(q for q,(n,e) in born.items() if not n),
                existingValidOutsideNamed=extras,uncoveredNamed=[],repeatedTranslatedNames=sum(v>1 for v in names.values()),
                preservedAliases=len(aliases),optionalBooks=groups,dtOptional730Open=groups["dt-base"],dtConfirmedScenarioRows=125,
                dtOtherCoreWithoutScenarioDate=core_by_ex[5]-125,sha256=sha256((candidate/"catalog.json").read_bytes()).hexdigest())
    return candidate,original,manifest,report

def main(export=None):
    if export:
        export=Path(export).resolve()
        if export.parent!=HERE or export.exists():
            raise ValueError("use a new output directory immediately under this proposal")
    with TemporaryDirectory(dir=HERE) as tmp:
        tree=Path(tmp);candidate,original,manifest,report=compose(tree)
        with zipfile.ZipFile(io.BytesIO(run(["git","archive","--format=zip",BASE,"src/Reimagined.Runs"],ROOT))) as z:z.extractall(tree)
        probe=tree/"probe";probe.mkdir()
        shutil.copyfile(HERE/"Check.cs",probe/"Program.cs")
        (probe/"probe.csproj").write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>',encoding="utf8")
        cfg=tree/"offline.config";cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>')
        sdk=ROOT/"work/engine_route/dotnet/dotnet.exe"
        env=os.environ|dict(DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"),NUGET_PACKAGES=str(tree/"packages"),DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_NOLOGO="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
        run([sdk,"restore","--configfile",cfg,"--disable-build-servers"],probe,env)
        out=run([sdk,"run","--no-restore","--disable-build-servers","-p:UseSharedCompilation=false","--",original/"playable.json",candidate/"catalog.json",manifest],probe,env)
        report["replay"]=json.loads(out.decode("utf8").splitlines()[-1])
        print(report["replay"])
        if export:candidate.rename(export)
    (HERE/"verified.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--export-dir");main(p.parse_args().export_dir)
