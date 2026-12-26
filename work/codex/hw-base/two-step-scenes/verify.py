"""Isolated TC front and service probes. No game or networking."""
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import zipfile
from build import HERE, HW, ROOT, core, package, run, write

BASE="0c2cde75d94e167ade812500e3dd057645554293"
SDK=ROOT/"work/engine_route/dotnet/dotnet.exe"
QUESTS=Path("data/original-client/quests")
FRONT=Path("work/original-client-run")
MODULES=("event_flow","scene_flow","event_packets","inventory_packets","e3_exp")


def prepare(tree,patch):
    files=["src/Reimagined.Runs","data/jobs","data/original-client/items","data/original-client/charamake-tc.json",
           QUESTS/"playable.json",QUESTS/"quest-exp.json",*[FRONT/(m+".py") for m in MODULES]]
    with zipfile.ZipFile(io.BytesIO(run(["git","archive","--format=zip",BASE,*files],ROOT))) as z:
        z.extractall(tree)
    env=os.environ|dict(GIT_CEILING_DIRECTORIES=str(HERE),DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"),NUGET_PACKAGES=str(tree/"packages"),
                         DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_NOLOGO="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
    for options in (["--check"],[]):
        run(["git","apply","--no-index",*options,patch],tree,env)
    pkg=tree/"tools/two-step-scenes"
    shutil.copyfile(pkg/"candidates.json",tree/QUESTS/"candidates.json")
    shutil.copyfile(HERE/"Fixture.cs",tree/"src/Reimagined.Runs/Fixture.cs")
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


def replay(tree,pkg,proc,groups):
    sys.path[:0]=[str(tree/FRONT),str(pkg)]
    import event_flow as front
    import scene_flow
    import route_guard as guard
    def send(cmd):
        proc.stdin.write(json.dumps(cmd)+"\n")
        proc.stdin.flush()
        reply=proc.stdout.readline()
        assert reply,cmd
        return json.loads(reply)
    docs=scene_flow.SceneDocs(pkg/"scenes")
    plans=front.QuestPlans.load(tree/QUESTS/"candidates.json",scenes_new=True)
    results={}
    for k,row in guard.ROWS.items():
        assert row==json.loads(json.dumps(groups[k]))
        full=row["kind"]=="service"
        initial=send(dict(op="initial",questId=k))
        mirror=front.QuestMirror()
        mirror.apply_sync(initial)
        assert not mirror.active and set(row["previous"])==mirror.completed
        assert not front._available(plans,mirror,k)
        assert plans.get(k)["capabilities"]==["unverified-optional-quest"]
        # Only in the temporary front plans. Unregistered data and on-disk defaults stay off.
        plans.quests[k]["capabilities"]=[]
        def location(key):
            p=row[key]
            npc=dict(p,instanceId=p["levelRow"])
            table=front.NpcTable(dict(territory=p["territoryId"],npcs=[npc]))
            return front.EventFlow(table,plans,mirror,scene_docs=docs),(1<<32)|p["levelRow"]
        flow,target=location("issuer")
        def ready(t):
            return guard.eligible(k,flow.table,mirror,t,enabled=True)
        def play(number,step=None):
            if step is None:
                assert ready(target) and not ready(target+1)
                step=flow.on_talk(target,k)
            assert not step.rules and k in flow.open,(k,step.notes)
            active=flow.open[k].ctx["run"]
            assert active.cur==number and not active.done and sum(n=="EventPlay" for n,_,_ in step.packets)==1
            return active.cur
        def finish(step):
            assert step.finished==[k] and not step.rules and k not in flow.open,(k,step.notes)
        def respond(number,params,status=0):
            return flow.on_scene_return(k,number,status,params+[17,23])
        def submit(step,op):
            msg,=step.rules
            assert msg["op"]==op and msg["questId"]==k and not step.finished
            def check(command,t=target):
                return guard.permitted(k,flow.table,mirror,t,command,enabled=True)
            assert not guard.permitted(k,flow.table,mirror,target,msg)
            assert check(msg)==full
            assert not check(dict(msg,npc=msg["npc"]+1)) and not check(msg,target+1)
            assert not check(dict(msg,questId=k+1)) and not check(dict(msg,op="talk"))
            if op=="complete":
                assert not check(dict(msg,choice=1))
                if not full:
                    # A host denial cannot clear the active quest or release the pending reward.
                    rejected=flow.on_rules(dict(type="quest-result",accepted=False,ctx=msg["ctx"],questId=k,op=op,reason="pending"))
                    assert mirror.active[k]["seq"]==255 and k not in mirror.completed
                    return None,rejected
            result=send(msg)
            assert result["answer"]["accepted"] is True
            step=flow.on_rules(dict(result["answer"],type="quest-result",ctx=msg["ctx"]))
            assert sorted(mirror.completed)==sorted(result["state"]["completed"])
            assert {q:e["seq"] for q,e in mirror.active.items()}=={e["quest"]:e["seq"] for e in result["state"]["active"]}
            return result,step
        assert not guard.eligible(k,flow.table,mirror,target)
        assert not ready((1<<32)|row["issuer"]["enpcBaseId"])
        for j in range(1,43):
            mirror.job_id=j
            assert ready(target)==(j in row["jobs"])
        mirror.apply_sync(initial)
        mirror.level=row["level"]-1
        assert not ready(target)
        mirror.apply_sync(initial)
        if row["previous"]:
            mirror.completed.clear()
            assert not ready(target)
            mirror.apply_sync(initial)
        for reply in ([],[0]):
            finish(respond(play(0),reply))
            assert not mirror.active
        a=play(0)
        accepted,next_step=submit(respond(a,[1]),"accept")
        b=play(1,next_step)
        finish(respond(b,[]))
        assert mirror.active[k]["seq"]==255 and not ready(target)
        flow,target=location("receiver")
        if k==67286:
            assert not ready((1<<32)|5927114)
        for status,params in ((0,[0]),(0,[]),(1,[1,0])):
            finish(respond(play(2),params,status))
            assert mirror.active[k]["seq"]==255 and k not in mirror.completed
        c=play(2)
        result,finished=submit(respond(c,[1,0]),"complete")
        finish(finished)
        assert not respond(c,[1,0]).rules
        output=results[k]=dict(kind=row["kind"],selected=[a,b,c],progress=accepted["answer"]["entry"]["seq"],
                               completed=k in mirror.completed,service=full)
        if full:
            assert not ready(target) and output["completed"]
            assert result["gil"]==row["reward"]["gil"]
            assert result["items"]=={str(i["itemId"]):i["count"] for i in row["reward"]["items"]}
            output.update(gil=result["gil"],items=result["items"],exp=result["answer"]["reward"]["exp"])
        else:
            assert not output["completed"] and result is None and ready(target)
    return results


def main():
    for key in list(os.environ):
        if key.startswith("OF_"):
            del os.environ[key]
    patch,groups=package()
    with TemporaryDirectory(dir=HERE) as folder:
        tree=Path(folder)
        env,pkg=prepare(tree,patch)
        with subprocess.Popen([str(SDK),str(tree/"probe/bin/Debug/net8.0/probe.dll")],cwd=tree,env=env,
                              stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding="utf8") as proc:
            results=replay(tree,pkg,proc,groups)
            proc.stdin.close()
            assert proc.wait(timeout=30)==0
    write(HERE/"verified.json",dict(base=BASE,live=False,order="INFERRED",jobChecks=42*len(results),results=results))
    print({k:(r.get("gil"),r.get("items"),r.get("exp")) for k,r in results.items()})


if __name__=="__main__":
    main()
