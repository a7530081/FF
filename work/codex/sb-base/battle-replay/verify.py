"""Inspect compiled default-off plans in one independent service build."""
from pathlib import Path
from collections import Counter
import sys,re,hashlib,json
HERE=Path(__file__).resolve().parent
HAND=HERE.parents[1]/"expansion-handoff"
WORK=HAND.parent
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,driver,read
BASE="147766fd"

def run():
    short=b.module(HAND/"short-main")
    source=read(HAND/"territory-branches/verified.json")["rows"]+read(HAND/"territory-callbacks/verified.json")["matched"]
    data=[(67999,2,255,11,635,6846931,True),(68010,5,255,16,628,6879670,False),
          (68034,3,255,6,614,7003825,True),(68085,2,255,14,621,6872405,True),(68086,5,255,14,621,6872499,True)]
    levels=short.u.native("Level",{x[5]for x in data})
    proof={}; cases=[]; definitions=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([x[0] for x in data]):
        proof[n]=(k,digest)
        r=k["rewards"]
        assert k["requirements"]["previous"]==[t["PreviousQuest[0]"]] and not k["enabled"]
        assert k["level"]==t["ClassJobLevel[0]"] and k["requirements"]["categoryId"]==142
        assert r["gil"]==t["GilReward"] and r["expFactor"]==t["ExpFactor"] and not r["systemRewards"]
        def awards(choice):
            values=[]
            for i,x in enumerate(r["optionalItems" if choice else "items"]):
                key="OptionalItemReward" if choice else "Reward"
                count="OptionalItemCountReward" if choice else "ItemCountReward"
                hq=t[f"OptionalItemIsHQReward[{i}]"] if choice else False
                assert (x["itemId"],x["count"],x.get("hq",False))==(t[f"{key}[{i}]"],t[f"{count}[{i}]"],hq)
                values.append(dict(Item=x["itemId"],Qty=x["count"],Hq=hq))
            return values
        a,o=awards(False),awards(True)
        def emit(xs):return "["+",".join("new(%d,%d,%s)"%(x["Item"],x["Qty"],str(x["Hq"]).lower()) for x in xs)+"]"
        definitions.append(f'            {n}=>new Payout({r["gil"]},{r["expFactor"]},{emit(a)},{emit(o)}),')
        cases.append(dict(Id=n,Level=k["level"],Prior=t["PreviousQuest[0]"],Issuer=t["IssuerStart"],Receiver=t["TargetEnd"],Gil=r["gil"],Fixed=a,Options=o))
    plans=[];pcs=[]
    for n,s,nextstage,slot,area,marker,zero in data:
        row,=[r for r in source if r["quest"]==n and r["stage"]==s]
        k,digest=proof[n]
        assert row["sha256"]==digest and row["predicate"]=="always"
        assert row.get("slots",[row.get("listenerSlot")])==[slot] and row.get("needsSeqZero",False)==zero
        assert levels[marker]["Territory"]==area and levels[marker]["Type"]==51
        step,=[x for x in k["steps"] if x["seq"]==s]
        assert step["type"]=="unresolved" and step["areaRows"][0]["rows"]==[marker]
        plans.append(dict(Quest=n,Stage=s,Next=nextstage,Slot=slot,Area=area,Marker=marker,Zero=zero))
        pcs.append(dict(quest=n,stage=s,basePc=row["basePc"],sha256=digest))
    rows="\n".join("        (%d,%d)=>new("%(p["Quest"],p["Stage"])+",".join(json.dumps(v)for v in p.values())+")," for p in plans)
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    scope.BASE=scope.full.BASE=BASE
    patch=walking.write_patch(HERE/"returns.patch","RedReturn",(HERE/"RedReturn.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"battle-transitions/verified.json")["patches"]]+[patch]
    # Reuse the exact transactional quality logic, isolated from other route registrations.
    original=(WORK/"expansion-handoff/duty-reward-quality/quality.patch").read_text(encoding="utf8")
    body="\n".join(s[1:] for s in original.splitlines() if s.startswith("+") and not s.startswith("+++"))
    body=body[body.index("    private QuestOutcome PayObservedDuty"):]
    body=body.replace("PayObservedDuty(Career c,int id,int npc,int choice)","PayRed(Career c,int id,int npc,int choice,bool enabled=false)")
    body=body.replace("        if(!DutyPayouts.TryGetValue(id,out var plan) ||", """        Payout? plan=id switch {
__CASES__
            _=>null
        };
        if(!enabled || plan is null ||""".replace("__CASES__","\n".join(definitions)))
    assert "DutyPayouts" not in body and "PayRed(" in body
    side="#nullable enable\nnamespace Reimagined.Runs;\npublic sealed partial class RunService\n{\n"+body
    stack.append(walking.write_patch(HERE/"settlement.patch","RedSettlement",side))
    def setup(tree):
        dst=tree/"src/Reimagined.Runs"
        (dst/"BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
        (dst/"Fixture.cs").write_bytes((HERE/"Fixture.cs.in").read_bytes())
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        (tree/"cases.json").write_text(json.dumps(cases),encoding="utf8")
        (tree/"returns.json").write_text(json.dumps(plans),encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["advanced"]==5 and result["denied"]>=125
    assert result["paid"]==16 and result["high"]==11
    record=dict(base=BASE,registered=False,live=False,synthetic=True,plans=plans,pc=pcs,cases=cases,result=result,
        patches=[p.relative_to(WORK).as_posix()for p in stack],sha256=hashlib.sha256(patch.read_bytes().replace(b"\r\n",b"\n")).hexdigest())
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
