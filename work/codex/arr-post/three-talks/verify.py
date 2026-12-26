"""Verify three independent zero-quantity conversations, including negative controls."""
import gzip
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
WORK=HERE.parents[1]
ROOT=WORK.parents[1]
sys.path.insert(0,str(WORK/"hw-base/relic-scene-route"))
import generate as relic
core=relic.core
native=relic.prior.native
run=relic.prior.run
R10=native.SCHEMA.parents[3]/"modules"
BASE="f2d0dae178c77731fd5f2d156dc430bdda53376f"
SDK=ROOT/"work/engine_route/dotnet/dotnet.exe"
BOOK=Path("data/original-client/quests")


def audit(tree):
    def candidates(file):
        return {q["questId"]:(q,s) for q in core.read(tree/BOOK/file)["quests"] for s in q["steps"]
                if s["type"]=="talk" and len(s["targetEnpc"])==len(s["todos"])==3 and not any(t["qty"] for t in s["todos"])}
    rows=candidates("definitions-e25d.json")
    shipped=candidates("playable.json")
    assert rows.keys()=={65855,66245,66433,66614,66638} and shipped.keys()=={66245,66433}
    rows.update(shipped)
    sheets=core.rows("Quest",core.fields(),set(rows))
    placements=core.rows("Level",["Object","Type","Territory"],{p["levelRow"] for _,s in rows.values() for p in s["targetEnpc"]})
    routes={}
    with gzip.open(R10/"quest_execution/data/quest_progress_execution.jsonl.gz","rt",encoding="utf8") as f:
        for line,text in enumerate(f,1):
            ref=json.loads(text)
            if ref["quest_id"] in rows:
                routes[ref["quest_id"]]=(line,ref)
    scripts={k:{} for k in rows}
    for r in native.records(R10/'quests/data/quest_script_bindings.jsonl.gz'):
        if r.get('quest_id') in scripts:
            scripts[r['quest_id']][r['kind']]=r['raw_sha256']
    info={}
    plans={}
    lines=[]
    for k,(q,s) in sorted(rows.items()):
        tc=sheets[k]
        seq=s["seq"]
        line,ref=routes[k]
        doc=core.read(ROOT/f"data/story/scenes/{k}.json")
        path=(ROOT.parent/"nj4h96"/doc["source"]["raw"]).resolve()
        assert (ROOT.parent/"nj4h96/raw/luac").resolve() in path.parents
        raw=path.read_bytes()
        digest=sha256(raw).hexdigest()
        assert scripts[k]["quest"]==digest and set(ref["callback_source_hashes"])==set(scripts[k].values())
        assert set(scripts[k])<={"quest","quest_battle"} and not ref["official_server_progression_verified"]
        route=[c["actor_id"] for t in ref["steps"] if t["sequence"]==seq and t["interaction"]=="Interact"
               for c in t["remaining_consumers"] if c.get("actor_id")]
        assert set(route)=={p["enpcBaseId"] for p in s["targetEnpc"]}
        funcs={p.path:p for p in native.iter_protos(native.parse(raw))}
        reads={}
        for name in ("IsAcceptEvent","IsAnnounce"):
            f,=native.registered(funcs,name)
            ops=list(map(native.decode_ins,f.code))
            reads[name]=[(i,f.consts[c-256]) for i,(op,a,b,c) in enumerate(ops)
                         if op=="SELF" and c>=256 and str(f.consts[c-256]).startswith("GetQuestUI8")]
        people=[]
        script_args={tc[f"QuestParams[{i}].ScriptInstruction"]:tc[f"QuestParams[{i}].ScriptArg"] for i in range(50)}
        for todo,p in zip(s["todos"],s["targetEnpc"],strict=True):
            i=todo["index"]
            npc=p["enpcBaseId"]
            level=p["levelRow"]
            v=todo["counter"]
            assert tc[f"TodoParams[{i}].ToDoCompleteSeq"]==seq and tc[f"TodoParams[{i}].ToDoQty"]==0
            assert tc[f"TodoParams[{i}].ToDoLocation[0]"]==level
            assert placements[level]==dict(Type=8,Territory=p["territoryId"],Object=npc)
            assert [j for j in range(64) if tc[f"QuestListenerParams[{j}].Listener"]==npc
                    and tc[f"QuestListenerParams[{j}].ActorSpawnSeq"]==seq
                    and tc[f"QuestListenerParams[{j}].ActorDespawnSeq"]==i]
            for name in ("IsAcceptEvent","IsAnnounce"):
                assert "GetQuest"+v in {m for pc,m in reads[name]}
                matches=[a for a,val in script_args.items() if val==npc and a.startswith("ACTOR")
                         and any(t["args"]==[False] and f"== SEQ_{seq} " in (t.get("condition") or "")
                         and t["condition"].endswith(f"p3 == {a} and 1 <= p1:GetQuest{v}(p0:GetQuestId())")
                         for t in doc["hooks"][name]["steps"])]
                assert len(matches)==1,(k,npc,v,name)
            found=[it for it in s["interactions"] if it["actorId"]==npc and it["completesStep"]]
            if k==66614:
                assert not found
                number=-1
            else:
                it,=found
                play,=it["playPlan"]
                assert play.get("when") is None and not it.get("handsOverItems")
                number=play["scene"]
            people.append(dict(npc=npc,instance=level,territory=p["territoryId"],scene=number,counter=v))
        assert len({p["counter"] for p in people})==3
        plans[k]=dict(sequence=seq,people=people)
        info[k]=dict(name=tc["Name"],plan=plans[k],shipped=k in shipped,callbackReads=reads,
                     r10Line=line,r10Order=route,sha256=digest,sourceKinds=scripts[k])
        cs=[f'new({p["npc"]}, {p["instance"]}, {p["territory"]}, {p["scene"]}, "{p["counter"]}")' for p in people]
        lines.append(f'        [{k}] = new({seq}, [{", ".join(cs)}]),')
    core.write(tree/"plans.json",plans)
    # Existing ARR projection retains unresolved kill evidence for unrelated earlier stages.
    normalized=core.module("arr_catalogue",WORK/"expansion-handoff/arr-catalog/project.py").project(ROOT,tree/"arr.json")
    source={r["questId"]:r for r in normalized["quests"]}
    book=[]
    for k,(q,s) in sorted(rows.items()):
        candidate=q if k in shipped else source[k]
        assert next(t for t in candidate["steps"] if t["seq"]==s["seq"])==s
        info[k]["earlierUnresolved"]=[a["seq"] for a in candidate["steps"] if a.get("unresolvedKillEvidence")]
        book.append(candidate)
    core.write(tree/BOOK/"check.json",dict(registered=False,quests=book))
    source=(HERE/"Three.cs.in").read_text(encoding="utf8").replace("{{ROWS}}","\n".join(lines))
    path="src/Reimagined.Runs/ThreeTalks.cs"
    body=source.rstrip().splitlines()
    patch=HERE/"three.patch"
    patch.write_text("\n".join([f"diff --git a/{path} b/{path}","new file mode 100644","--- /dev/null","+++ b/"+path,
                           f"@@ -0,0 +1,{len(body)} @@",*["+"+l for l in body]])+"\n",encoding="utf8",newline="\n")
    return patch,info


def main():
    with TemporaryDirectory(dir=HERE) as folder:
        tree=Path(folder)
        files=["src/Reimagined.Runs","data/jobs","data/original-client/items","data/original-client/charamake-tc.json",
               BOOK/"playable.json",BOOK/"definitions-e25d.json",BOOK/"quest-exp.json"]
        with zipfile.ZipFile(io.BytesIO(run(["git","archive","--format=zip",BASE,*files],ROOT))) as z:
            z.extractall(tree)
        env={k:v for k,v in os.environ.items() if not k.startswith("OF_")}
        env.update(GIT_CEILING_DIRECTORIES=str(HERE),DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"),NUGET_PACKAGES=str(tree/"packages"),
                   DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_NOLOGO="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
        patch,info=audit(tree)
        run(["git","apply","--no-index",patch],tree,env)
        shutil.copyfile(WORK/"hw-base/two-step-scenes/Fixture.cs",tree/"src/Reimagined.Runs/Fixture.cs")
        probe=tree/"probe"
        probe.mkdir()
        shutil.copyfile(HERE/"Probe.cs",probe/"Program.cs")
        (probe/"probe.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk">
          <PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><ImplicitUsings>enable</ImplicitUsings></PropertyGroup>
          <ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup>
        </Project>""",encoding="utf8")
        config=tree/"offline.config"
        config.write_text("<configuration><packageSources><clear/></packageSources></configuration>",encoding="utf8")
        run([SDK,"restore","--configfile",config,"--disable-build-servers"],probe,env)
        run([SDK,"build","--disable-build-servers","--no-restore","-p:UseSharedCompilation=false"],probe,env)
        result=json.loads(run([SDK,probe/"bin/Debug/net8.0/probe.dll"],tree,env).decode().splitlines()[-1])
    (HERE/"verified.json").write_text(json.dumps(dict(base=BASE,live=False,native=info,replay=result),
              ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    main()
