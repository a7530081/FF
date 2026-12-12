"""Offline walkthrough of 70210 with three independent normal item choices."""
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
    intro=HERE.parent/"70210-intro"
    assert json.loads(json.dumps(batch.module(intro).checked()))==read(intro/"verified.json")
    r,=[v for v in flight.build()[0] if v["quest"]==70210]
    assert r["eligible"] and r["after"]==255 and r["stage"]==3 and r["needsZero"] and r["zero"]
    physical,=[v for v in batch.module(HAND/"duty-physical-entry").inputs()[0] if v["quest"]==70210 and v["located"]]
    assert all(r[k]==physical[k] for k in ["stage","slot","zone","content","cfc","area","areaSlot"])
    trace,=[v for v in batch.objective_cases(batch.module(HAND/"duty-service").bindings()) if v["quest"]==70210]
    assert trace["candidate"]==[11995,15074] and trace["texts"]==list(range(35221,35227)) and trace["todo"]==58
    assert trace["listener"]==r["slot"]==15 and r["cfc"]==896 and r["zone"]==1097
    reward,=[v for v in read(HAND/"duty-reward-quality/verified.json")["rows"] if v["id"]==70210]
    assert reward["original"] and not reward["items"] and reward["gil"]==5184
    assert reward["optionalItems"]==[dict(item=item,count=1,hq=False) for item in (44275,44276,44277)]
    assert [r[k] for k in ("area","areaSlot","npc","level","receiverArea","receiverSlot","scene","wind")]==[1119,23,1044270,9563513,1119,25,27,0]
    meta=batch.module(intro)
    def actor(level,slot):
        (zone,obj),=[(z,data[level][1]) for z,data in meta.spots.items() if level in data]
        return [obj,level,zone,slot]
    start=spot(actor(9553382,None),1,[actor(9553381,0)])
    visits=[spot(actor(9553476,3),6,[actor(9553381,4),actor(9553382,5)],
                 created=[1042980,1042980,1038047,1038072,1036120],action=12),
            spot(actor(9553496,8),11,[actor(9553497+i,9+i) for i in range(6)],created=[1042980])]
    visits[-1]["prompt"]=physical["expected"]
    assert visits[-1]["prompt"]==dict(scene=11,method="LogMessageContentOpen",content=89,image=1155)
    end=spot(actor(9563513,25),27,[actor(9563514,26),actor(9563573,27),actor(9563574,28)],created=[1042980],gate=False)
    follow=spot(actor(9563514,None),1,[actor(9563513,0),actor(9563573,1),actor(9563574,2)])
    return dict(**r,name="Breath",prior=70209,minimum=90,following=70211,start=start,steps=visits,before=25,movies=[2978],
                end=end,follow=follow,trade=0,item=0,door=physical["obj"],gil=5184,trace=trace,choices=[44275,44276,44277])


def program(d):
    # The common probe reads the full route at runtime. Only the generator's bad-target selection needs a single step.
    src=objectives.program(dict(d,steps=d["steps"][:1]))
    def replace(needle,body):
        nonlocal src
        assert src.count(needle)==1,needle
        src=src.replace(needle,body)
    replace('Launch(Path.GetFullPath($"walk-{spec.Quest}.json"),true);',
            """var prizes=new List<int>();
int[] options=[44275,44276,44277];
for(int i=0;i<options.Length;i++)Launch(Path.GetFullPath($"walk-{spec.Quest}-{i}.json"),true,i);""")
    replace("void Launch(string path,bool fresh)","void Launch(string path,bool fresh,int choice)")
    replace("        Accept(svc,k,x.Start);","""        Check(!svc.GetInventorySnapshot(Op()).Slots.Any(s=>options.Contains(s.ItemId)),"empty fixture");
        Accept(svc,k,x.Start);""")
    replace("x.Scene,0,true,true,true,true,-1);","x.Scene,0,true,true,true,true,choice);")
    replace("        var ack=svc.FinishWalk","""        foreach(int badChoice in new[]{-1,3,44275})
            No(svc.FinishWalk(Op(),plan,k,back,returned.Id,visit,proof with {Choice=badChoice},trade,true));
        var ack=svc.FinishWalk""")
    replace("        credit=Current(svc);","""        var earned=svc.GetInventorySnapshot(Op()).Slots.Where(s=>options.Contains(s.ItemId)).ToArray();
        Check(earned.Sum(s=>s.Quantity)==1 && earned.All(s=>s.ItemId==options[choice] && !s.Hq),"exactly one normal reward");
        prizes.Add(options[choice]);
        credit=Current(svc);""")
    replace("actions,visited}","actions,visited,prizes}")
    return src


def run(here,d,baseline):
    planPatch=objectives.plan(here,d)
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
    assert result["visited"]==[1,2,3,4,255]*3 and result["prizes"]==d["choices"]
    assert result["wins"]==result["returns"]==3
    assert result["next"]==d["following"] and result["gil"]==d["gil"] and result["credit"]==int(d["wind"]!=0)
    assert result["tradeGuards"]==(12 if d["trade"] else 0)
    assert result["actions"]==3*sum(s["action"]!=None for s in d["steps"])
    assert result["questions"]==sum(s["ask"] for s in d["steps"])
    out=dict(base=baseline,live=False,registered=False,synthetic=True,
             patches=[p.relative_to(WORK).as_posix() for p in stack],itinerary=d,result=result)
    (here/"verified.json").write_text(json.dumps(out,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)

if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run(HERE,route(),"f441f23")
