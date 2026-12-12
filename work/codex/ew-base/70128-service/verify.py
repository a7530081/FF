"""Offline walkthrough of 70128 with independent dispatch and travel receipts."""
from pathlib import Path
import sys
import shutil
import json
from tempfile import TemporaryDirectory
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"shb-base/68876-service"))
import objectives
from objectives import HAND,WORK,scope,read,driver,flight,prior,spot,batch,walking


def route():
    intro=HERE.parent/"70128-intro"
    assert json.loads(json.dumps(batch.module(intro).checked()))==read(intro/"verified.json")
    r,=[v for v in flight.build()[0] if v["quest"]==70128]
    assert r["eligible"] and r["after"]==255 and r["stage"]==4 and not r["needsZero"] and not r["zero"]
    physical,=[v for v in batch.module(HAND/"duty-physical-entry").inputs()[0] if v["quest"]==70128 and v["located"]]
    assert all(r[k]==physical[k] for k in ["stage","slot","zone","content","cfc","area","areaSlot"])
    trace,=[v for v in batch.objective_cases(batch.module(HAND/"duty-service").bindings()) if v["quest"]==70128]
    assert trace["candidate"]==[11372,14789] and trace["texts"]==list(range(33900,33906)) and trace["todo"]==50
    assert trace["listener"]==r["slot"]==24 and r["cfc"]==869 and r["zone"]==1070
    reward,=[v for v in read(HAND/"duty-reward-quality/verified.json")["rows"] if v["id"]==70128]
    assert reward["original"] and not reward["optionalItems"] and not reward["items"] and reward["gil"]==5572
    assert [r[k] for k in ("area","areaSlot","npc","level","receiverArea","receiverSlot","scene","wind")]==[1089,39,1042063,9328440,1089,41,44,0]
    meta=batch.module(intro)
    def actor(level,slot):
        (zone,obj),=[(z,data[level][1]) for z,data in meta.spots.items() if level in data]
        return [obj,level,zone,slot]
    start=spot(actor(9160828,None),1,gate=False)
    visits=[spot(actor(9327981,0),2,[actor(9328028,2),actor(9328027,1),actor(9328030,3)],
                 created=read(intro/"verified.json")["created"],hidden=[1042310,1042311,1042312]),
            spot(actor(9160609,4),7,ask=True),
            spot(actor(9328217,9),12)]
    visits[2]["cast"]["movies"]=[2886]
    visits[2]["prompt"]=physical["expected"]
    assert visits[2]["prompt"]==dict(scene=13,method="LogMessageContentOpen",content=88,image=1113)
    return dict(**r,name="Trace",prior=70071,minimum=90,following=70129,start=start,steps=visits,before=42,movies=[2887],
                end=spot(actor(9328440,41),44,gate=False),follow=spot(actor(9328441,None),1,created=[1026571,1036120]),
                trade=0,item=0,door=physical["obj"],gil=5572,trace=trace)


def program(d):
    # Reuse the generic objective probe. It reads all visits at runtime from walk.json.
    src=objectives.program(dict(d,steps=d["steps"][:1]))
    start=src.index("        No(svc.AdvanceWalk")
    stop=src.index("        visited.Add(stage+1);",start)
    before=src[start:stop].replace("svc.AdvanceWalk(Op(),plan,k,stage,","Speak(Op(),").replace(
        "svc.AdvanceWalk(op,plan,k,stage,","Speak(op,")
    assert "AdvanceWalk" not in before
    extra="""        var continuation=e.Visit with {Cast=stage==1?new(3,[],[],[2885]):new(13,[],[],[])};
        var observation=stage==2?new R.TraceVisit(k,null,null,null,null,1056,true):
            new R.TraceVisit(k,continuation,true,stage==1?true:null,stage==1?false:null,null,null);
        QuestOutcome Speak(Operation o,R.WalkVisit p,bool on=false)=>svc.TraceTalk(o,k,stage,p,observation,on);
"""
    anchor="        var op=Op();"
    assert before.count(anchor)==1
    before=before.replace(anchor,"""        No(Speak(Op(),Visit(k,x.Steps[stage%x.Steps.Length]),true));
        No(svc.TraceTalk(Op(),k,stage,e,null,true));
        No(svc.TraceTalk(Op(),k,stage,e,observation with {Key=follow},true));
        if(stage==1)
        {
            No(svc.TraceTalk(Op(),k,stage,e,observation with {Checked68693=null},true));
            No(svc.TraceTalk(Op(),k,stage,e,observation with {Completed68693=true},true));
        }
        if(stage==2)
        {
            No(svc.TraceTalk(Op(),k,stage,e,observation with {ConfirmedArea=957},true));
            No(svc.TraceTalk(Op(),k,stage,e,observation with {Arrived=null},true));
            foreach(var num in new[]{27,41,43,53})
                No(Speak(Op(),e with {Visit=e.Visit with {Cast=new(num,[],[],[])}},true));
        }
        else
        {
            No(svc.TraceTalk(Op(),k,stage,e,observation with {Second=null},true));
            No(svc.TraceTalk(Op(),k,stage,e,observation with {InOrder=false},true));
            foreach(var alt in new[]{continuation with {Key=follow},continuation with {Target=x.End.Target},
                continuation with {Cancelled=true},continuation with {Cast=new(3,[],[],[2887])},
                continuation with {Finished=null},continuation with {SeqZero=null},e.Visit})
                No(svc.TraceTalk(Op(),k,stage,e,observation with {Second=alt},true));
        }
"""+anchor)
    return src[:start]+extra+before+src[stop:]


def run(here,d,baseline):
    planPatch=objectives.plan(here,d)
    scene=walking.write_patch(here/"scene.patch","TraceTalk",(here/"TraceTalk.cs.in").read_text(encoding="utf8"))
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
    run(HERE,route(),"fad482e")
