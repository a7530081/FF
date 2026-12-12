"""Isolated Vanguard: wait, arrival, objectives, independent win and return."""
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
    intro=HERE.parent/"70462-intro"
    assert json.loads(json.dumps(batch.module(intro).checked()))==read(intro/"verified.json")
    r,=[v for v in flight.build()[0] if v["quest"]==70462]
    assert r["eligible"] and r["after"]==255 and r["stage"]==3 and r["needsZero"] and r["zero"]
    physical,=[v for v in batch.module(HAND/"duty-physical-entry").inputs()[0] if v["quest"]==70462 and v["located"]]
    assert all(r[k]==physical[k] for k in ["stage","slot","zone","content","cfc","area","areaSlot"])
    trace,=[v for v in batch.objective_cases(batch.module(HAND/"duty-service").bindings()) if v["quest"]==70462]
    assert trace["candidate"] is None and trace["texts"]==list(range(38800,38806)) and trace["todo"]==76
    defs={k:v[1] for k,v in batch.module(HAND/"quest-reward-quality-audit").proposals().items() if k in (70462,70463)}
    for i,row in defs.items():
        assert row["level"]==97 and row["requirements"]["previous"]==[i-1] and row["requirements"]["categoryId"]==142
    reward,=[v for v in read(HAND/"duty-reward-quality/verified.json")["rows"] if v["id"]==70462]
    assert reward["original"] and not reward["optionalItems"] and not reward["items"] and reward["gil"]==3000
    assert [r[k] for k in ("area","areaSlot","npc","level","receiverArea","receiverSlot","scene","wind")]==[1191,29,1047371,10411610,1191,32,34,0]
    first=spot([2013816,10444718,1190,6],8,action=13,ask=True)
    step=spot([5020000,10497641,1219,13],16,gate=False)
    step["cast"]["movies"]=[3345,3346]
    step["prompt"]=physical["expected"]
    assert step["prompt"]==dict(scene=16,method="LogMessageContentOpen",content=97,image=1252)
    assert physical["obj"]["eobj"]==2013687 and physical["obj"]["level"]==10497638 and r["cfc"]==831
    start=spot([1047358,10443958,1190,None],1)
    end=spot([1047371,10411610,1191,32],34,[[1047372+i,v,1191,33+i] for i,v in enumerate(
        [10411616,10411617,10411618,10411620])],gate=False)
    follow=spot([1047375,10411620,1191,None],1,[[1047371+i,v,1191,i] for i,v in enumerate(
        [10411610,10411616,10411617,10411618])])
    return dict(**r,name="Vanguard",prior=70461,minimum=97,following=70463,
                start=start,steps=[first,step],before=31,movies=[3347],end=end,follow=follow,
                trade=0,item=0,door=physical["obj"],gil=3000)


def program(d):
    src=single.program(d)
    src=src[:src.index("    for(int stage=1;stage<x.Stage;stage++)")]+(HERE/"ArrivalProbe.cs.in").read_text(encoding="utf8")+src[src.index("    var a=new S.Active"):]
    src=src.replace("    S.Win win;","""    var marks=Enumerable.Range(0,6).Select(i=>new E.Mark(t,76,i,38800+i,true)).ToArray();
    S.Win win;""")
    a=src.index("        Hold(svc.WalkWon")
    b=src.index("        Check(accepted.Accepted",a)
    checks=src[a:b].replace("svc.WalkWon(Op(),plan,k,","svc.VanguardWon(Op(),k,")
    checks=checks.replace(",enabled:true)",",marks,true)").replace("entry,display,verdict));","entry,display,verdict,marks));")
    checks=checks.replace("        var accepted=svc.VanguardWon","""        Hold(svc.VanguardWon(Op(),k,entry,display,verdict,null,true));
        Hold(svc.VanguardWon(Op(),k,entry,display,verdict,marks.Reverse().ToArray(),true));
        Hold(svc.VanguardWon(Op(),k,entry,display,verdict,marks[1..],true));
        for(int i=0;i<6;i++)
        {
            var changed=marks.ToArray();
            changed[i]=marks[i] with {Completed=false};
            Hold(svc.VanguardWon(Op(),k,entry,display,verdict,changed,true));
            changed[i]=marks[i] with {Ticket=t with {Session=a with {Instance=888}}};
            Hold(svc.VanguardWon(Op(),k,entry,display,verdict,changed,true));
        }
        var accepted=svc.VanguardWon""")
    return src[:a]+checks+src[b:]


def run(here,d,baseline):
    plan=walking.make(here,d)
    arrival=walking.write_patch(here/"arrival.patch","VanguardArrival",(here/"VanguardArrival.cs.in").read_text(encoding="utf8"))
    scope.BASE=scope.full.BASE=flight.BASE=baseline
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]
    original=HAND/"flight-currents/flight-currents.patch"
    stack+=[original,walking.HERE/"walk.patch",plan,arrival]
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
    assert result["wins"]==result["returns"]==1 and result["visited"]==[1,2,3,4,255]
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
    run(HERE,route(),"781faaf")
