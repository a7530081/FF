"""Project the Dawntrail candidate book and exercise it with all earlier definitions."""
import argparse
from collections import Counter
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import zipfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1]
HW = WORK/"hw-base/optional-quests"
sys.path.insert(0,str(HW))
from project import build, check_and_project, existing, fields, module, ROOT, rows, scan, write, read

hw = module("heavensward_replay", HW/"verify.py")
BASE = "ce3589b3e6704b378a55754fed7d1473ed0322d7"
sb = module("stormblood_replay", WORK/"sb-base/optional-quests/verify.py")
from versions import audit


def dawntrail():
    status = read(WORK/"dt-base/quest-status.json")
    scope = {r["id"]:r for r in status}
    names = {q:name for q,(name,ex) in scan("Quest",[0,2]) if name and ex==5}
    assert names=={q:r["name"] for q,r in scope.items()} and len(status)==len(names)
    claimed = existing()
    new = sorted(names.keys() - claimed.keys())
    native = rows("Quest",fields(),set(new))
    projected, records = [], {}
    for q in new:
        raw = read(ROOT/f"data/story/quests/quests/{q}.json")
        row = check_and_project(q,raw,native[q])
        assert names[q]==row["name"]
        if "previous" in scope[q]:
            assert scope[q]["previous"]==row["requirements"]["previous"]
        projected.append(row)
        records[q] = dict(group=scope[q]["group"],steps=len(row["steps"]),nativeRewardType=row["nativeItemRewardType"],
                          open=row["openReasons"],unresolved=sum(s["type"]=="unresolved" for s in row["steps"]))
    items = [i for r in projected for k in ("items","optionalItems") for i in r["rewards"][k]]
    item_names = rows("Item",["Name"],{i["itemId"] for i in items})
    assert all(i["name"]==item_names[i["itemId"]]["Name"] for i in items)
    excluded = {q:sorted(claimed[q]) for q in sorted(names.keys() & claimed.keys())}
    # Re-read just four prerequisite columns for excluded job quests in the same expansion.
    refs = {q:native[q] for q in records}
    refs.update(rows("Quest",["PreviousQuestJoin",*[f"PreviousQuest[{i}]" for i in range(3)]],set(excluded)))
    release = audit(refs,records)
    for r in projected:
        r["versionEvidence"]=records[r["questId"]]["versionEvidence"]
    return dict(registered=False,scope="expansion-5-release-by-7.3-unverified",count=len(projected),quests=projected),records,excluded,release


def main(static=False, export=None):
    if export is not None:
        export = Path(export).resolve()
        if export.parent != HERE or export.suffix != ".json" or export.exists():
            raise ValueError("choose an unused JSON filename in this package")
    doc, records, excluded, release = dawntrail()
    hw_ids = set(map(int,read(HW/"inventory.json")["new"]))
    assert not hw_ids.intersection(records) and not hw_ids.intersection(excluded)
    print(f"native named {len(records)+len(excluded)}, new {len(records)}, existing {len(excluded)}", flush=True)
    if static:
        return
    with TemporaryDirectory(dir=HERE) as td:
        tree = Path(td)
        hw.run(["git","init","--quiet"],tree)
        prior, aliases = hw.baseline(tree,BASE)
        prev = {r["questId"] for r in prior}
        assert not (prev & records.keys()) and set(excluded) <= prev
        hw_book, hw_records, _ = build()
        assert set(hw_records)==hw_ids and not (hw_ids & prev)
        sb_book, sb_records, _ = sb.stormblood()
        assert not (set(sb_records) & (hw_ids | prev | set(records))) and len(sb_records)==535
        previous = prior + hw_book["quests"] + sb_book["quests"]
        assert len(previous)==2567
        archive = hw.run(["git","archive","--format=zip",BASE,"src/Reimagined.Runs"],ROOT)
        with zipfile.ZipFile(io.BytesIO(archive)) as z:
            z.extractall(tree)
        single, combined = tree/"optional.json", tree/"combined.json"
        write(single, doc)
        write(combined,dict(registered=False,aliases=aliases,quests=previous+doc["quests"]))
        probe = tree/"probe"
        probe.mkdir()
        (probe/"Program.cs").write_bytes((HW/"Check.cs").read_bytes())
        project = probe/"Replay.csproj"
        project.write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>')
        config = tree/"offline.config"
        config.write_text("<configuration><packageSources><clear/></packageSources></configuration>")
        sdk = ROOT/"work/engine_route/dotnet/dotnet.exe"
        env = dict(os.environ, DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"),NUGET_PACKAGES=str(tree/"packages"),
                   DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_NOLOGO="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
        hw.run([sdk,"restore",project,"--configfile",config,"--disable-build-servers","-p:NuGetAudit=false"],tree,env)
        output = hw.run([sdk,"run","--project",project,"--no-restore","--disable-build-servers",
                         "-p:UseSharedCompilation=false","--",single,combined],tree,env)
        replay = json.loads(output.decode("utf8").splitlines()[-1])
        digest = sha256(single.read_bytes()).hexdigest()
        assert replay["tested"]==len(records) and replay["combined"]==len(previous)+len(records)
        if export is not None:
            with export.open("xb") as f:
                f.write(single.read_bytes())
    write(HERE/"inventory.json",dict(excluded=excluded,new=records))
    admitted = [r for r in doc["quests"] if r["versionEvidence"]["availableBy730"] is True]
    assert not admitted
    write(HERE/"confirmed-through-730.json",dict(registered=False,count=len(admitted),quests=admitted))
    report = dict(base=BASE, nativeNamed=len(records)+len(excluded), excluded=len(excluded), projected=len(records),
                  priorBooks=len(previous), stages=Counter(s["type"] for r in doc["quests"] for s in r["steps"]),
                  groups=Counter(r["group"] for r in records.values()),
                  rewardTypes=Counter(r["nativeRewardType"] for r in records.values()),
                  openReasons=Counter(k for r in records.values() for k in r["open"]),
                  release=release,projectedSha256=digest,replay=replay)
    (HERE/"verified.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    print(report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--static", action="store_true")
    parser.add_argument("--export")
    opts = parser.parse_args()
    main(opts.static, opts.export)

