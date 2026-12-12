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
BASE="10037f07"

def run():
    short=b.module(HAND/"short-main")
    source=read(HAND/"territory-branches/verified.json")["rows"]+read(HAND/"territory-callbacks/verified.json")["matched"]
    data=[(69919,2,3,4,958,8949658,True),(69930,2,255,3,958,8954837,True),
          (69968,3,255,4,961,8962151,False),(69975,2,255,11,958,8954379,True),
          (70130,4,255,16,1089,9329993,True),(70209,2,255,20,958,9553380,True),(70288,2,3,7,962,9943267,True)]
    contacts={69919:[(3,1038826,8949686,958,6),(4,1038836,8949706,958,18),(5,1038835,8949705,958,28),(6,1038828,8949689,958,37)],
              70288:[(3,1045696,9943123,962,8),(4,1037077,8859759,962,12)]}
    positions=short.u.native("Level",{z[2] for rows in contacts.values() for z in rows}|{8962148,8949649})
    levels=short.u.native("Level",{x[5]for x in data})
    callbacks={};proof={}; cases=[]; definitions=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([x[0] for x in data]):
        proof[n]=(k,digest);callbacks[n]=ops['IsAcceptEvent']
        battle,=[x for x in read(HAND/"battle-transitions/verified.json")["plans"] if x["Quest"]==n]
        result=ops["IsAcceptDirectorResult"]
        assert result[6][3]=="SEQ_"+str(battle["Stage"]) and result[11][3]==battle["Family"]
        assert tab[result[14][3]]==battle["Content"] and tab["TERRITORYTYPE0"]==battle["Area"]
        for seq,npc,level,zone,slot in contacts.get(n,[]):
            assert t[f"QuestListenerParams[{slot}].Listener"]==npc and t[f"QuestListenerParams[{slot}].ActorSpawnSeq"]==seq
            assert [positions[level][x] for x in ("Object","Territory","Type")]==[npc,zone,8]
            assert k["steps"][seq]["targetEnpc"][0]["enpcBaseId"]==npc
        if n==69919:
            assert positions[8949649]["Territory"]==621 and positions[8949649]["Object"]==1038825
            assert [tab[ops["IsAcceptEvent"][pc][3]]for pc in (113,209,293,371)]==[x[1]for x in contacts[n]]
        if n==69968:
            assert positions[8962148]["Type"]==51 and positions[8962148]["Territory"]==961
            assert tab["EOBJECT0"]==t["QuestListenerParams[0].Listener"]==2012149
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
        assert row["sha256"]==digest and row["predicate"]=="territory_and_unset_bit"
        assert row["territory"]==area and row["bit"]==1 and row["territorySymbol"]=="TERRITORYTYPE1"
        pc=row["basePc"]
        op=callbacks[n]
        assert [op[pc+j][3] for j in [0,3,6,8,11]]==["BASE_ID_TERRITORY_TYPE","OBJ_KIND_PC","GetCurrentTerritoryType","TERRITORYTYPE1","GetQuestBitFlag8"]
        assert op[pc+13]==("LOADK",11,1,0) and op[pc+15]==("EQ",1,8,False)
        assert row.get("slots",[row.get("listenerSlot")])==[slot] and row.get("needsSeqZero",False)==zero
        assert levels[marker]["Territory"]==area and levels[marker]["Type"]==51
        step,=[x for x in k["steps"] if x["seq"]==s]
        assert step["type"]=="unresolved" and step["areaRows"][0]["rows"]==([marker,8949649] if n==69919 else [marker])
        plans.append(dict(Quest=n,Stage=s,Next=nextstage,Slot=slot,Area=area,Marker=marker,Zero=zero))
        pcs.append(dict(quest=n,stage=s,basePc=row["basePc"],sha256=digest))
    rows="\n".join("        (%d,%d)=>new("%(p["Quest"],p["Stage"])+",".join(json.dumps(v)for v in p.values())+")," for p in plans)
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    scope.BASE=scope.full.BASE=BASE
    patch=walking.write_patch(HERE/"returns.patch","MoonReturn",(HERE/"MoonReturn.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"battle-transitions/verified.json")["patches"]]+[patch]
    # Reuse the exact transactional quality logic, isolated from other route registrations.
    original=(WORK/"expansion-handoff/duty-reward-quality/quality.patch").read_text(encoding="utf8")
    body="\n".join(s[1:] for s in original.splitlines() if s.startswith("+") and not s.startswith("+++"))
    body=body[body.index("    private QuestOutcome PayObservedDuty"):]
    body=body.replace("PayObservedDuty(Career c,int id,int npc,int choice)","PayMoon(Career c,int id,int npc,int choice,bool enabled=false)")
    body=body.replace("        if(!DutyPayouts.TryGetValue(id,out var plan) ||", """        Payout? plan=id switch {
__CASES__
            _=>null
        };
        if(!enabled || plan is null ||""".replace("__CASES__","\n".join(definitions)))
    assert "DutyPayouts" not in body and "PayMoon(" in body
    side="#nullable enable\nnamespace Reimagined.Runs;\npublic sealed partial class RunService\n{\n"+body
    stack.append(walking.write_patch(HERE/"settlement.patch","MoonSettlement",side))
    stack.append(walking.write_patch(HERE/"receipts.patch","MoonReceipts",(HERE/"Rule.cs.in").read_text(encoding="utf8")))
    def setup(tree):
        dst=tree/"src/Reimagined.Runs"
        (dst/"BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
        (dst/"Fixture.cs").write_bytes((HERE/"Fixture.cs.in").read_bytes())
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        (tree/"cases.json").write_text(json.dumps(cases),encoding="utf8")
        (tree/"returns.json").write_text(json.dumps(plans),encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["advanced"]==7 and result["denied"]>=75
    assert result["paid"]==14 and result["high"]==4 and result["expired"]==7
    record=dict(base=BASE,registered=False,live=False,synthetic=True,contacts=contacts,plans=plans,pc=pcs,cases=cases,result=result,
        patches=[p.relative_to(WORK).as_posix()for p in stack],sha256=hashlib.sha256(patch.read_bytes().replace(b"\r\n",b"\n")).hexdigest())
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
