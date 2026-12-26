"""Reproduce the single-credit issue; check the five separate native conversation variables."""
import gzip
from hashlib import sha256
import io
import json
import math
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import zipfile

HERE=Path(__file__).resolve().parent
ARR=HERE.parent
WORK=ARR.parent
ROOT=WORK.parents[1]
BASE="fe358002ec727df579702254b3e608ceff5497a9"
sys.path.insert(0,str(WORK/"hw-base/relic-scene-route"))
import generate as relic
core=relic.core
run=relic.prior.run
R10=relic.prior.native.SCHEMA.parents[3]/"modules"
SDK=ROOT/"work/engine_route/dotnet/dotnet.exe"
BOOK=Path("data/original-client/quests")
VARS=["UI8AL","UI8BH","UI8BL","UI8CH","UI8CL"]


def proof(tree):
    prior=core.read(tree/BOOK/"definitions-e25d.json")["quests"]
    old,=[r for r in prior if r["questId"]==70058]
    quest,=[r for r in core.read(tree/BOOK/"playable.json")["quests"] if r["questId"]==66711]
    side,=[r for r in core.read(tree/"tools/arr-two-step-zero/candidates.json")["quests"] if r["questId"]==66583]
    assert side["enabled"] is False and side["clientEvidenceComplete"] is False
    assert side["requirements"]["previous"]==quest["requirements"]["previous"]==[70058]
    assert old["receiver"]["enpcBaseId"]==1006692
    assert quest["issuer"]["enpcBaseId"]==side["issuer"]["enpcBaseId"]==1006693
    codes=core.rows("ENpcBase",[f"ENpcData[{i}]" for i in range(32)],{1006692,1006693,1007478})
    assert 70058 in codes[1006692].values() and 70058 not in codes[1006693].values()
    assert {66583,66711}<=set(codes[1006693].values()) and {66583,66711}<=set(codes[1007478].values())
    script=core.read(ROOT/"data/story/scenes/66711.json")
    raw=(ROOT.parent/"nj4h96"/script["source"]["raw"]).resolve()
    assert (ROOT.parent/"nj4h96/raw/luac").resolve() in raw.parents
    binary=raw.read_bytes()
    digest=sha256(binary).hexdigest()
    native=relic.prior.native
    funcs={p.path:p for p in native.iter_protos(native.parse(binary))}
    direct={}
    for method in ("IsAnnounce","IsAcceptEvent","GetTodoArgs","IsTodoChecked"):
        f,=native.registered(funcs,method)
        ops=list(map(native.decode_ins,f.code))
        reads=[(i,f.consts[c-256]) for i,(op,a,b,c) in enumerate(ops)
               if op=="SELF" and c>=256 and str(f.consts[c-256]).startswith("GetQuestUI8")]
        assert [r[1] for r in reads[:5]]==["GetQuest"+v for v in VARS]
        direct[method]=reads
    fields=core.fields()
    tc=core.rows("Quest",fields,{66711})[66711]
    assert tc["PreviousQuest[0]"]==70058 and tc["IssuerStart"]==1006693 and tc["TargetEnd"]==1007722
    assert tc["GilReward"]==939 and tc["ExpFactor"]==20
    choices=[(tc[f"OptionalItemReward[{i}]"],tc[f"OptionalItemCountReward[{i}]"]) for i in range(4)]
    assert choices==[(i["itemId"],i["count"]) for i in quest["rewards"]["optionalItems"]]
    assert not tc["OptionalItemReward[4]"] and not any(tc[f"OptionalItemIsHQReward[{i}]"] or tc[f"OptionalItemStainReward[{i}]"] for i in range(4))
    step=quest["steps"][1]
    assert step["seq"]==1 and step["type"]=="talk" and len(step["targetEnpc"])==len(step["todos"])==5
    speakers={p["levelRow"]:p["enpcBaseId"] for p in step["targetEnpc"]+[old["receiver"],quest["issuer"],quest["receiver"]]}
    levels=core.rows("Level",["Object","Type","Map","Territory","X","Y","Z"],set(speakers))
    for i,r in levels.items():
        assert (r["Type"],r["Territory"],r["Object"])==(8,212,speakers[i])
    def xyz(k):return [levels[k][c] for c in "XYZ"]
    distance=math.dist(xyz(4259227),xyz(4497337))
    assert distance<0.04 and levels[4259227]["Map"]==94 and levels[4497337]["Map"]==107
    contacts=[]
    for i,p in enumerate(step["targetEnpc"]):
        actor=p["enpcBaseId"]
        assert tc[f"TodoParams[{i}].ToDoLocation[0]"]==p["levelRow"] and tc[f"TodoParams[{i}].ToDoCompleteSeq"]==1
        assert tc[f"TodoParams[{i}].ToDoQty"]==step["todos"][i]["qty"]==0
        assert step["todos"][i]["counter"]==VARS[i]
        assert script["defines"][f"ACTOR{i+1}"]["value"]==actor
        for method in ("IsAcceptEvent","IsAnnounce"):
            reject,allow=script["hooks"][method]["steps"][2*i:2*i+2]
            assert reject["args"]==[False] and allow["args"]==[True]
            assert reject["condition"].endswith(f"p3 == ACTOR{i+1} and 1 <= p1:GetQuest{VARS[i]}(p0:GetQuestId())")
        match,=[item for item in step["interactions"] if item["actorId"]==actor]
        assert match["completesStep"] and [s["scene"] for s in match["playPlan"]]==[i+2]
        contacts.append(dict(quest=66711,territory=212,instance=p["levelRow"],npc=actor,scene=i+2,
                             hostConfirmed=True,inMainArea=True))
    assert side["receiver"]["enpcBaseId"]==contacts[-1]["npc"]==1007478
    with gzip.open(R10/"quest_execution/data/quest_progress_execution.jsonl.gz","rt",encoding="utf8") as f:
        line,ref=next((i,json.loads(s)) for i,s in enumerate(f,1) if i==1176)
    assert ref["quest_id"]==66711 and ref["callback_source_hashes"]==[digest]
    assert ref["official_server_progression_verified"] is False
    active=[c["actor_id"] for s in ref["steps"] if s["sequence"]==1 and s["interaction"]=="Interact"
            for c in s["remaining_consumers"] if c.get("actor_id")]
    assert active==[2001717]+[r["npc"] for r in contacts]
    core.write(tree/BOOK/"test.json",dict(registered=False,quests=[old,quest,side]))
    return contacts,dict(scriptSHA256=digest,readOperations=direct,r10Line=line,positions=levels,
                          issuerDistance=distance,choices=choices)


def at_doors(tree,actor):
    door=core.module("room_reference",tree/"tools/room-observer/observe.py")
    observations=door.Observations()
    legs=[]
    for index,(k,w,point) in enumerate([(70058,131090,4148347),(66583,131091,4148350)]):
        token,row=next((t,r) for t,r in door.DATA["steps"].items() if r["quest"]==k)
        d=door.DATA["doors"][str(row["door"])]
        assert row["seq"]==255 and d["warp"]==w and d["pop"]==point
        base=dict(actor=actor,session="one",event=f"cross-{index}")
        source=dict(base,order=index*2+1,zone=212,instance=d["instance"],base=row["door"],resolvedWarp=w,allowed=True)
        arrived=dict(base,order=index*2+2,zone=212,pop=point,confirmed=True)
        def check(recv):
            return observations.add(k,255,token,source,recv,enabled=True)
        assert check(dict(arrived,pop=4148350 if index==0 else 4148347)) is None
        assert check(dict(arrived,actor="other")) is None
        leg=check(arrived)
        assert leg and leg["sameZone"] and not leg["questProgress"] and check(arrived) is None
        legs.append(dict(leg,actor=actor,order=arrived["order"]))
    main,=[r for r in door.DATA["steps"].values() if r["quest"]==66711]
    assert main["seq"]==1 and main["door"]==2001717 and main["skip"]=={"StepIf":{"ExtraCondition":"WakingSandsMainArea"}}
    return legs


def generate(contacts):
    rules=(HERE/"FiveSages.cs.in").read_text(encoding="utf8")
    values=[f'        ({c["npc"]}, {c["instance"]}, {c["scene"]}, "{v}"),' for c,v in zip(contacts,VARS,strict=True)]
    lines=rules.replace("{{TARGETS}}","\n".join(values)).rstrip().splitlines()
    p="src/Reimagined.Runs/FiveSages.cs"
    target=HERE/"five.patch"
    target.write_text("\n".join([f"diff --git a/{p} b/{p}","new file mode 100644","--- /dev/null","+++ b/"+p,
                            f"@@ -0,0 +1,{len(lines)} @@",*["+"+x for x in lines]])+"\n",encoding="utf8",newline="\n")
    return target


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
        def apply(path):
            run(["git","apply","--no-index",path],tree,env)
        apply(ARR/"two-step-zero/zero.patch")
        apply(ARR/"waking-sands-doors/observation.patch")
        contacts,measured=proof(tree)
        doors=[at_doors(tree,f"test-{i}") for i in range(4)]
        core.write(tree/"doors.json",doors)
        apply(generate(contacts))
        core.write(tree/"contacts.json",contacts)
        shutil.copyfile(WORK/"expansion-handoff/ultima-turn-in/Fixture.cs",tree/"src/Reimagined.Runs/Fixture.cs")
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
    output=dict(base=BASE,native=measured,live=False,seededQuest=70058,seededPhase=255,
                simulatedDoors=doors,simulatedContacts=contacts,replay=result)
    (HERE/"verified.json").write_text(json.dumps(output,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    main()
