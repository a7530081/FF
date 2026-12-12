"""Shared offline driver for explicitly enumerated routes. Inputs are supplied TC records."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys
import shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as batch
from verify import scope,read,driver
flight=batch.module(HAND/"duty-turn-in")
prior=batch.module(HAND/"contact-complete")


def actor(v):
    return dict(zip(("npc","level","area","slot"),v,strict=True))


def spot(target,scene,bound=(),created=(),markers=(),hidden=(),action=None,ask=False,gate=True):
    return dict(target=actor(target),cast=dict(scene=scene,bound=[actor(a) for a in bound],created=list(created),movies=[]),
                markers=list(markers),hidden=list(hidden),action=action,ask=ask,hasGate=gate,prompt=None)


def code(v):
    if isinstance(v,dict):
        return "new("+",".join(map(code,v.values()))+")"
    if isinstance(v,list):
        return "["+",".join(map(code,v))+"]"
    return json.dumps(v)


def prepare(q,nxt,name,start,steps,before,report,following,trade=0,item=0):
    assert name.isidentifier() and name.isascii()
    r,=[r for r in flight.build()[0] if r["quest"]==q]
    assert r["eligible"] and r["after"]==255 and r["stage"]==len(steps)+1 and r["needsZero"] and r["zero"]
    physical,=[v for v in batch.module(HAND/"duty-physical-entry").inputs()[0] if v["quest"]==q and v["located"]]
    assert all(r[k]==physical[k] for k in ["stage","slot","zone","content","cfc","area","areaSlot"])
    trace,=[v for v in batch.objective_cases(batch.module(HAND/"duty-service").bindings()) if v["quest"]==q]
    assert trace["candidate"] is None and not trace["texts"]
    assert physical["expected"] and physical["expected"]["content"]==r["content"]
    steps[-1]["prompt"]=physical["expected"]
    assert report["target"]==actor((r["npc"],r["level"],r["receiverArea"],r["receiverSlot"]))
    assert report["cast"]["scene"]==r["scene"]
    reward,=[v for v in read(HAND/"duty-reward-quality/verified.json")["rows"] if v["id"]==q]
    assert reward["original"] and not reward["optionalItems"] and not reward["items"]
    tc=batch.module(HAND/"quest-reward-quality-audit")
    defs={k:v[1] for k,v in tc.proposals().items() if k in (q,nxt)}
    native=tc.u.native("Quest",{q,nxt},{"IssuerStart","IssuerLocation","PreviousQuest[0]","ClassJobLevel[0]","ClassJobCategory0"}|
        {f"QuestListenerParams[{i}].{v}" for i in range(64) for v in ("ActorSpawnSeq","Listener")})
    numbered=[(q,0,start)]+[(q,i,s) for i,s in enumerate(steps,1)]+[(q,255,report),(nxt,0,following)]
    levels=tc.u.native("Level",{a["level"] for _,_,s in numbered for a in [s["target"]]+s["cast"]["bound"]},
                       {"Type","Object","Territory"})
    scenes={i:{s["scene"]:s["steps"] for s in read(driver.ROOT/f"data/story/scenes/{i}.json")["scenes"]} for i in (q,nxt)}
    def clips(s):
        return [v for event in s if event["kind"]=="cutscene" for v in event["cutsceneIds"]]
    for i,stage,s in numbered:
        record=defs[i]
        t=native[i]
        target=s["target"]
        scene=s["cast"]["scene"]
        calls=scenes[i][scene]
        assert calls and any(c["kind"]!="return" for c in calls)
        s["cast"]["movies"]=clips(calls)
        assert sum(c["kind"]=="bind" for c in calls)==len(s["cast"]["bound"])
        assert sum(c["kind"]=="spawn" for c in calls)==len(s["cast"]["created"])
        for a in [target]+s["cast"]["bound"]:
            assert levels[a["level"]]==dict(Type=45 if a["npc"]>=2000000 else 8,Object=a["npc"],Territory=a["area"])
            slots=[j for j in range(64) if t[f"QuestListenerParams[{j}].ActorSpawnSeq"]==stage and
                   t[f"QuestListenerParams[{j}].Listener"]==a["npc"]]
            assert slots==([] if a["slot"]==None else [a["slot"]]),(i,stage,a,slots)
        step,=[v for v in record["steps"] if v["seq"]==stage]
        if s["action"] is None:
            assert target["npc"] in [a["enpcBaseId"] for a in step["targetEnpc"]]
        else:
            assert target["npc"] in [a["eobjId"] for a in step["targetEobj"]]
        if stage==0:
            assert target["npc"]==t["IssuerStart"] and target["level"]==t["IssuerLocation"]
            assert record["requirements"]["previous"]==[t["PreviousQuest[0]"]]==([q-1] if i==q else [q])
            assert record["level"]==t["ClassJobLevel[0]"] and t["ClassJobCategory0"]==142
            assert any(c["kind"]=="quest_accepted" for c in calls)
            assert any(c["kind"]=="quest_offer" for c in scenes[i][0])
    movies=clips(scenes[q][before])
    assert movies and scenes[q][steps[-1]["prompt"]["scene"]]
    assert sum(c["kind"]=="quest_reward" for c in scenes[q][report["cast"]["scene"]])==1
    assert sum(c["kind"]=="quest_completed" for c in scenes[q][report["cast"]["scene"]])==1
    case=dict(**r,name=name,prior=q-1,minimum=defs[q]["level"],following=nxt,start=start,steps=steps,before=before,
              movies=movies,end=report,follow=following,trade=trade,item=item,door=physical["obj"],gil=reward["gil"])
    return case


def write_patch(path,target,source):
    lines=source.strip().splitlines()
    dest="src/Reimagined.Runs/"+target+".cs"
    raw="\n".join([f"diff --git a/{dest} b/{dest}","new file mode 100644","--- /dev/null","+++ b/"+dest,
                   f"@@ -0,0 +1,{len(lines)} @@",*["+"+s for s in lines]])+"\n"
    path.write_text(raw,encoding="utf8",newline="\n")
    return path


def make(tree,d):
    name=d["name"]
    args=[d["quest"],d["prior"],d["following"],d["start"],d["steps"],d["before"],d["movies"],d["end"],d["follow"],
          False,d["trade"],d["item"]]
    src="""namespace Reimagined.Runs;

public sealed partial class RunService
{
    public sealed partial class WalkPlan
    {
        public static WalkPlan %s {get;}=new(
            %s);
    }
}
"""%(name,",\n            ".join(map(code,args)))
    return write_patch(tree/"plan.patch","Walk"+name,src)


def program(d):
    parent=d["quest"]==67153
    code=(HERE/"Probe.cs").read_text(encoding="utf8")
    if parent:
        first=(HAND/"contact-complete/Probe.cs").read_text(encoding="utf8")
        block=first[first.index("var cases="):first.index("        var next=svc.AcceptFollowingContact")]
        block=block.replace("foreach(var c in cases)","foreach(var c in cases.Where(c=>c.Quest==67152))")
        block+="""
        Check(c.Next==67153 && c.Quest==67152 && pick==-1,"parent");
        parentPath=Path.GetFullPath($"complete-{id}-{pick}.json");
    }
}
"""
        block='string parentPath="";\n'+block+'Launch(parentPath,false);\n'
        records=first[first.index("record Case("):]
    else:
        first=(HAND/"contact-complete/Probe.cs").read_text(encoding="utf8")
        block=first[first.index("var paths="):first.index("M.Person[] Actors")]
        block+='Launch(Path.GetFullPath($"walk-{spec.Quest}.json"),true);\n'
        records=""
    return code.replace("/*PLAN*/",d["name"]).replace("/*START*/",block).strip()+"\n"+records


def run(here,d,baseline):
    parent=d["quest"]==67153
    if parent:
        write_patch(HERE/"walk.patch","ObservedWalk",(HERE/"ObservedWalk.cs.in").read_text(encoding="utf8"))
    plan=make(here,d)
    scope.BASE=scope.full.BASE=flight.BASE=baseline
    base_order=read(HAND/("contact-complete" if parent else "direct-start")/"verified.json")["patches"]
    stack=[WORK/p for p in base_order]
    if parent:stack.append(HAND/"direct-start/direct.patch")
    original=HAND/"flight-currents/flight-currents.patch"
    stack+=[original,HERE/"walk.patch",plan]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        (tree/"walk.json").write_text(json.dumps(d),encoding="utf8")
        if parent:
            (tree/"contacts.json").write_text(json.dumps([r for r in prior.cases() if r["quest"]==67152]),encoding="utf8")
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/TestOnly.cs")
    extra=prior.contacts.extra()+["data/original-client/travel","config/travel/flight.json"]
    with TemporaryDirectory(dir=here) as tmp:
        root=Path(tmp)
        (root/"Probe.cs").write_text(program(d),encoding="utf8")
        flightPatch=flight.flight(root)
        result=driver.replay(root,baseline,[flightPatch if p==original else p for p in stack],setup,extra)
    assert result["wins"]==result["returns"]==(2 if parent else 1)
    assert result["next"]==d["following"] and result["gil"]==d["gil"] and result["credit"]==int(d["wind"]!=0)
    out=dict(base=baseline,live=False,registered=False,synthetic=True,patches=[p.relative_to(WORK).as_posix() for p in stack],
             itinerary=d,result=result)
    (here/"verified.json").write_text(json.dumps(out,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
