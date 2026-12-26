from pathlib import Path
from collections import Counter
import gzip, hashlib, io, json, os, shutil, subprocess, sys, tempfile, zipfile
from quote import preview

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
WORK = ROOT / "work/codex"
sys.path.insert(0, str(WORK / "systems/solo-round2"))
from native import rows, SCHEMA
sys.path.insert(0, str(HERE.parent / "quest-experience"))
# Shared comparison harness uses a repository-neutral subprocess and checks its exit status.
from importlib.util import module_from_spec, spec_from_file_location
spec = spec_from_file_location("experience_verify", HERE.parent/"quest-experience/verify.py")
module = module_from_spec(spec)
spec.loader.exec_module(module)
run = module.run

def read(p):
    return json.loads(p.read_bytes())

def write(p, data):
    p.write_text(json.dumps(data, ensure_ascii=False, indent=1)+"\n", encoding="utf8")

def main():
    r10 = SCHEMA.parents[3]/"modules/quest_execution/data/native_fixed_reward_cases.jsonl.gz"
    version = {r["id"]: tag for tag in ("arr","hw","sb","shb","ew","dt")
               for r in read(WORK/(tag+"-base")/("quest-status.json" if tag=="arr" else "routes/main.json"))}
    assert len(version) == 1258
    fixed = [[f"Reward[{i}]", f"ItemCountReward[{i}]", f"Unknown{i}", f"RewardStain[{i}]"] for i in range(7)]
    optional = [[f"OptionalItemReward[{i}]", f"OptionalItemCountReward[{i}]", f"OptionalItemIsHQReward[{i}]", f"OptionalItemStainReward[{i}]"] for i in range(5)]
    native = rows("Quest", ["ItemRewardType"]+[col for slot in fixed+optional for col in slot], set(version))
    item_ids = {q[k[0]] for q in native.values() for k in fixed+optional} - {0}
    items = rows("Item", ["Name","CanBeHq","DyeCount"], item_ids)
    stains = {q[k[3]] for q in native.values() for k in fixed+optional} - {0}
    stain_rows = rows("Stain", ["Name"], stains) if stains else {}
    cases = {}
    counts = Counter()
    with gzip.open(r10, "rt", encoding="utf8") as handle:
        for line in handle:
            c = json.loads(line)
            counts[c["kind"]] += 1
            if c["kind"] == "fixed_reward_switch" and c["quest_id"] in version:
                assert c["quest_id"] not in cases
                cases[c["quest_id"]] = c
    assert cases.keys() == native.keys() == version.keys()
    catalog = {}
    for qid, quest in sorted(native.items()):
        sample = cases[qid]
        record = {"version":version[qid], "type":quest["ItemRewardType"], "fixed":[], "optional":[], "open":[]}
        if quest["ItemRewardType"] != 1 or sample["item_reward_type"] != quest["ItemRewardType"]:
            record["open"].append("conditional-or-unmatched-reward-type")
        for kind, columns in (("fixed",fixed), ("optional",optional)):
            for index, names in enumerate(columns):
                item, count, hq, stain = [quest[col] for col in names]
                if not item:
                    if count or hq or stain:record["open"].append(f"{kind}-{index}-empty-with-metadata")
                    continue
                info = items.get(item, {})
                if not info.get("Name") or count <= 0 or (hq and not info.get("CanBeHq")) or (stain and (not info.get("DyeCount") or stain not in stain_rows)):
                    record["open"].append(f"{kind}-{index}-item-metadata")
                record[kind].append(dict(slot=index,itemId=item,name=info.get("Name"),count=count,hq=bool(hq),stain=stain))
        expected = [dict(item_id=r["itemId"], count=r["count"], hq=r["hq"], stain=r["stain"]) for r in record["fixed"]]
        portable = [x | {"slot":r["slot"], "source_columns":[base+r["slot"] for base in (1452,1459,1466,1473)]}
                    for x,r in zip(expected,record["fixed"])]
        if (sample["native_display_items"]!=expected or not sample["native_matches_portable"] or
            sample["portable"]["items"]!=portable or sample["portable"]["required_items"]):
            record["open"].append("r10-fixed-display-disagreement")
        catalog[qid]=record
    assert preview(catalog,70058) is None and preview(catalog,0,enabled=True) is None
    for q,r in catalog.items():
        assert preview(catalog,q) is None
        a=preview(catalog,q,enabled=True)
        if r["open"]:
            assert a is None
            continue
        assert a==dict(fixed=r["fixed"],optional=r["optional"],selected=None)
        for item in r["optional"]:
            assert preview(catalog,q,enabled=True,selected_slot=item["slot"])["selected"]==item
        try:preview(catalog,q,enabled=True,selected_slot=-1)
        except ValueError:pass
        else:raise AssertionError(q)
    base = run(["git","rev-parse","origin/main"],ROOT)
    with tempfile.TemporaryDirectory(dir=HERE) as td:
        tree=Path(td)
        run(["git","init","--quiet"],tree)
        arc=subprocess.check_output(["git","archive","--format=zip",base,"src/Reimagined.Runs"],cwd=ROOT)
        with zipfile.ZipFile(io.BytesIO(arc)) as z:z.extractall(tree)
        data=tree/"catalogs";data.mkdir()
        for name in ("playable","definitions-e25d"):
            (data/(name+".json")).write_bytes(subprocess.check_output(["git","show",base+":data/original-client/quests/"+name+".json"],cwd=ROOT))
        for tag in ("hw","sb","shb","ew","dt"):
            patches=sorted((WORK/(tag+"-base")).glob("*definitions*/*definitions.patch"))
            assert len(patches)==(2 if tag=="hw" else 1)
            for patch in patches:
                run(["git","apply","--check",patch],tree)
                run(["git","apply",patch],tree)
        for path in (tree/"data/original-client/quests/proposals").glob("*.json"):
            shutil.copy(path,data/path.name)
        assert len(list(data.glob("*.json")))==8
        cs=tree/"probe";cs.mkdir()
        shutil.copy(HERE/"Compare.cs",cs/"Program.cs")
        (cs/"probe.csproj").write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings><Nullable>enable</Nullable></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>',encoding="utf8")
        cfg=tree/"nuget.config";cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>')
        nativefile=tree/"native.json";write(nativefile,catalog)
        result=tree/"compared.json"
        sdk=ROOT/"work/engine_route/dotnet/dotnet.exe"
        env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"),NUGET_PACKAGES=str(tree/"nuget"),DOTNET_NOLOGO="1",DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
        run([sdk,"restore","--configfile",cfg,"--disable-build-servers"],cs,env)
        run([sdk,"run","--no-restore","--disable-build-servers","-p:UseSharedCompilation=false","--",data,nativefile,tree/"one.json",result],cs,env)
        compared=read(result)
    coverage={}
    for source in compared:
        for row in source["checkedRows"]:
            coverage.setdefault(row["id"],[]).append(dict(catalog=source["file"],isolated=bool(source["wholeError"]),**{k:v for k,v in row.items() if k!="id" and (not row.get("equal") or k=="equal")}))
    for q,r in catalog.items():r["formal"]=coverage.get(q,[])
    totals={k:sum(len(r[k]) for r in catalog.values()) for k in ("fixed","optional")}
    report=dict(base=base,r10Cases=dict(counts),r10Sha256=hashlib.sha256(r10.read_bytes()).hexdigest(),
                scope=len(version),types=Counter(r["type"] for r in catalog.values()),**totals,
                slots={k:dict(hq=sum(i["hq"] for r in catalog.values() for i in r[k]),stained=sum(bool(i["stain"]) for r in catalog.values() for i in r[k])) for k in ("fixed","optional")},
                choices=sum(bool(r["optional"]) for r in catalog.values()),
                empty=sum(not(r["fixed"] or r["optional"]) for r in catalog.values()),
                open=Counter(reason for r in catalog.values() for reason in r["open"]),
                nativeHeaders={s:hashlib.sha256((ROOT.parent/"FINAL FANTASY XIV TC/素材提取/named_tables/exd"/(s+".exh")).read_bytes()).hexdigest() for s in ("Quest","Item","Stain")},
                compare=[dict(file=s["file"],wholeError=s["wholeError"],rows=len(s["checkedRows"]),equal=sum(r.get("equal")==True for r in s["checkedRows"]),different=sum(r.get("equal")==False for r in s["checkedRows"]),failed=sum("error" in r for r in s["checkedRows"])) for s in compared],
                noFormal=sorted(q for q,r in catalog.items() if not any("equal" in x for x in r["formal"])))
    write(HERE/"quotes.json",catalog)
    write(HERE/"verified.json",report)
    print(json.dumps({k:v for k,v in report.items() if k not in ("nativeHeaders","noFormal")},ensure_ascii=False),len(report["noFormal"]))

if __name__=="__main__":main()
