"""Replay class eligibility with the full 518-row ARR projection and the existing expansion definitions."""
import importlib.util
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
HANDOFF=HERE.parent
ROOT=HERE.parents[3]
WORK=ROOT/"work/codex"
sys.path.insert(0,str(HANDOFF/"job-eligibility"))
from generate import build,rows

def run(args,where,env=None):
    result=subprocess.run(list(map(str,args)),cwd=where,env=env,capture_output=True)
    if result.returncode:raise RuntimeError((result.stdout+result.stderr).decode("utf8","replace")[-2200:])
    return result.stdout.decode("utf8","replace").strip()

def read(path):
    return json.loads(path.read_bytes())

def project_arr(filename,base,subset_only):
    source=HANDOFF/"arr-catalog/project.py"
    if subset_only:
        # Only for an early independent baseline. Never mark a 518-row catalog verified in this mode.
        path="data/original-client/quests/definitions-e25d.json"
        source_rows=json.loads(subprocess.check_output(["git","show",base+":"+path],cwd=ROOT))["quests"]
        patch=(HANDOFF/"arr-kill-load/six-quests.patch").read_text("utf8").splitlines()
        six=json.loads("\n".join(x[1:] for x in patch if x.startswith("+") and not x.startswith("+++")))["quests"]
        replacement={q["questId"]:q for q in six}
        return {q["questId"]:replacement.get(q["questId"],q) for q in source_rows}
    spec=importlib.util.spec_from_file_location("arr_projection_handoff",source)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    module.project(ROOT,filename)
    doc=read(filename)
    assert doc["registered"] is False
    result={q["questId"]:q for q in doc["quests"]}
    assert len(result)==len(doc["quests"])==518
    return result

def main():
    subset_only=sys.argv[1:]==["--subset-only"]
    if sys.argv[1:] and not subset_only:raise ValueError("unsupported arguments")
    base=run(["git","rev-parse","origin/main"],ROOT)
    jobs,old=build()
    groups={name:{r["id"] for r in read(WORK/(name+"-base")/"routes/main.json")} for name in ("hw","sb","shb","ew","dt")}
    arr_all={r["id"] for r in read(WORK/"arr-base/quest-status.json")}
    raw=rows("Quest",["ClassJobCategory0","ClassJobCategory1","ClassJobLevel[0]","ClassJobLevel[1]","ClassJobRequired"],set.union(arr_all,*groups.values()))
    arr={q for q in arr_all if raw[q]["ClassJobCategory0"]==142}
    assert len(arr)==81
    story=set.union(arr,*groups.values())
    assert len(story)==818 and not story&{r["quest"] for r in old}
    codes=[jobs[i]["Abbreviation"] for i in range(1,43)]
    cat=rows("ClassJobCategory",codes,{142})[142]
    allowed=[i for i in range(1,43) if cat[codes[i-1]]]
    assert len(allowed)==30
    expected=[{k:r[k] for k in ("quest","jobs")} for r in old]
    for q in sorted(story):
        r=raw[q]
        assert r["ClassJobCategory0"]==142 and r["ClassJobCategory1"]==r["ClassJobLevel[1]"]==r["ClassJobRequired"]==0
        expected.append(dict(quest=q,jobs=allowed))
    open_steps={65589:[4],65610:[1],65613:[5],65900:[2],65904:[3,4],65959:[7]}
    with tempfile.TemporaryDirectory(dir=HERE) as td:
        tree=Path(td);run(["git","init","--quiet"],tree)
        z=subprocess.check_output(["git","archive","--format=zip",base,"src/Reimagined.Runs"],cwd=ROOT)
        with zipfile.ZipFile(io.BytesIO(z)) as source:source.extractall(tree)
        for patch in (HANDOFF/"job-eligibility/eligibility.patch",HANDOFF/"story-eligibility/story-eligibility.patch"):
            run(["git","apply","--check",patch],tree);run(["git","apply",patch],tree)
        arrfile=tree/"arr-projection.json"
        available=project_arr(arrfile,base,subset_only)
        if subset_only:arrfile.write_text(json.dumps({"quests":[available[q] for q in sorted(arr)]}),encoding="utf8")
        assert arr<=available.keys()
        for q,seqs in open_steps.items():
            for seq in seqs:
                step,=[s for s in available[q]["steps"] if s["seq"]==seq]
                assert step["type"]=="unresolved" and not step["kills"]
        # Deliberately split the matrix into previous failure IDs and other ARR rows, using the same full file.
        sources=[dict(name="arr-six",path=str(arrfile),ids=sorted(open_steps)),
                 dict(name="arr-other",path=str(arrfile),ids=sorted(arr-open_steps.keys()))]
        packages=[("job",HANDOFF/"job-quests/job-quests.patch","new-job-definitions.json"),
                  ("hw-300",WORK/"hw-base/01-definitions/01-definitions.patch","hw-300-definitions.json"),
                  ("hw-post",WORK/"hw-base/02-post-definitions/02-post-definitions.patch","hw-post-definitions.json")]
        packages.extend((n,WORK/(n+"-base")/"definitions/definitions.patch",n+"-definitions.json") for n in ("sb","shb","ew","dt"))
        for name,p,filename in packages:
            run(["git","apply","--check",p],tree);run(["git","apply",p],tree)
            src=tree/"data/original-client/quests/proposals"/filename
            ids=[q["questId"] for q in read(src)["quests"]]
            if name.startswith("hw-"):assert set(ids)<=groups["hw"]
            elif name!="job":assert set(ids)==groups[name]
            else:assert set(ids)=={r["quest"] for r in old}
            sources.append(dict(name=name,path=str(src),ids=ids))
        requested=[q for s in sources for q in s["ids"]]
        assert len(requested)==len(set(requested))==971
        inp=tree/"input.json";inp.write_text(json.dumps(dict(jobs={i:r["Abbreviation"] for i,r in jobs.items()},quests=expected,sources=sources)),encoding="utf8")
        probe=tree/"probe";probe.mkdir()
        checks=(HANDOFF/"story-eligibility/Checks.cs").read_text("utf-8-sig")
        anchor="fullFileLoaded=complete is not null,fileError"
        assert checks.count(anchor)==1
        checks=checks.replace(anchor,"fullFileLoaded=complete is not null,formallyLoadedRows=complete?.Quests.Count,fileError")
        (probe/"Program.cs").write_text(checks,encoding="utf8")
        (probe/"Check.csproj").write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings><Nullable>enable</Nullable></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>',encoding="utf8")
        cfg=probe/"NuGet.Config";cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>',encoding="utf8")
        sdk=ROOT/"work/engine_route/dotnet/dotnet.exe"
        env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"),NUGET_PACKAGES=str(tree/"nuget"),DOTNET_NOLOGO="1",DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
        run([sdk,"restore","--configfile",cfg,"--disable-build-servers"],probe,env)
        output=run([sdk,"run","--no-restore","--disable-build-servers","-p:UseSharedCompilation=false","--",inp],probe,env)
        results=json.loads(output.splitlines()[-1])
        assert results["tested"]==971 and not results["failures"] and all(r["fullFileLoaded"] for r in results["sources"]), (results["tested"],results["failures"],[(s["name"],s["fileError"]) for s in results["sources"] if s["fileError"]])
        arr_sources=[s for s in results["sources"] if s["name"].startswith("arr-")]
        assert all(s["formallyLoadedRows"]==(81 if subset_only else 518) for s in arr_sources)
        projection_hash=hashlib.sha256(arrfile.read_bytes()).hexdigest()
        stats=results["stats"];assert stats["arr-six"]["pairs"]==252
        matrix={key:sum(r.get(key,0) for name,r in stats.items() if name!="job") for key in
                ("loaded","pairs","allowed","refused","oldFalseAdmissions","newFalseAdmissions","lowLevel","missingPrerequisite")}
        assert matrix["loaded"]==818 and matrix["pairs"]==matrix["lowLevel"]==34356
        assert matrix["oldFalseAdmissions"]==9816 and matrix["newFalseAdmissions"]==0
    report=dict(base=base,arrScopeLoaded=81 if subset_only else 518,arrProjectionSha256=projection_hash,priorOpenSteps=open_steps,story=matrix,**results)
    if not subset_only:(HERE/"verified.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    print(base,report["arrScopeLoaded"],matrix,stats["arr-six"])
if __name__=="__main__":main()
