"""Compare all six offline quest catalogs to the existing native item preview."""
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
WORK = ROOT/"work/codex"
HANDOFF = HERE.parent
sys.path.insert(0, str(HANDOFF/"arr-catalog"))
from project import project

def run(args, cwd, env=None):
    process = subprocess.run(list(map(str,args)), cwd=cwd, env=env, capture_output=True)
    if process.returncode:
        raise RuntimeError((process.stdout+process.stderr).decode("utf8","replace")[-2500:])
    return process.stdout.decode("utf8").strip()

def read(path):
    return json.loads(path.read_bytes())

def main():
    base = run(["git","rev-parse","origin/main"],ROOT)
    previous = HANDOFF/"quest-reward-items"
    native = previous/"quotes.json"
    comparison = previous/"Compare.cs"
    old = read(previous/"verified.json")
    quotes = {int(key):value for key,value in read(native).items()}
    missing = set(old["noFormal"])
    assert len(quotes)==1258 and len(missing)==28
    additions = HANDOFF/"arr-catalog-521/additions.json"
    compiled = read(additions)
    ids = {row["questId"] for row in compiled["quests"]}
    assert ids=={66053,66280,66282} and compiled["registered"] is False
    with tempfile.TemporaryDirectory(dir=HERE) as temp:
        tree = Path(temp)
        run(["git","init","--quiet"],tree)
        data = tree/"catalogs"
        data.mkdir()
        doc = project(ROOT,tree/"518.json")
        assert len(doc["quests"])==518 and not ids.intersection(row["questId"] for row in doc["quests"])
        arr = dict(doc,count=521,quests=doc["quests"]+compiled["quests"])
        assert all(row["enabled"] is False for row in arr["quests"])
        (data/"arr-521.json").write_text(json.dumps(arr,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf8")
        for tag in ("hw","sb","shb","ew","dt"):
            patches = sorted((WORK/(tag+"-base")).glob("*definitions*/*definitions.patch"))
            assert len(patches)==(2 if tag=="hw" else 1)
            for patch in patches:
                run(["git","apply","--check",patch],tree)
                run(["git","apply",patch],tree)
        for proposal in (tree/"data/original-client/quests/proposals").glob("*.json"):
            proposal.rename(data/proposal.name)
        archive = subprocess.check_output(["git","archive","--format=zip",base,"src/Reimagined.Runs"],cwd=ROOT)
        with zipfile.ZipFile(io.BytesIO(archive)) as z:z.extractall(tree)
        probe=tree/"probe";probe.mkdir()
        (probe/"Probe.csproj").write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings><Nullable>enable</Nullable></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/><Compile Include="'+comparison.as_posix()+'" Link="Program.cs"/></ItemGroup></Project>', encoding="utf8")
        cfg=tree/"NuGet.Config";cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>')
        sdk=ROOT/"work/engine_route/dotnet/dotnet.exe"
        env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"),NUGET_PACKAGES=str(tree/"nuget"),DOTNET_NOLOGO="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1",DOTNET_CLI_TELEMETRY_OPTOUT="1")
        run([sdk,"restore","--configfile",cfg,"--disable-build-servers"],probe,env)
        result=tree/"result.json"
        run([sdk,"run","--no-restore","--disable-build-servers","-p:UseSharedCompilation=false","--",data,native,tree/"single.json",result],probe,env)
        checks=read(result)
        assert len(checks)==7 and all(c["wholeError"] is None for c in checks)
        outputs=[r for c in checks for r in c["checkedRows"]]
        assert len(outputs)==len(quotes) and {r["id"] for r in outputs}==quotes.keys()
        assert all(r.get("equal") is True for r in outputs)
    catalogCounts={c["file"]:len(c["checkedRows"]) for c in checks}
    openRows={q:r["open"] for q,r in quotes.items() if r["open"]}
    assert set(openRows)=={68612,68838,69601,70493}
    hashes={str(p.relative_to(WORK)).replace(os.sep,"/"):hashlib.sha256(p.read_bytes()).hexdigest() for p in (native,comparison,additions,HANDOFF/"arr-catalog/delta.json")}
    report=dict(base=base,inputSha256=hashes,compared=len(outputs),pairMismatches=0,catalogs=catalogCounts,
                previouslyMissing=[dict(quest=r["id"],source="additions" if r["id"] in ids else "518",fixed=r["fixedPairs"],optional=r["choices"]) for r in sorted(outputs,key=lambda r:r["id"]) if r["id"] in missing],
                remainingMissing=[],nativeOpen=openRows,highQualityAndStain="absent in QuestRewardItemDef")
    (HERE/"verified.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    print(catalogCounts,len(report["previouslyMissing"]),openRows)
if __name__=="__main__":
    main()
