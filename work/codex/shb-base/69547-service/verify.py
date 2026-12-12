"""Offline walkthrough of 69547 including all three main visits."""
from pathlib import Path
import sys
import shutil
import json
from tempfile import TemporaryDirectory
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"68876-service"))
import objectives
from objectives import HAND,WORK,scope,read,driver,flight,prior,spot,batch,walking


def route():
    intro=HERE.parent/"69547-intro"
    assert json.loads(json.dumps(batch.module(intro).checked()))==read(intro/"verified.json")
    r,=[v for v in flight.build()[0] if v["quest"]==69547]
    assert r["eligible"] and r["after"]==255 and r["stage"]==4 and r["needsZero"] and r["zero"]
    physical,=[v for v in batch.module(HAND/"duty-physical-entry").inputs()[0] if v["quest"]==69547 and v["located"]]
    assert all(r[k]==physical[k] for k in ["stage","slot","zone","content","cfc","area","areaSlot"])
    trace,=[v for v in batch.objective_cases(batch.module(HAND/"duty-service").bindings()) if v["quest"]==69547]
    assert trace["candidate"]==[9741,12299] and trace["texts"]==list(range(25900,25906)) and trace["todo"]==20
    assert trace["listener"]==r["slot"]==18 and r["cfc"]==746 and r["zone"]==933
    reward,=[v for v in read(HAND/"duty-reward-quality/verified.json")["rows"] if v["id"]==69547]
    assert reward["original"] and not reward["optionalItems"] and not reward["items"] and reward["gil"]==4000
    assert [r[k] for k in ("area","areaSlot","npc","level","receiverArea","receiverSlot","scene","wind")]==[399,25,1035381,8538304,399,27,29,0]
    meta=batch.module(intro)
    def actor(level,slot):
        (zone,obj),=[(z,data[level][1]) for z,data in meta.spots.items() if level in data]
        return [obj,level,zone,slot]
    def cast(level,slot,scene,levels,first):
        return spot(actor(level,slot),scene,[actor(v,first+i) for i,v in enumerate(levels)])
    start=cast(8538287,None,1,[8538286,8538288,8538289],0)
    steps=[cast(8538296,3,5,[8538294,8538295,8538297],4),
           cast(5851082,7,10,[8538327,8538328,8538329,8538330],8),
           cast(8538303,12,15,[8538304,8538305,8538306,8538307],13)]
    steps[-1]["prompt"]=physical["expected"]
    assert steps[-1]["prompt"]==dict(scene=15,method="LogMessageContentOpen",content=76,image=938)
    return dict(**r,name="Workshop",prior=69546,minimum=80,following=69548,
                start=start,steps=steps,before=27,movies=[2433],end=spot(actor(8538304,27),29,gate=False),
                follow=cast(8538304,None,1,[8538305,8538307],0),trade=0,item=0,door=physical["obj"],gil=4000,trace=trace)


def program(d):
    # Reuse the generic objective probe. It reads all visits at runtime from walk.json.
    src=objectives.program(dict(d,steps=d["steps"][:1]))
    start=src.index("        No(svc.AdvanceWalk")
    stop=src.index("        visited.Add(stage+1);",start)
    before=src[start:stop].replace("svc.AdvanceWalk(Op(),plan,k,stage,","Speak(Op(),").replace(
        "svc.AdvanceWalk(op,plan,k,stage,","Speak(op,")
    assert "AdvanceWalk" not in before
    extra="""        var film=e.Visit with {Cast=new(6,[],[],[2432])};
        QuestOutcome Speak(Operation o,R.WalkVisit p,bool on=false)=>
            svc.WorkshopTalk(o,k,stage,p,stage==1?film:null,stage==1?true:null,on);
"""
    anchor="        var op=Op();"
    assert before.count(anchor)==1
    before=before.replace(anchor,"""        No(Speak(Op(),Visit(k,x.Steps[stage%x.Steps.Length]),true));
        if(stage==1)
        {
            No(svc.WorkshopTalk(Op(),k,stage,e,null,true,true));
            No(svc.WorkshopTalk(Op(),k,stage,e,film,null,true));
            No(svc.WorkshopTalk(Op(),k,stage,e,film,false,true));
            foreach(var alt in new[]{film with {Key=follow},film with {Target=x.End.Target},
                film with {Cancelled=true},film with {Cast=new(6,[],[],[2433])},
                film with {Finished=null},film with {SeqZero=null},e.Visit})
                No(svc.WorkshopTalk(Op(),k,stage,e,alt,true,true));
        }
        else No(svc.WorkshopTalk(Op(),k,stage,e,film,true,true));
"""+anchor)
    return src[:start]+extra+before+src[stop:]


def run(here,d,baseline):
    planPatch=objectives.plan(here,d)
    scene=walking.write_patch(here/"scene.patch","WorkshopTalk",(here/"WorkshopTalk.cs.in").read_text(encoding="utf8"))
    scope.BASE=scope.full.BASE=flight.BASE=baseline
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]
    original=HAND/"flight-currents/flight-currents.patch"
    stack+=[original,walking.HERE/"walk.patch",planPatch,scene]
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
    assert result["visited"]==[1,2,3,4,5,255]
    assert result["wins"]==result["returns"]==1
    assert result["next"]==d["following"] and result["gil"]==d["gil"] and result["credit"]==int(d["wind"]!=0)
    assert result["tradeGuards"]==(12 if d["trade"] else 0)
    assert result["actions"]==sum(s["action"]!=None for s in d["steps"])
    assert result["questions"]==sum(s["ask"] for s in d["steps"])
    out=dict(base=baseline,live=False,registered=False,synthetic=True,
             patches=[p.relative_to(WORK).as_posix() for p in stack],itinerary=d,result=result)
    (here/"verified.json").write_text(json.dumps(out,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)

if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run(HERE,route(),"97d19f1")
