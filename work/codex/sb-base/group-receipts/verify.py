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
BASE="26eea7f6"

def run():
    short=b.module(HAND/"short-main")
    source=read(HAND/"territory-branches/verified.json")["rows"]+read(HAND/"territory-callbacks/verified.json")["matched"]
    data=[(68051,4,255,45,622,7005924,True),(68064,5,255,25,612,6865802,True)]
    groups={68051:[(1019386,6826253,9,"UI8BL",1,74),(1021634,6871035,18,"UI8CH",2,137),
                   (1019388,6826255,21,"UI8AL",3,164),(1019396,6826427,23,"UI8BH",4,185)],
            68064:[(1023298,6958436,14,"UI8BL",1,116),(1023762,7021073,15,"UI8AL",2,137),
                   (1023763,7021072,16,"UI8BH",3,158)]}
    places=short.u.native("Level",{i[1] for g in groups.values() for i in g}|{6940179})
    assert places[6940179]["Type"]==51 and places[6940179]["Object"]==0
    levels=short.u.native("Level",{x[5]for x in data})
    proof={}; cases=[]; definitions=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([x[0] for x in data]):
        proof[n]=(k,digest)
        group=groups[n]
        step=k["steps"][1 if n==68051 else 2]
        assert [x["enpcBaseId"] for x in step["targetEnpc"]]==[x[0] for x in group]
        if n==68051:
            assert step["todos"][0]["qty"]==4 and ops["GetTodoArgs"][13][3]=="GetQuestUI8AH"
            assert ops["GetTodoArgs"][16][2]==4 and ops["IsTodoChecked"][12][3]=="GetQuestUI8AH"
        for npc,level,scene,field,bit,pc in group:
            place=places[level]
            assert [place[x] for x in ("Type","Object","Territory")]==[8,npc,622 if n==68051 else 635]
            calls=ops["IsAnnounce" if n==68051 else "IsAcceptEvent"]
            assert tab[calls[pc][3]]==npc and calls[pc+4][3]=="GetQuest"+field
            assert calls[pc+11][3]=="GetQuestBitFlag8" and calls[pc+13][2]==bit
            assert "OnScene%05d"%scene in ops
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
    patch=walking.write_patch(HERE/"returns.patch","GroupBattleReturn",(HERE/"GroupBattleReturn.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"battle-transitions/verified.json")["patches"]]+[patch]
    # Reuse the exact transactional quality logic, isolated from other route registrations.
    original=(WORK/"expansion-handoff/duty-reward-quality/quality.patch").read_text(encoding="utf8")
    body="\n".join(s[1:] for s in original.splitlines() if s.startswith("+") and not s.startswith("+++"))
    body=body[body.index("    private QuestOutcome PayObservedDuty"):]
    body=body.replace("PayObservedDuty(Career c,int id,int npc,int choice)","PayGroupBattle(Career c,int id,int npc,int choice,bool enabled=false)")
    body=body.replace("        if(!DutyPayouts.TryGetValue(id,out var plan) ||", """        Payout? plan=id switch {
__CASES__
            _=>null
        };
        if(!enabled || plan is null ||""".replace("__CASES__","\n".join(definitions)))
    assert "DutyPayouts" not in body and "PayGroupBattle(" in body
    side="#nullable enable\nnamespace Reimagined.Runs;\npublic sealed partial class RunService\n{\n"+body
    stack.append(walking.write_patch(HERE/"settlement.patch","GroupBattleSettlement",side))
    stack.extend([WORK/"hw-base/mog-dialogues/independent.patch",HAND/"multi-talk-flags/flags.patch",
                  HAND/"multi-talk-rules/talk.patch",walking.write_patch(HERE/"group.patch","GroupCredit",(HERE/"Group.cs.in").read_text(encoding="utf8")),
                  walking.write_patch(HERE/"receipts.patch","GroupBattleReceipts",(WORK/"sb-base/battle-receipts/Rule.cs.in").read_text(encoding="utf8").replace("Red","GroupBattle"))])
    def setup(tree):
        dst=tree/"src/Reimagined.Runs"
        (dst/"BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
        (dst/"Fixture.cs").write_bytes((HERE/"Fixture.cs.in").read_bytes())
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        path=tree/driver.BOOK/"complete.json"
        book=read(path)
        assert not book.get("registered")
        target,=[q for q in book["quests"] if q["questId"]==68064]
        assert not target.get("enabled")
        second,=[s for s in target["steps"] if s["seq"]==2]
        assert len(second["todos"])==3
        for j,(npc,level,scene,field,bit,pc) in enumerate(groups[68064],1):
            todo,=[x for x in second["todos"] if x["index"]==j]
            assert todo["qty"]==1 and todo.get("counter") in (None,field)
            todo["counter"]=field
        path.write_bytes(json.dumps(book,ensure_ascii=False).encode())
        (tree/"cases.json").write_text(json.dumps(cases),encoding="utf8")
        (tree/"returns.json").write_text(json.dumps(plans),encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["advanced"]==2 and result["denied"]>=50
    assert result["paid"]==7 and result["high"]==5 and result["expired"]==2 and result["orders"]==30
    record=dict(base=BASE,registered=False,live=False,synthetic=True,groups=groups,plans=plans,pc=pcs,cases=cases,result=result,
        patches=[p.relative_to(WORK).as_posix()for p in stack],sha256=hashlib.sha256(patch.read_bytes().replace(b"\r\n",b"\n")).hexdigest())
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
