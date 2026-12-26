"""Optional six-quest projection from synthetic completed and rewarded records only."""
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import zipfile

from source import BASE, HERE, PRIOR, ROOT, core, package, run, write

SDK=ROOT/"work/engine_route/dotnet/dotnet.exe"
QUESTS=Path("data/original-client/quests")
FRONT=Path("work/original-client-run")
MODULES=("event_flow","scene_flow","event_packets","inventory_packets","e3_exp")


def prepare(tree,patch):
    files=["src/Reimagined.Runs","data/jobs","data/original-client/items","data/original-client/charamake-tc.json",
           QUESTS/"quest-exp.json",*[FRONT/(m+".py") for m in MODULES]]
    with zipfile.ZipFile(io.BytesIO(run(["git","archive","--format=zip",BASE,*files],ROOT))) as z:
        z.extractall(tree)
    env=os.environ|dict(GIT_CEILING_DIRECTORIES=str(HERE),DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"),NUGET_PACKAGES=str(tree/"packages"),
                         DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_NOLOGO="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
    for p in (PRIOR/"scenes.patch",patch):
        for opts in (["--check"],[]):
            run(["git","apply","--no-index",*opts,p],tree,env)
    pkg=tree/"tools/two-step-scenes"
    book=core.read(pkg/"candidates.json")
    index=core.read(pkg/"checkpoints.json")
    book["quests"]=[q for q in book["quests"] if index[str(q["questId"])]["kind"]=="effect"]
    core.write(tree/QUESTS/"effects.json",book)
    shutil.copyfile(PRIOR/"Fixture.cs",tree/"src/Reimagined.Runs/Fixture.cs")
    shutil.copyfile(HERE/"Inspect.cs",tree/"src/Reimagined.Runs/Inspect.cs")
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
    return env,pkg


def replay(tree,pkg,proc,data):
    sys.path[:0]=[str(tree/FRONT),str(pkg)]
    import event_flow as front
    import scene_flow
    import route_guard as guard
    def send(msg):
        proc.stdin.write(json.dumps(msg)+"\n")
        proc.stdin.flush()
        result=proc.stdout.readline()
        assert result,msg
        return json.loads(result)
    plans=front.QuestPlans.load(tree/QUESTS/"effects.json",scenes_new=True)
    docs=scene_flow.SceneDocs(pkg/"scenes")
    results={}
    for k,q in plans.quests.items():
        row=guard.ROWS[k]
        assert row["kind"]=="effect" and q["capabilities"]==["unverified-optional-quest"]
        assert q["enabled"] is False
        q["capabilities"]=[]
        mirror=front.QuestMirror()
        mirror.apply_sync(send(dict(op="initial",questId=k)))
        assert mirror.job_id==19 and not mirror.active and mirror.completed==set(row["previous"])
        def area(step):
            p=row[step]
            table=front.NpcTable(dict(territory=p["territoryId"],npcs=[dict(p,instanceId=p["levelRow"])]))
            return front.EventFlow(table,plans,mirror,scene_docs=docs),(1<<32)|p["levelRow"]
        def play(expected,step=None):
            if step is None:
                assert guard.eligible(k,flow.table,mirror,target,enabled=True)
                step=flow.on_talk(target,k)
            assert not step.rules and flow.open[k].ctx["run"].cur==expected
            assert sum(n=="EventPlay" for n,_,_ in step.packets)==1
            return expected
        def answer(scene,params,status=0):
            return flow.on_scene_return(k,scene,status,params+[12,13])
        def submit(op,step):
            msg,=step.rules
            assert msg["op"]==op and msg["questId"]==k and msg["type"]=="quest-op"
            assert not guard.permitted(k,flow.table,mirror,target,msg,enabled=True)
            assert guard.eligible(k,flow.table,mirror,target,enabled=True)
            assert msg["npc"]==row["issuer" if op=="accept" else "receiver"]["enpcBaseId"]
            # Test-only handoff of six whitelisted cases. Prior guard and installed game remain unchanged.
            reply=send(msg)
            assert reply["answer"]["accepted"]
            ack=flow.on_rules(dict(reply["answer"],type="quest-result",ctx=msg["ctx"]))
            assert mirror.completed==set(reply["state"]["completed"])
            return ack,reply
        flow,target=area("issuer")
        a=play(0)
        follow,accepted=submit("accept",answer(a,[1]))
        assert accepted["signal"] is None and accepted["gil"]==0 and mirror.active[k]["seq"]==255
        b=play(1,follow)
        assert answer(b,[]).finished==[k]
        flow,target=area("receiver")
        for status,p in ((0,[0]),(0,[]),(1,[1,0])):
            rejected=answer(play(2),p,status)
            assert rejected.finished==[k] and not rejected.rules and k in mirror.active
        c=play(2)
        done,completed=submit("complete",answer(c,[1,0]))
        assert done.finished==[k] and not mirror.active and k in mirror.completed and not answer(c,[1,0]).rules
        if k in data["direct"]:
            d=data["direct"][k]
            expected=dict(quest=k,instance=d["instance"],cfc=d["cfc"],territory=d["territory"],otherReward=0)
        else:
            assert k==67928
            expected=dict(quest=k,instance=0,cfc=0,territory=0,otherReward=data["other"][k]["reward"])
        assert completed["signal"]==expected and completed["gil"]==row["reward"]["gil"]
        results[k]=dict(selected=[a,b,c],netGil=completed["gil"],signal=expected)
    return results


def main():
    for key in list(os.environ):
        if key.startswith("OF_"):
            del os.environ[key]
    patch,data=package()
    with TemporaryDirectory(dir=HERE) as folder:
        tree=Path(folder)
        env,pkg=prepare(tree,patch)
        with subprocess.Popen([str(SDK),str(tree/"probe/bin/Debug/net8.0/probe.dll")],cwd=tree,env=env,
                              stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding="utf8") as proc:
            results=replay(tree,pkg,proc,data)
            proc.stdin.close()
            reopened=json.loads(proc.stdout.readline())
            assert reopened==dict(reload=6,otherQuestDenied=30) and proc.wait(timeout=30)==0
    write(HERE/"verified.json",dict(base=BASE,live=False,order="INFERRED",results=results,reopened=reopened))
    print(reopened,{k:r["netGil"] for k,r in results.items()})


if __name__=="__main__":
    main()
