"""Join the real C# planner's decisions to the same Python attempt in an isolated fixture."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
HANDOFF=HERE.parent
CODEX=HANDOFF.parent
ROOT=CODEX.parents[1]
def run(args, cwd, env=None):
    return subprocess.run([str(a) for a in args],cwd=cwd,env=env,stdout=subprocess.PIPE,check=True).stdout

base=run(["git","rev-parse","origin/main"],ROOT).decode().strip()
with TemporaryDirectory(dir=HERE) as tmp:
    tree=Path(tmp)
    run(["git","init","-q"],tree)
    for p in (CODEX/"arr-post/duty-867/cfc-867.patch", HANDOFF/"solo-instances/solo-instances.patch",
              HANDOFF/"solo-party/solo-party.patch", HANDOFF/"solo-eligibility/eligibility.patch",
              HANDOFF/"r10-roundcheck/waypoints/entrances.patch", CODEX/"arr-post/solo-prompts/prompt.patch",
              HANDOFF/"solo-prompts/solo-prompts.patch",HANDOFF/"director-families/director-families.patch",
              HANDOFF/"solo-session/session.patch",HERE/"registration.patch"):
        run(["git","apply",p],tree)
    src=tree/"src/Reimagined.Runs"
    tracked="src/Reimagined.Runs/ClientDuties.cs"
    (src/"ClientDuties.cs").write_bytes(run(["git","show",base+":"+tracked],ROOT))
    (src/"Program.cs").write_bytes((HERE/"Plans.cs").read_bytes())
    project=src/"Plans.csproj"
    project.write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><ImplicitUsings>enable</ImplicitUsings><Nullable>enable</Nullable></PropertyGroup></Project>',encoding="utf8")
    cfg=src/"offline.config"
    cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>',encoding="utf8")
    sdk=ROOT/"work/engine_route/dotnet/dotnet.exe"
    env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"),NUGET_PACKAGES=str(tree/"nuget"),DOTNET_NOLOGO="1",
             DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
    run([sdk,"restore",project,"--configfile",cfg,"--disable-build-servers"],src,env)
    data=json.loads(run([sdk,"run","--project",project,"--no-restore","--disable-build-servers",
                         "-p:UseSharedCompilation=false","--",tree],src,env).decode().strip().splitlines()[-1])
    plans={(r["cfc"],r["job"],r["level"]):r["admitted"] for r in data}
    minimum={r["cfc"]:r["minimum"] for r in data}
    assert len(plans)==198 and len(minimum)==33
    sys.path[:0]=[str(tree),str(tree/"tools/solo-entrance-observation")]
    from ranked_solo_session import RankedSoloSessions
    from solo_session import ROUTES
    placements=json.loads((tree/"tools/solo-entrance-observation/entrances.json").read_bytes())
    state={}
    approvals=[]
    def plan(character,cfc):
        approvals.append((character,cfc))
        job,level=state[character]
        return plans[cfc,job,level]
    mgr=RankedSoloSessions(plan,enabled=True)
    summary=[]
    for e in placements:
        q=e["quest"]
        r=ROUTES[q]
        cfc=r["cfc"]
        min_level=minimum[cfc]
        for attempt,(job,level) in enumerate(((19,min_level),(36,min_level),(8,min_level),(19,min_level-1)),1):
            char=q
            state[char]=(19,min_level)
            assert mgr.source(char,attempt,q,r["sequence"],e["territory"],e["actor"],e["level"],min_level,ttl=60)
            assert mgr.scene(char,attempt,q,r["scene"],r["content"])
            assert mgr.answer(char,attempt,True)
            # The actor's current job or level changes AFTER confirmation and BEFORE arrival.
            state[char]=(job,level)
            instance=q*10+attempt
            assert not mgr.arrival(char,attempt,cfc,r["zone"]+1,instance)
            ok=mgr.arrival(char,attempt,cfc,r["zone"],instance)
            assert ok == plans[cfc,job,level]
            finish=(char,attempt,q,r["sequence"],cfc,r["zone"],instance,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",r["content"])
            assert mgr.result(*finish)==ok and not mgr.result(*finish)
            if not ok:
                state[char]=(19,min_level)
                assert not mgr.arrival(char,attempt,cfc,r["zone"],instance)
            summary.append(dict(cfc=cfc,job=job,level=level,recognized=ok))
    assert len(approvals)==len(summary)==132 and sum(r["recognized"] for r in summary)==37
    report=dict(base=base,accepted=37,refused=95,cases=summary)
    (HERE/"verified.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    print("33 duties, 132 observed arrivals, 37 accepted, 95 refused")
