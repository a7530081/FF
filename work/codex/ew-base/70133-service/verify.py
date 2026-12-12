"""Replay the two accepted menu paths with separate characters."""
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
    intro=HERE.parent/"70133-intro"
    assert json.loads(json.dumps(batch.module(intro).checked()))==read(intro/"verified.json")
    r,=[v for v in flight.build()[0] if v["quest"]==70133]
    assert r["eligible"] and r["after"]==255 and r["stage"]==3 and r["needsZero"] and r["zero"]
    physical,=[v for v in batch.module(HAND/"duty-physical-entry").inputs()[0] if v["quest"]==70133 and v["located"]]
    assert all(r[k]==physical[k] for k in ["stage","slot","zone","content","cfc","area","areaSlot"])
    trace,=[v for v in batch.objective_cases(batch.module(HAND/"duty-service").bindings()) if v["quest"]==70133]
    assert trace["candidate"] is None and not trace["texts"]
    defs={k:v[1] for k,v in batch.module(HAND/"quest-reward-quality-audit").proposals().items() if k in (70133,70134)}
    for i,row in defs.items():
        assert row["level"]==90 and row["requirements"]["previous"]==[i-1] and row["requirements"]["categoryId"]==142
    reward,=[v for v in read(HAND/"duty-reward-quality/verified.json")["rows"] if v["id"]==70133]
    assert reward["original"] and not reward["optionalItems"] and not reward["items"] and reward["gil"]==3718
    assert [r[k] for k in ("area","areaSlot","npc","level","receiverArea","receiverSlot","scene","wind")]==[1077,12,1043840,9331480,1077,13,15,0]
    first=spot([2013053,9331459,1077,3],5,ask=True)
    step=spot([5020000,9331578,1092,8],10,gate=False)
    step["cast"]["movies"]=[2898]
    step["prompt"]=physical["expected"]
    assert step["prompt"]==dict(scene=11,method="LogMessageContentOpen",content=20084,image=1114)
    assert physical["obj"]["eobj"]==2013052 and physical["obj"]["level"]==9331574 and r["cfc"]==870
    start=spot([1043839,9330412,1077,None],1,[[1043836+i,9330409+i,1077,i] for i in range(3)])
    follow=spot([1043841,9331481,1077,None],1,[[1043840,9331480,1077,0],[1043842,9331482,1077,1],
                [1043843,9331483,1077,2]],created=[1043646,1026571])
    return dict(**r,name="WindRealm",prior=70132,minimum=90,following=70134,
                start=start,steps=[first,step],before=14,movies=[2899],
                end=spot([1043840,9331480,1077,13],15,gate=False),follow=follow,
                trade=0,item=0,door=physical["obj"],gil=3718)


def program(d):
    src=single.program(d)
    src=src.replace('Launch(Path.GetFullPath($"walk-{spec.Quest}.json"),true);',
                    'foreach(int answer in new[]{55,56}) Launch(Path.GetFullPath($"walk-{spec.Quest}-{answer}.json"),true,answer);')
    src=src.replace("void Launch(string path,bool fresh)","void Launch(string path,bool fresh,int answer)")
    a=src.index("    void Accept(")
    b=src.index("    long balance;",a)
    take=src[a:b].replace("svc.BeginWalk(Op(),plan,id,","Take(Op(),").replace("svc.BeginWalk(take,plan,id,","Take(take,")
    take=take.replace("        No(Take(Op(),o));","""        int? key=id==k?answer:null;
        QuestOutcome Take(Operation op,R.WalkOffer x,bool on=false)=>svc.TakeGale(op,id,x,key,on);
        No(svc.TakeGale(Op(),id,o,53,true));
        No(svc.TakeGale(Op(),id,o,id==k?null:55,true));
        No(Take(Op(),o));""")
    src=src[:a]+take+src[b:]
    return src[:src.index("    for(int stage=1;stage<x.Stage;stage++)")]+(HERE/"ArrivalProbe.cs.in").read_text(encoding="utf8")+src[src.index("    var a=new S.Active"):]


def run(here,d,baseline):
    plan=walking.make(here,d)
    arrival=walking.write_patch(here/"arrival.patch","GaleArrival",(here/"GaleArrival.cs.in").read_text(encoding="utf8"))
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
    assert result["wins"]==result["returns"]==2 and result["visited"]==[1,2,3,4,255]*2
    assert result["next"]==d["following"] and result["gil"]==d["gil"] and result["credit"]==int(d["wind"]!=0)
    assert result["tradeGuards"]==(12 if d["trade"] else 0)
    assert result["actions"]==sum(s["action"]!=None for s in d["steps"])
    assert result["questions"]==2*sum(s["ask"] for s in d["steps"])
    out=dict(base=baseline,live=False,registered=False,synthetic=True,
             patches=[p.relative_to(WORK).as_posix() for p in stack],itinerary=d,result=result)
    (here/"verified.json").write_text(json.dumps(out,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)

if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run(HERE,route(),"4eb3f15")
