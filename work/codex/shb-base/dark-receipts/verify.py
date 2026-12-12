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
BASE="54c880c4"

def run():
    short=b.module(HAND/"short-main")
    source=read(HAND/"territory-branches/verified.json")["rows"]+read(HAND/"territory-callbacks/verified.json")["matched"]
    data=[(68873,2,255,4,817,7928661,True),(69142,5,255,6,813,7934329,False),
          (69155,3,255,23,815,7935182,True),(69167,2,255,31,820,7944334,True),(69218,3,255,10,351,8137410,False)]
    levels=short.u.native("Level",{x[5]for x in data})
    proof={}; cases=[]; definitions=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([x[0] for x in data]):
        proof[n]=(k,digest)
        if n==69167:
            assert tab["ACTOR13"]==1030179 and ops["IsAcceptEvent"][242][3]=="ACTOR13"
            assert k["steps"][2]["areaRows"][0]["rows"]==[7944334,7942275]
            place=short.u.native("Level",{7942275})[7942275]
            assert (place["Type"],place["Object"],place["Territory"])==(8,1030179,814)
        if n==69142:
            objects=short.u.native("Level",{7934292,7934295,7934300})
            for seq,mark in enumerate([7934292,7934295,7934300],1):
                obj=2009894+seq
                assert k["steps"][seq]["targetEobj"][0]["eobjId"]==obj
                place=objects[mark]
                assert (place["Type"],place["Object"],place["Territory"])==(45,obj,819)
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
        if n!=69167:definitions.append(f'            {n}=>new Payout({r["gil"]},{r["expFactor"]},{emit(a)},{emit(o)}),')
        cases.append(dict(Id=n,Level=k["level"],Prior=t["PreviousQuest[0]"],Issuer=t["IssuerStart"],Receiver=t["TargetEnd"],Gil=r["gil"],Fixed=a,Options=o))
    plans=[];pcs=[]
    for n,s,nextstage,slot,area,marker,zero in data:
        row,=[r for r in source if r["quest"]==n and r["stage"]==s]
        k,digest=proof[n]
        assert row["sha256"]==digest and row["predicate"]=="always"
        assert row.get("slots",[row.get("listenerSlot")])==[slot] and row.get("needsSeqZero",False)==zero
        assert levels[marker]["Territory"]==area and levels[marker]["Type"]==51
        step,=[x for x in k["steps"] if x["seq"]==s]
        assert step["type"]=="unresolved" and step["areaRows"][0]["rows"]==([marker,7942275] if n==69167 else [marker])
        plans.append(dict(Quest=n,Stage=s,Next=nextstage,Slot=slot,Area=area,Marker=marker,Zero=zero))
        pcs.append(dict(quest=n,stage=s,basePc=row["basePc"],sha256=digest))
    rows="\n".join("        (%d,%d)=>new("%(p["Quest"],p["Stage"])+",".join(json.dumps(v)for v in p.values())+")," for p in plans if p['Quest']!=69167)
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    scope.BASE=scope.full.BASE=BASE
    patch=walking.write_patch(HERE/"returns.patch","DarkReturn",(HERE/"DarkReturn.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"battle-transitions/verified.json")["patches"]]+[patch]
    # Reuse the exact transactional quality logic, isolated from other route registrations.
    original=(WORK/"expansion-handoff/duty-reward-quality/quality.patch").read_text(encoding="utf8")
    body="\n".join(s[1:] for s in original.splitlines() if s.startswith("+") and not s.startswith("+++"))
    body=body[body.index("    private QuestOutcome PayObservedDuty"):]
    body=body.replace("PayObservedDuty(Career c,int id,int npc,int choice)","PayDark(Career c,int id,int npc,int choice,bool enabled=false)")
    body=body.replace("        if(!DutyPayouts.TryGetValue(id,out var plan) ||", """        Payout? plan=id switch {
__CASES__
            _=>null
        };
        if(!enabled || plan is null ||""".replace("__CASES__","\n".join(definitions)))
    assert "DutyPayouts" not in body and "PayDark(" in body
    side="#nullable enable\nnamespace Reimagined.Runs;\npublic sealed partial class RunService\n{\n"+body
    stack.append(walking.write_patch(HERE/"settlement.patch","DarkSettlement",side))
    stack.append(walking.write_patch(HERE/"receipts.patch","DarkReceipts",(HERE/"Rule.cs.in").read_text(encoding="utf8")))
    def setup(tree):
        dst=tree/"src/Reimagined.Runs"
        (dst/"BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
        (dst/"Fixture.cs").write_bytes((HERE/"Fixture.cs.in").read_bytes())
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        (tree/"cases.json").write_text(json.dumps(cases),encoding="utf8")
        (tree/"returns.json").write_text(json.dumps(plans),encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["advanced"]==4 and result["denied"]>=75
    assert result["paid"]==4 and result["total"]==10905 and result["expired"]==4 and result["held"]==1
    record=dict(base=BASE,registered=False,live=False,synthetic=True,plans=plans,pc=pcs,cases=cases,result=result,
        patches=[p.relative_to(WORK).as_posix()for p in stack],sha256=hashlib.sha256(patch.read_bytes().replace(b"\r\n",b"\n")).hexdigest())
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
