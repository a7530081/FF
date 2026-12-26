from collections import Counter
from difflib import unified_diff
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
WORK=ROOT/"work/codex"
JOB=HERE.parent/"job-eligibility"
sys.path.insert(0,str(JOB))
from generate import build,rows

def read(path):
    return json.loads(path.read_bytes())

def run(command,cwd,env=None):
    result=subprocess.run(list(map(str,command)),cwd=cwd,env=env,capture_output=True)
    if result.returncode:raise RuntimeError((result.stdout+result.stderr).decode("utf8","replace")[-2500:])
    return result.stdout.decode("utf8","replace").strip()

def main():
    base=run(["git","rev-parse","origin/main"],ROOT)
    jobs,old=build()
    codes=[jobs[i]["Abbreviation"] for i in range(1,43)]
    routes={name:{r["id"] for r in read(WORK/(name+"-base")/"routes/main.json")} for name in ("hw","sb","shb","ew","dt")}
    arr={r["id"] for r in read(WORK/"arr-base/quest-status.json")}
    raw=rows("Quest",["ClassJobLevel[0]","ClassJobLevel[1]","ClassJobCategory0","ClassJobCategory1","ClassJobRequired"],
             set.union(arr,*routes.values()))
    arr={q for q in arr if raw[q]["ClassJobCategory0"]==142}
    assert len(arr)==81 and sum(map(len,routes.values()))==737
    story=set.union(arr,*routes.values())
    assert len(story)==818 and not story&{r["quest"] for r in old}
    cats=rows("ClassJobCategory",["Name",*codes])
    r10=read(ROOT.parent/"FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/modules/quest_execution/data/class_job_categories.json")["categories"]
    for cat,r in cats.items():
        assert set(range(1,43))&set(r10[str(cat)])=={i for i,c in enumerate(codes,1) if r[c]}
    cat=cats[142]
    members=[i for i,c in enumerate(codes,1) if cat[c]]
    fresh=[]
    for q in sorted(story):
        r=raw[q]
        assert r["ClassJobCategory0"]==142 and not any(r[k] for k in ("ClassJobLevel[1]","ClassJobCategory1","ClassJobRequired"))
        fresh.append(dict(quest=q,level=r["ClassJobLevel[0]"],jobs=members))
    qs=[{k:r[k] for k in ("quest","level","jobs")} for r in old]+fresh
    rel="src/Reimagined.Runs/NativeQuestEligibility.cs"
    original="\n".join(s[1:] for s in (JOB/"eligibility.patch").read_text("utf8").splitlines() if s.startswith("+") and not s.startswith("+++"))+"\n"
    cm="        _ => (null, 0)";qm="        _ => default"
    assert original.count(cm)==original.count(qm)==1 and "        142 => (" not in original
    mask=sum(1<<i for i in members)
    extended=original.replace(cm,f'        142 => ({json.dumps(cat["Name"],ensure_ascii=False)}, {mask}UL),\n'+cm)
    extended=extended.replace(qm,"".join(f'        {r["quest"]} => (142, {r["level"]}, 0, 0, 0),\n' for r in fresh)+qm)
    patch=HERE/"story-eligibility.patch"
    patch.write_text(f"diff --git a/{rel} b/{rel}\n"+"".join(unified_diff(original.splitlines(True),extended.splitlines(True),fromfile="a/"+rel,tofile="b/"+rel)),encoding="utf8",newline="\n")
    proposal=Path("data/original-client/quests/proposals")
    sequence=[("job",HERE.parent/"job-quests/job-quests.patch","new-job-definitions.json"),
              ("hw-300",WORK/"hw-base/01-definitions/01-definitions.patch","hw-300-definitions.json"),
              ("hw-post",WORK/"hw-base/02-post-definitions/02-post-definitions.patch","hw-post-definitions.json")]
    sequence.extend((n,WORK/(n+"-base")/"definitions/definitions.patch",n+"-definitions.json") for n in ("sb","shb","ew","dt"))
    with tempfile.TemporaryDirectory(dir=HERE) as td:
        tree=Path(td)
        run(["git","init","--quiet"],tree)
        arrfile="data/original-client/quests/definitions-e25d.json"
        archive=subprocess.check_output(["git","archive","--format=zip",base,"src/Reimagined.Runs",arrfile],cwd=ROOT)
        with zipfile.ZipFile(io.BytesIO(archive)) as z:z.extractall(tree)
        sources=[dict(name="arr",path=str(tree/arrfile),ids=sorted(arr))]
        for name,p,filename in sequence:
            run(["git","apply","--check",p],tree)
            run(["git","apply",p],tree)
            path=tree/proposal/filename
            ids={q["questId"] for q in read(path)["quests"]}
            if name=="job":
                assert ids=={r["quest"] for r in old}
            elif name.startswith("hw-"):
                assert ids<=routes["hw"]
            else:assert ids==routes[name]
            sources.append(dict(name=name,path=str(path),ids=sorted(ids)))
        allids=[q for s in sources for q in s["ids"]]
        assert len(allids)==len(set(allids))==len(qs)==971
        for p in (JOB/"eligibility.patch",patch):
            run(["git","apply","--check",p],tree);run(["git","apply",p],tree)
        assert (tree/rel).read_text("utf-8-sig")==extended
        inp=tree/"expected.json"
        inp.write_text(json.dumps(dict(jobs={i:r["Abbreviation"] for i,r in jobs.items()},quests=qs,sources=sources)),encoding="utf8")
        probe=tree/"probe";probe.mkdir()
        (probe/"Program.cs").write_bytes((HERE/"Checks.cs").read_bytes())
        (probe/"Check.csproj").write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings><Nullable>enable</Nullable></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>',encoding="utf8")
        cfg=probe/"NuGet.Config";cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>',encoding="utf8")
        sdk=ROOT/"work/engine_route/dotnet/dotnet.exe"
        env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"),NUGET_PACKAGES=str(tree/"nuget"),DOTNET_NOLOGO="1",DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
        run([sdk,"restore","--configfile",cfg,"--disable-build-servers"],probe,env)
        log=run([sdk,"run","--no-restore","--disable-build-servers","-p:UseSharedCompilation=false","--",inp],probe,env)
        results=json.loads(log.splitlines()[-1])
    assert results["tested"]+len(results["failures"])==971
    assert all(x["source"]=="arr" for x in results["failures"])
    arrdoc=json.loads(subprocess.check_output(["git","show",base+":"+arrfile],cwd=ROOT))
    arrdefs={row["questId"]:row for row in arrdoc["quests"]}
    for fail in results["failures"]:
        missing=[(step["seq"],index) for step in arrdefs[fail["id"]]["steps"]
                 for index,kill in enumerate(step["kills"]) if kill.get("bnpcNameId") is None]
        if missing:
            fail["firstNullBnpcNameId"]={"seq":missing[0][0],"killIndex":missing[0][1]}
    assert all(x["pairs"]==42*x["loaded"]==x["lowLevel"] for x in results["stats"].values())
    report=dict(base=base,r10CategoriesChecked=len(cats),classJobCategory=142,allowedJobs=members,expanded=818,prior=153,total=971,
                **results)
    (HERE/"verified.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps(report,ensure_ascii=False))
if __name__=="__main__":main()
