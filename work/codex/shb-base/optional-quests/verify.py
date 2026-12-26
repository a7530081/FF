"""Compare the projected 5.x book alone and alongside core 1,411 and both earlier optional books."""
import argparse
from collections import Counter
import hashlib
import io
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import zipfile
from generate import HERE, WORK, build, hw

BASE="0f3b1d4b01f720e25b28a5ca11e0d2408638f2d3"
HW=WORK/"hw-base/optional-quests"
check=hw.module("check_earlier_books",HW/"verify.py")
storm=hw.module("storm_book",WORK/"sb-base/optional-quests/verify.py")

def main(export=None):
    if export:
        export=Path(export).resolve()
        if export.exists() or HERE not in export.parents or export.suffix!=".json" or not export.parent.is_dir():
            raise ValueError("choose a new JSON path under this proposal")
    doc,index=build()
    earlier,_,_=hw.build()
    sb,_,_=storm.stormblood()
    with TemporaryDirectory(dir=HERE) as td:
        tree=Path(td)
        check.run(["git","init","--quiet"],tree)
        prior,aliases=check.baseline(tree,BASE)
        assert len(prior)==1411
        master=prior+earlier["quests"]+sb["quests"]+doc["quests"]
        ids={r["questId"] for r in master}
        assert len(master)==len(ids) and set(index["excluded"])<={r["questId"] for r in prior}
        single=tree/"single.json";combined=tree/"whole.json"
        hw.write(single,doc);hw.write(combined,dict(registered=False,aliases=aliases,quests=master))
        digest=hashlib.sha256(single.read_bytes()).hexdigest()
        with zipfile.ZipFile(io.BytesIO(check.run(["git","archive","--format=zip",BASE,"src/Reimagined.Runs"],hw.ROOT))) as z:z.extractall(tree)
        probe=tree/"probe";probe.mkdir()
        source=(HW/"Check.cs").read_text(encoding="utf8")
        anchor="            blockedTalk++;"
        assert source.count(anchor)==1
        source=source.replace(anchor,'            if (rules.Interact(log,model,npc).Ok || progress.Seq!=sequence || log.Completed.Count!=0) throw new InvalidDataException($"object interaction credited on {id}/{sequence}");\n'+anchor)
        (probe/"Program.cs").write_text(source,encoding="utf8")
        (probe/"probe.csproj").write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>',encoding="utf8")
        cfg=tree/"NuGet.Config";cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>')
        sdk=hw.ROOT/"work/engine_route/dotnet/dotnet.exe"
        env=os.environ|dict(DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"),NUGET_PACKAGES=str(tree/"packages"),DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_NOLOGO="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
        check.run([sdk,"restore","--configfile",cfg,"--disable-build-servers"],probe,env)
        output=check.run([sdk,"run","--no-restore","--disable-build-servers","-p:UseSharedCompilation=false","--",single,combined],probe,env)
        result=json.loads(output.decode().splitlines()[-1])
    result["blockedInteract"]=result["blockedTalk"]
    hw.write(HERE/"inventory.json",index)
    result=dict(base=BASE,nativeExpansionRows=749,unnamed=22,named=727,excluded=182,newBook=545,
                byGroup=Counter(r["group"] for r in index["new"].values()),earlierOptional=dict(hw=len(earlier["quests"]),sb=len(sb["quests"])),
                nativeItemRewardTypes=Counter(r["rewardType"] for r in index["new"].values()),
                stageTypes=Counter(s["type"] for q in doc["quests"] for s in q["steps"]),
                openReasons=Counter(k for r in index["new"].values() for k in r["open"]),
                noScenarioTreePatchAttribution=len(index["new"]),projectedSha256=digest,replay=result)
    (HERE/"verified.json").write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    if export:
        with export.open("x",encoding="utf8") as f:json.dump(doc,f,ensure_ascii=False,separators=(",",":"));f.write("\n")
    print(result)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--export");main(p.parse_args().export)
