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
from derive import HERE, HW, ROOT, core, package, run, write

BASE="e324d3ad29f81f07091389228ef2675d109e8c43"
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
    pkg=tree/"tools/arr-two-step-zero"
    shutil.copyfile(pkg/"candidates.json",tree/QUESTS/"candidates.json")
    shutil.copyfile(HW/"two-step-scenes/Fixture.cs",tree/"src/Reimagined.Runs/Fixture.cs")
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


def transit_probe(guard,scene_flow,docs,mirror,owner,location,send):
    k=66543
    route=guard.Transit(mirror,*owner)
    flow,target=location("bystander")
    end,receiver=location("receiver")
    def report(which=owner):
        return guard.eligible(k,end.table,mirror,receiver,transit=route,owner=which,enabled=True)
    assert not report()
    assert not guard.eligible(k,flow.table,mirror,target,transit=route,owner=owner,enabled=True)
    untouched=flow.on_talk(target,k)
    assert untouched.finished==[k] and not untouched.rules and not untouched.travel
    assert any("nothing to do" in note for note in untouched.notes)
    it=docs.interaction(k,255,1000423,"talk")
    assert it and it["headScene"]==3 and it["completesStep"] is False
    assert route.start(mirror,owner,flow.table,target,"off") is None
    other=("not-owner",owner[1])
    old=(owner[0],"old-acceptance")
    for who in (old,other):
        assert route.start(mirror,who,flow.table,target,"wrong",enabled=True) is None
    assert route.start(mirror,owner,end.table,receiver,"receiver",enabled=True) is None
    assert route.start(mirror,owner,flow.table,target+1,"unknown",enabled=True) is None
    for ix,(status,yes) in enumerate([(0,False),(0,None),(1,True),(0,1),(0,True)]):
        event=f"trial-{ix}"
        assert route.start(mirror,owner,flow.table,target,event,enabled=True)==3
        assert route.start(mirror,owner,flow.table,target,event,enabled=True) is None
        # Drive a separate non-completing scene runner. The ordinary report path has no actor 2.
        run=scene_flow.SceneRun(k,it,k,target,npc=1000423)
        begin=run.start()
        assert not begin.rules and not begin.travel and run.cur==3
        assert not route.answer(mirror,owner,event,2,status,yes,enabled=True)
        assert not route.answer(mirror,old,event,3,status,yes,enabled=True)
        returned=run.on_return(3,[int(yes)] if not status and type(yes) is bool else [])
        assert returned.finished==[k] and not returned.rules and not returned.travel
        result=route.answer(mirror,owner,event,3,status,yes,enabled=True)
        assert not report() and mirror.active[k]["seq"]==255
        if ix<4:
            assert result is None and route.state=="ready"
            assert route.start(mirror,owner,flow.table,target,event,enabled=True) is None
            continue
        assert result==(204,68,3884000)
        assert not route.answer(mirror,owner,event,3,0,True,enabled=True)
        assert not route.arrival(mirror,owner,event,result,True)
        assert not route.arrival(mirror,owner,event,result,False,enabled=True)
        assert not route.arrival(mirror,old,event,result,True,enabled=True)
        for bad in ((132,2,3861082),(204,68,3883960),(204,68,204),(204,2,3884000)):
            assert not route.arrival(mirror,owner,event,bad,True,enabled=True)
        assert not report()
        assert route.arrival(mirror,owner,event,result,True,enabled=True)
        assert not route.arrival(mirror,owner,event,result,True,enabled=True)
        assert report() and not report(other) and not report(old)
    state=send(dict(op="arrival-fixture",questId=k,acceptance=owner[1]))
    assert state["active"][0]["seq"]==255 and k not in state["completed"]
    return route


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
        assert row["kind"]=="service"
        transit,owner=None,None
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
            return guard.eligible(k,flow.table,mirror,t,transit=transit,owner=owner,enabled=True)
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
                return guard.permitted(k,flow.table,mirror,t,command,transit=transit,owner=owner,enabled=True)
            assert not guard.permitted(k,flow.table,mirror,target,msg)
            assert check(msg)
            assert not check(dict(msg,npc=msg["npc"]+1)) and not check(msg,target+1)
            assert not check(dict(msg,questId=k+1)) and not check(dict(msg,op="talk"))
            if op=="complete":
                assert not check(dict(msg,choice=1))
                if k==66543:
                    assert not guard.permitted(k,flow.table,mirror,target,msg,enabled=True)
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
        assert guard.display(k,mirror,0,None,enabled=True) is None
        assert guard.display(k,mirror,0,0) is None and guard.display(k,mirror,1,0,enabled=True) is None
        assert guard.display(k,mirror,0,0,enabled=True)==dict(args=[0,0],checked=False)
        # Verify the nibble selection without changing the real mirror or any server counters.
        import copy
        preview=copy.deepcopy(mirror)
        for i in range(256):
            preview.active[k]["vars"][0]=i
            expected=(i>>4) if k==66543 else (i&15)
            assert guard.display(k,preview,0,0,enabled=True)==dict(args=[expected,0],checked=False)
            assert guard.display(k,preview,0,255,enabled=True)==dict(args=[0,0],checked=False)
        flow,target=location("receiver")
        if k==66543:
            owner=(accepted["character"],accepted["acceptance"])
            assert not ready(target)
            transit=transit_probe(guard,scene_flow,docs,mirror,owner,location,send)
            assert ready(target)
        for status,params in ((0,[0]),(0,[]),(1,[1,0])):
            finish(respond(play(2),params,status))
            assert mirror.active[k]["seq"]==255 and k not in mirror.completed
        c=play(2)
        result,finished=submit(respond(c,[1,0]),"complete")
        finish(finished)
        assert not respond(c,[1,0]).rules
        assert not ready(target) and k in mirror.completed and k not in mirror.active
        assert result["gil"]==row["reward"]["gil"] and not result["answer"]["reward"]["items"]
        assert result["character"]==accepted["character"] and result["acceptance"]==accepted["acceptance"]
        assert guard.display(k,mirror,0,0,enabled=True) is None
        results[k]=dict(selected=[a,b,3,c] if transit else [a,b,c],
                        transit="synthetic only" if transit else "not simulated",
                        counter=row["getter"],qty=0,stage=accepted["answer"]["entry"]["seq"],
                        replayCompleted=True,live="OPEN",gil=result["gil"],exp=result["answer"]["reward"]["exp"])
    return results


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    for key in list(os.environ):
        if key.startswith("OF_"):
            del os.environ[key]
    patch,groups=package()
    with TemporaryDirectory(dir=HERE) as folder:
        tree=Path(folder)
        env,pkg=prepare(tree,patch)
        with subprocess.Popen([str(SDK),str(tree/"probe/bin/Debug/net8.0/probe.dll")],cwd=tree,env=env,
                              stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding="utf8") as proc:
            try:
                results=replay(tree,pkg,proc,groups)
            finally:
                proc.stdin.close()
            assert proc.wait(timeout=30)==0
    write(HERE/"verified.json",dict(base=BASE,live=False,order="INFERRED",jobChecks=42*len(results),results=results))
    print({k:(r["gil"],r["exp"]) for k,r in results.items()})


if __name__=="__main__":
    main()
