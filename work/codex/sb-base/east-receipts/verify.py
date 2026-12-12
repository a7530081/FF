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
BASE="1ae7ebde"

def run():
    short=b.module(HAND/"short-main")
    source=read(HAND/"territory-branches/verified.json")["rows"]+read(HAND/"territory-callbacks/verified.json")["matched"]
    data=[(68508,4,5,10,737,7081922,True),(68560,3,4,12,613,7187046,True),(68563,4,255,10,614,7226596,False)]
    levels=short.u.native("Level",{x[5]for x in data})
    proof={}; cases=[]; definitions=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([x[0] for x in data]):
        proof[n]=(k,digest)
        if n==68508:
            assert tab["ACTOR2"]==1024065 and ops["IsAcceptEvent"][134][3]=="ACTOR2"
            step=k["steps"][4]
            assert step["targetEnpc"][0]["enpcBaseId"]==1024065 and step["targetEnpc"][0]["levelRow"] is None
        if n==68560:
            assert tab["ACTOR20"]==1024830 and ops["IsAcceptEvent"][221][3]=="ACTOR20"
            assert ops["IsAcceptEvent"][225][3]=="GetQuestUI8AL" and ops["IsAcceptEvent"][232][3]=="GetQuestBitFlag8"
            for num,actor,marker in [(4,1024826,7182486),(5,1024830,7182494)]:
                assert k["steps"][num]["targetEnpc"][0]["enpcBaseId"]==actor
                lvl=short.u.native("Level",{marker})[marker]
                assert (lvl["Object"],lvl["Territory"],lvl["Type"])==(actor,613,8)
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
        if n!=68508:definitions.append(f'            {n}=>new Payout({r["gil"]},{r["expFactor"]},{emit(a)},{emit(o)}),')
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
    rows="\n".join("        (%d,%d)=>new("%(p["Quest"],p["Stage"])+",".join(json.dumps(v)for v in p.values())+")," for p in plans if p['Quest']!=68508)
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    scope.BASE=scope.full.BASE=BASE
    patch=walking.write_patch(HERE/"returns.patch","EastReturn",(HERE/"EastReturn.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"battle-transitions/verified.json")["patches"]]+[patch]
    # Reuse the exact transactional quality logic, isolated from other route registrations.
    original=(WORK/"expansion-handoff/duty-reward-quality/quality.patch").read_text(encoding="utf8")
    body="\n".join(s[1:] for s in original.splitlines() if s.startswith("+") and not s.startswith("+++"))
    body=body[body.index("    private QuestOutcome PayObservedDuty"):]
    body=body.replace("PayObservedDuty(Career c,int id,int npc,int choice)","PayEast(Career c,int id,int npc,int choice,bool enabled=false)")
    body=body.replace("        if(!DutyPayouts.TryGetValue(id,out var plan) ||", """        Payout? plan=id switch {
__CASES__
            _=>null
        };
        if(!enabled || plan is null ||""".replace("__CASES__","\n".join(definitions)))
    assert "DutyPayouts" not in body and "PayEast(" in body
    side="#nullable enable\nnamespace Reimagined.Runs;\npublic sealed partial class RunService\n{\n"+body
    stack.append(walking.write_patch(HERE/"settlement.patch","EastSettlement",side))
    stack.append(walking.write_patch(HERE/"receipts.patch","EastReceipts",(HERE/"Rule.cs.in").read_text(encoding="utf8")))
    def setup(tree):
        dst=tree/"src/Reimagined.Runs"
        (dst/"BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
        (dst/"Fixture.cs").write_bytes((HERE/"Fixture.cs.in").read_bytes())
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        (tree/"cases.json").write_text(json.dumps(cases),encoding="utf8")
        (tree/"returns.json").write_text(json.dumps(plans),encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["advanced"]==2 and result["denied"]>=75
    assert result["paid"]==2 and result["total"]==4566 and result["expired"]==2 and result["held"]==1
    record=dict(base=BASE,registered=False,live=False,synthetic=True,plans=plans,pc=pcs,cases=cases,result=result,
        patches=[p.relative_to(WORK).as_posix()for p in stack],sha256=hashlib.sha256(patch.read_bytes().replace(b"\r\n",b"\n")).hexdigest())
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
