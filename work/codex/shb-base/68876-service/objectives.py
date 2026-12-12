"""Offline object -> tracked objectives -> arrival -> handoff, only for the two audited records."""
from pathlib import Path
import sys
import shutil
import json
from tempfile import TemporaryDirectory
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(WORK/"hw-base/67183-service"))
import single
from single import walking,scope,read,driver,flight,prior,spot
batch=walking.batch


def route(n):
    assert n in (68876,69157)
    src=read(HERE.parent/"ritual-objects/verified.json")
    assert not src["live"] and not src["registered"]
    row=src["quests"][str(n)]
    follow=src["quests"][str(n+1)]
    r,=[r for r in flight.build()[0] if r["quest"]==n]
    assert r["eligible"] and r["needsZero"] and r["zero"] and r["after"]==255 and r["stage"]==2
    assert r["receiverArea"]==r["area"]==r["wind"]==row["start"][2] and r["required"]==9
    assert r["areaSlot"]==row["stage3"] and r["slot"]==row["stage2"]
    physical,=[v for v in batch.module(HAND/"duty-physical-entry").inputs()[0] if v["quest"]==n and v["located"]]
    assert all(physical[k]==r[k] for k in ["stage","slot","zone","content","cfc","area","areaSlot"])
    assert physical["obj"]==row["door"] and physical["expected"]["scene"]==row["prompt"]["scene"]
    proof,=[v for v in batch.objective_cases(batch.module(HAND/"duty-service").bindings()) if v["quest"]==n]
    assert proof["candidate"] and len(proof["texts"])==len(set(proof["texts"]))==6
    assert proof["listener"]==r["slot"] and proof["cfc"]==row["cfc"] and proof["content"]==row["content"]
    reward,=[v for v in read(HAND/"duty-reward-quality/verified.json")["rows"] if v["id"]==n]
    assert reward["original"] and not reward["optionalItems"] and not reward["items"] and reward["gil"]==row["gil"]
    tc=batch.module(HAND/"quest-reward-quality-audit")
    defs={k:v[1] for k,v in tc.proposals().items() if k in (n,n+1)}
    assert all(not d["enabled"] and d["requirements"]["previous"]==[i-1] for i,d in defs.items())
    assert defs[n]["level"]==defs[n+1]["level"]
    assert [(e["seq"],e["type"]) for e in defs[n]["steps"]]==[
        (0,"accept"),(1,"interact-eobj"),(2,"unresolved"),(3,"unresolved"),(255,"report")]
    assert row["report"]==[r["npc"],r["level"],r["receiverArea"],r["receiverSlot"]]
    assert row["end"]["scene"]==r["scene"]
    scenes={i:{s["scene"]:s["steps"] for s in read(driver.ROOT/f"data/story/scenes/{i}.json")["scenes"]} for i in (n,n+1)}
    def make(i,person,scene,**kw):
        calls=scenes[i][scene["scene"]]
        for kind,key in [("bind","bound"),("spawn","created")]:
            assert sum(c["kind"]==kind for c in calls)==len(scene[key])
        return spot(person,scene["scene"],scene["bound"],scene["created"],**kw)
    for i in (n,n+1):
        assert any(c["kind"]=="quest_accepted" for c in scenes[i][1])
        assert any(c["kind"]=="quest_offer" for c in scenes[i][0])
    start=make(n,row["start"],row["cast"])
    step=make(n,row["target"],row["prompt"],action=row["action"])
    step["prompt"]=physical["expected"]
    assert step["target"]["level"]!=row["door"]["level"] and step["target"]["npc"]!=row["door"]["eobj"]
    back=row["back"]
    assert [mov for c in scenes[n][back] if c["kind"]=="cutscene" for mov in c["cutsceneIds"]]==[row["movie"]]
    end=make(n,row["report"],row["end"],gate=False)
    following=make(n+1,follow["start"],follow["cast"])
    return dict(**r,name="Qitana" if n==68876 else "Malikah",prior=n-1,minimum=defs[n]["level"],following=n+1,
                start=start,steps=[step],before=back,movies=[row["movie"]],end=end,follow=following,trade=0,item=0,
                door=row["door"],gil=row["gil"],trace=proof)


def plan(here,d):
    # The shared WalkPlan already has an objective flag. Require it for both duties.
    args=[d["quest"],d["prior"],d["following"],d["start"],d["steps"],d["before"],d["movies"],d["end"],d["follow"],True]
    src="""namespace Reimagined.Runs;

public sealed partial class RunService
{
    public sealed partial class WalkPlan
    {
        public static WalkPlan %s {get;}=new(
            %s);
    }
}
"""%(d["name"],",\n            ".join(map(walking.code,args)))
    return walking.write_patch(here/"plan.patch","Walk"+d["name"],src)


def program(d):
    src=single.program(d)
    # With exactly one intermediate visit the next cyclic index is itself.
    wrong="Visit(k,x.Steps[stage%x.Steps.Length])"
    assert src.count(wrong)==1 and len(d["steps"])==1
    src=src.replace(wrong,"Visit(k,x.End)")
    src=src.replace("if(cast.Bound.Length>1)", """if(cast.Created.Length>1)
        {
            yield return at with {Visit=v with {Cast=cast with {Created=cast.Created[1..]}}};
            yield return at with {Visit=v with {Cast=cast with {Created=cast.Created.Reverse().ToArray()}}};
        }
        if(cast.Bound.Length>1)""")
    proof=d["trace"]
    name,base=proof["candidate"]
    first="""    var observed=new E.Actor(t,321,%d,%d);
    var last=new E.Last(observed,observed,true);
    int[] texts=%s;
    var marks=texts.Select((text,i)=>new E.Mark(t,%d,i,text,true)).ToArray();
    var proofSet=new E.Evidence(marks,last,verdict);
"""%(name,base,json.dumps(proof["texts"]),proof["todo"])
    assert src.count("    S.Win win;")==1
    src=src.replace("    S.Win win;",first+"    S.Win win;")
    a=src.index("        Hold(svc.WalkWon")
    z=src.index("        var accepted=svc.WalkWon",a)
    tail=src.index("        Check(accepted.Accepted",z)
    checks=src[a:z].replace(",enabled:true)",",proofSet,true)").replace(",display,verdict));",",display,verdict,proofSet));")
    checks+="""
        Hold(svc.WalkWon(Op(),plan,k,entry,display,verdict,enabled:true));
        foreach(var bad in new[]{proofSet with {Marks=marks[1..]},proofSet with {Marks=marks.Reverse().ToArray()},
            proofSet with {Last=last with {DeathConfirmed=null}},proofSet with {Last=last with {Defeated=observed with {RuntimeId=999}}},
            proofSet with {Verdict=verdict with {Won=false}},proofSet with {Last=last with {Appeared=observed with {BaseId=1}}}})
            Hold(svc.WalkWon(Op(),plan,k,entry,display,verdict,bad,true));
        for(int i=0;i<marks.Length;i++)
        {
            var altered=marks.ToArray();
            altered[i]=marks[i] with {Completed=null};
            Hold(svc.WalkWon(Op(),plan,k,entry,display,verdict,proofSet with {Marks=altered},true));
            altered[i]=marks[i] with {Ticket=t with {Session=a with {Instance=599}}};
            Hold(svc.WalkWon(Op(),plan,k,entry,display,verdict,proofSet with {Marks=altered},true));
        }
        var accepted=svc.WalkWon(Op(),plan,k,entry,display,verdict,proofSet,true);
"""
    return src[:a]+checks+src[tail:]


def run(here,d,baseline):
    planPatch=plan(here,d)
    scope.BASE=scope.full.BASE=flight.BASE=baseline
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]
    original=HAND/"flight-currents/flight-currents.patch"
    stack+=[original,walking.HERE/"walk.patch",planPatch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        (tree/"walk.json").write_text(json.dumps(d),encoding="utf8")
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/TestOnly.cs")
    extra=prior.contacts.extra()+["data/original-client/travel","config/travel/flight.json"]
    with TemporaryDirectory(dir=here) as tmp:
        root=Path(tmp)
        (root/"Probe.cs").write_text(program(d),encoding="utf8")
        flightPatch=flight.flight(root)
        result=driver.replay(root,baseline,[flightPatch if p==original else p for p in stack],setup,extra)
    assert result["wins"]==result["returns"]==1
    assert result["next"]==d["following"] and result["gil"]==d["gil"] and result["credit"]==int(d["wind"]!=0)
    assert result["tradeGuards"]==(12 if d["trade"] else 0)
    assert result["actions"]==sum(s["action"]!=None for s in d["steps"])
    assert result["questions"]==sum(s["ask"] for s in d["steps"])
    out=dict(base=baseline,live=False,registered=False,synthetic=True,
             patches=[p.relative_to(WORK).as_posix() for p in stack],itinerary=d,result=result)
    (here/"verified.json").write_text(json.dumps(out,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
