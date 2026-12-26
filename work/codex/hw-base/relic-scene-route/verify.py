"""Replay the enabled trial by asking the actual front to choose every scene and feeding actual service results back."""
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import zipfile

from generate import HERE, PRIOR, QUEST, ROOT, core, make_patch, prior

BASE = "90b6ccb9d3a2fac592daf33924579672d00aa626"
SDK = ROOT/"work/engine_route/dotnet/dotnet.exe"
QUESTS = Path("data/original-client/quests")
FRONT = Path("work/original-client-run")
MODULES = ("event_flow","scene_flow","event_packets","inventory_packets","e3_exp")


def assemble(tree):
    paths=["src/Reimagined.Runs","data/jobs",
           "data/original-client/items","data/original-client/charamake-tc.json",
           QUESTS/"playable.json",QUESTS/"quest-exp.json",*[FRONT/(name+".py") for name in MODULES]]
    with zipfile.ZipFile(io.BytesIO(prior.run(["git","archive","--format=zip",BASE,*paths],ROOT))) as z:
        z.extractall(tree)
    env={key:v for key,v in os.environ.items() if not key.startswith("OF_")}
    env.update(GIT_CEILING_DIRECTORIES=str(HERE),DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"),NUGET_PACKAGES=str(tree/"packages"),
               DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_NOLOGO="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
    patch=make_patch()
    for options in (["--check"],[]):
        prior.run(["git","apply","--no-index",*options,patch],tree,env)
    package=tree/"tools/relic-scene-route"
    shutil.copytree(package/"trial",tree/QUESTS/"trial")
    shutil.copyfile(PRIOR/"Fixture.cs",tree/"src/Reimagined.Runs/Fixture.cs")
    probe=tree/"probe"
    probe.mkdir()
    shutil.copyfile(HERE/"Probe.cs",probe/"Program.cs")
    shutil.copyfile(package/"RelicGate.cs",probe/"RelicGate.cs")
    base=core.read(tree/QUESTS/"playable.json")
    base["quests"].append(core.read(package/"trial/67747.json"))
    core.write(tree/QUESTS/"candidate.json",base)
    (probe/"probe.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net8.0</TargetFramework>
    <OutputType>Exe</OutputType>
    <ImplicitUsings>enable</ImplicitUsings>
  </PropertyGroup>
  <ItemGroup>
    <ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/>
  </ItemGroup>
</Project>""",encoding="utf8")
    config=tree/"offline.config"
    config.write_text("<configuration><packageSources><clear/></packageSources></configuration>",encoding="utf8")
    prior.run([SDK,"restore","--configfile",config,"--disable-build-servers"],probe,env)
    prior.run([SDK,"build","--disable-build-servers","--no-restore","-p:UseSharedCompilation=false"],probe,env)
    return env,package


def read_answer(proc):
    value=proc.stdout.readline()
    if not value:
        raise RuntimeError("service probe exited before reply")
    return json.loads(value)


def scene(flow, expected, step):
    assert not step.rules and QUEST in flow.open,step.notes
    run=flow.open[QUEST].ctx["run"]
    assert run.cur==expected and not run.done
    assert sum(name=="EventPlay" for name,_,_ in step.packets)==1
    return run.cur


def complete_step(step):
    assert step.finished==[QUEST] and not step.rules,(step.notes,step.rules)
    assert sum(name=="EventFinish" for name,_,_ in step.packets)==1


def submit(proc,flow,step,expected_op):
    message,=step.rules
    assert message["op"]==expected_op and not step.finished
    proc.stdin.write(json.dumps(message)+"\n")
    proc.stdin.flush()
    result=read_answer(proc)
    assert result["answer"]["accepted"] is True
    ack=flow.on_rules(dict(result["answer"],type="quest-result",ctx=message["ctx"]))
    assert sorted(flow.mirror.completed)==sorted(result["state"]["completed"])
    assert {q:e["seq"] for q,e in flow.mirror.active.items()}=={e["quest"]:e["seq"] for e in result["state"]["active"]}
    return result,ack


def replay(tree, env, package):
    sys.path[:0]=[str(tree/FRONT),str(package)]
    import event_flow as front
    import scene_flow
    import route
    book=tree/QUESTS
    def install(plans, enabled=False):
        if enabled is not True or not plans.scenes_new or plans.get(QUEST) is not None:
            return []
        plans.quests[QUEST]=core.read(book/"trial/67747.json")
        return [QUEST]
    plans=front.QuestPlans.load(book/"playable.json",scenes_new=True)
    assert install(plans)==[] and plans.get(QUEST) is None
    old=front.QuestPlans.load(book/"playable.json",scenes_new=False)
    assert install(old,True)==[]
    assert install(plans,True)==[QUEST]
    docs=scene_flow.SceneDocs(book/"trial/scenes")
    mirror=front.QuestMirror()
    issuer,receiver=route.ROW["placements"]
    def area(p):
        table=front.NpcTable({"territory":p["territoryId"],"npcs":[dict(p,instanceId=p["levelRow"])]})
        return front.EventFlow(table,plans,mirror,scene_docs=docs),(1<<32)|p["levelRow"]

    flow,target=area(issuer)
    results={}
    with subprocess.Popen([str(SDK),str(tree/"probe/bin/Debug/net8.0/probe.dll")],cwd=tree,env=env,
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding="utf8") as proc:
        state=read_answer(proc)
        mirror.apply_sync(state)
        assert not mirror.active and mirror.completed=={67205} and mirror.job_id==19,state
        for job in range(1,43):
            mirror.job_id=job
            assert route.eligible_talk(flow.table,mirror,target,enabled=True)==(job in route.ROW["jobs"])
        mirror.apply_sync(state)
        assert not route.eligible_talk(flow.table,mirror,target)
        assert not route.eligible_talk(flow.table,mirror,(1<<32)|1013713,enabled=True)
        assert not route.eligible_talk(flow.table,mirror,target+1,enabled=True)
        assert route.eligible_talk(flow.table,mirror,target,enabled=True)
        # Baseline tries the quest's first target if resolution failed. Isolate that observation.
        bare,_=area(issuer)
        assert scene(bare,0,bare.on_talk(target+1,QUEST))==0
        assert route.dispatch(flow,target+1,enabled=True) is None and not flow.open
        assert route.dispatch(flow,target) is None and not flow.open
        def start():
            return route.dispatch(flow,target,enabled=True)
        def reply_to(number,status,payload):
            return flow.on_scene_return(QUEST,number,status,payload+[17,23])
        for reply in ([],[0]):
            offer=scene(flow,0,start())
            complete_step(reply_to(offer,0,reply))
            assert not mirror.active
        offer=scene(flow,0,start())
        accept=reply_to(offer,0,[1])
        accepted,ack=submit(proc,flow,accept,"accept")
        follow=scene(flow,1,ack)
        complete_step(reply_to(follow,0,[]))
        assert accepted["change"]==0 and mirror.active[QUEST]["seq"]==255
        assert not route.eligible_talk(flow.table,mirror,target,enabled=True)
        # A new synthetic territory context reuses the same service state, not simulated movement.
        flow,target=area(receiver)
        assert route.eligible_talk(flow.table,mirror,target,enabled=True)
        assert not route.eligible_talk(flow.table,mirror,(1<<32)|1016135,enabled=True)
        for wrong in (1013713,1016136,1003075):
            assert docs.interaction(QUEST,255,actor_id=wrong) is None
        for status,reply in ((0,[0]),(0,[]),(1,[1,0])):
            report=scene(flow,2,start())
            complete_step(reply_to(report,status,reply))
            assert mirror.active[QUEST]["seq"]==255 and QUEST not in mirror.completed
        report=scene(flow,2,start())
        response=reply_to(report,0,[1,0])
        completed,ack=submit(proc,flow,response,"complete")
        complete_step(ack)
        assert completed["change"]==1071 and QUEST in mirror.completed and QUEST not in mirror.active
        assert not reply_to(report,0,[1,0]).rules
        assert not route.eligible_talk(flow.table,mirror,target,enabled=True)
        complete_step(flow.on_talk(target,QUEST))
        proc.stdin.close()
        assert proc.wait(timeout=30)==0
        results=dict(selected=[offer,follow,report],accepted=accepted["answer"]["entry"]["seq"],
                     rewardGil=completed["change"],completed=sorted(mirror.completed))
    return dict(base=BASE,quest=QUEST,trial="INFERRED",nativeGameTested=False,originalDispatchProven=False,
                input=route.ROW,negativeOfferReplies=2,negativeReportReplies=3,jobChecks=42,
                bareUnknownTargetOffers=True,guardRejectsUnknownTarget=True,serviceReplay=results)


if __name__=="__main__":
    for key in list(os.environ):
        if key.startswith("OF_"):
            del os.environ[key]
    with TemporaryDirectory(dir=HERE) as folder:
        tree=Path(folder)
        env,package=assemble(tree)
        summary=replay(tree,env,package)
    (HERE/"verified.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
    print(summary["serviceReplay"])
