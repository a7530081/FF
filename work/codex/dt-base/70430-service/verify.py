"""Check five distinct TC instances for one repeated NPC name."""
from pathlib import Path
import sys
import shutil
import json
from tempfile import TemporaryDirectory
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"hw-base/67183-service"))
import single
from single import walking
from walking import HAND,WORK,scope,read,driver,flight,prior,spot,batch


def route():
    intro=HERE.parent/"70430-intro"
    assert json.loads(json.dumps(batch.module(intro).checked()))==read(intro/"verified.json")
    r,=[v for v in flight.build()[0] if v["quest"]==70430]
    assert r["eligible"] and r["after"]==255 and r["stage"]==4 and r["needsZero"] and r["zero"]
    physical,=[v for v in batch.module(HAND/"duty-physical-entry").inputs()[0] if v["quest"]==70430 and v["located"]]
    assert all(r[k]==physical[k] for k in ["stage","slot","zone","content","cfc","area","areaSlot"])
    trace,=[v for v in batch.objective_cases(batch.module(HAND/"duty-service").bindings()) if v["quest"]==70430]
    assert trace["candidate"] is None and not trace["texts"]
    defs={k:v[1] for k,v in batch.module(HAND/"quest-reward-quality-audit").proposals().items() if k in (70430,70431)}
    for i,row in defs.items():
        assert row["level"]==93 and row["requirements"]["previous"]==[i-1] and row["requirements"]["categoryId"]==142
    reward,=[v for v in read(HAND/"duty-reward-quality/verified.json")["rows"] if v["id"]==70430]
    assert reward["original"] and not reward["optionalItems"] and not reward["items"] and reward["gil"]==4055
    assert [r[k] for k in ("area","areaSlot","npc","level","receiverArea","receiverSlot","scene","wind")]==[1187,17,1046909,10285004,1187,18,20,0]
    def actor(level,slot):
        return [spots[level][1],level,1187,slot]
    spots=batch.module(intro).spots[1187]
    start=spot(actor(10284624,None),1,[actor(10284623,0)])
    steps=[spot(actor(10284980,1),3,[actor(10284981,2)]),
           spot(actor(10284985,3),5,[actor(10284986,4)]),spot(actor(10284992,5),7)]
    steps[2]["cast"]["movies"]=[3303]
    steps[2]["prompt"]=physical["expected"]
    assert steps[2]["prompt"]==dict(scene=8,method="LogMessageContentOpen",content=20093,image=1258)
    assert r["slot"]==7 and r["zone"]==1195 and r["cfc"]==832
    assert physical["obj"]["eobj"]==2013643 and physical["obj"]["level"]==10285011
    end=spot(actor(10285004,18),20,[actor(10285005,19),actor(10285008,22)],gate=False)
    following=spot(actor(10285009,None),1,[actor(x,s) for x,s in zip(
        [10285005,10285006,10285004,10285007,10285008,10285010],[1,2,0,3,4,5],strict=True)])
    return dict(**r,name="Claw",prior=70429,minimum=93,following=70431,start=start,steps=steps,
                before=19,movies=[3304],end=end,follow=following,trade=0,item=0,door=physical["obj"],gil=4055)


def program(d):
    src=single.program(d)
    start=src.index("        No(svc.AdvanceWalk")
    stop=src.index("        visited.Add(stage+1);",start)
    before=src[start:stop].replace("svc.AdvanceWalk(Op(),plan,k,stage,","Speak(Op(),").replace(
        "svc.AdvanceWalk(op,plan,k,stage,","Speak(op,")
    assert "AdvanceWalk" not in before
    extra="""        var followup=e.Visit with {Cast=new(8,[],[],[])};
        var receipt=new R.ClawReceipt(k,stage,stage+1,e.Visit.Target.Slot!.Value,e.Visit.Target.Level,true,true,
            stage==3?followup:null,stage==3?true:null);
        QuestOutcome Speak(Operation o,R.WalkVisit p,bool on=false)=>svc.ClawContact(o,k,stage,p,receipt,on);
"""
    anchor="        var op=Op();"
    assert before.count(anchor)==1
    before=before.replace(anchor,"""        foreach(var target in x.Steps.Append(x.Start).Append(x.End).Select(x=>x.Target))
        {
            if(target==e.Visit.Target)continue;
            No(Speak(Op(),e with {Visit=e.Visit with {Target=target}},true));
            No(svc.ClawContact(Op(),k,stage,e,receipt with {Instance=target.Level},true));
        }
        No(svc.ClawContact(Op(),k,stage,e,null,true));
        foreach(var wrong in new[]{receipt with {Key=follow},receipt with {From=4},receipt with {To=255},
            receipt with {Slot=18},receipt with {Interacted=false},receipt with {Advanced=null}})
            No(svc.ClawContact(Op(),k,stage,e,wrong,true));
        if(stage==3)
        {
            No(svc.ClawContact(Op(),k,stage,e,receipt with {Second=null},true));
            No(svc.ClawContact(Op(),k,stage,e,receipt with {InOrder=false},true));
            foreach(var second in new[]{e.Visit,followup with {Cancelled=true},followup with {Target=x.End.Target},
                followup with {Finished=null},followup with {Key=follow},followup with {SeqZero=null}})
                No(svc.ClawContact(Op(),k,stage,e,receipt with {Second=second},true));
        }
        else No(svc.ClawContact(Op(),k,stage,e,receipt with {Second=followup},true));
"""+anchor)
    return src[:start]+extra+before+src[stop:]


def run(here,d,baseline):
    planPatch=walking.make(here,d)
    scene=walking.write_patch(here/"scene.patch","ClawContact",(here/"ClawContact.cs.in").read_text(encoding="utf8"))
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
    run(HERE,route(),"95aacca")
