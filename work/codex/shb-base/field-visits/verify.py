"""Exercise actual Visit gates for three synthetic quest journeys in one isolated build."""
from pathlib import Path
import hashlib
import json
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,driver,read

def run():
    receipt=read(HAND/"receipt-coverage/verified.json")
    assert not receipt["live"] and not receipt["registered"]
    base=receipt["base"]
    scope.BASE=scope.full.BASE=base
    stack=[WORK/f for f in receipt["patches"]]
    assert stack[-1]==HAND/"receipt-coverage/field-trail.patch"
    gate=stack[-1].read_text(encoding="utf8")
    assert gate.count("+           !FieldCurrent(op,k,stage,r.Actor,r)")==3 and '"draw"' in gate
    plans={}
    for quest,fixture in [(69212,"mineproofroute"),(69308,"fang69308route"),(69544,"storm69544")]:
        folder=HERE.parent/f"{quest}-route"
        evidence=read(folder/"verified.json")
        assert not evidence["registered"] and not evidence["live"] and evidence["synthetic"]
        plan,=evidence["plans"]
        assert plan["Id"]==quest and WORK/evidence["patches"][-1] in stack
        plans[fixture]=[plan]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for name,records in plans.items():
            plan,=records
            quest=book[plan["Id"]]
            assert not quest["enabled"] and [s["seq"] for s in quest["steps"]]==sorted({s["Stage"] for s in plan["Steps"]})
            (tree/f"{name}.json").write_text(json.dumps(records),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        fixture=fixture.replace("int prior,int level","int[] prior,int level").replace("QRules().Catalog.Find(prior)==null","prior.Any(x=>QRules().Catalog.Find(x)==null)").replace("log.Completed.Add(prior);","foreach(var id in prior)log.Completed.Add(id);").replace("single immediate prerequisite","immediate prerequisites")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,base,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0
    assert result["routes"]==result["paid"]==3
    assert result["guarded"]==result["missingLedger"]==result["missingTrace"]==result["wrong"]==11
    assert result["stale"]==24 and result["wrongBranch"]==1
    record=dict(base=base,live=False,registered=False,synthetic=True,patches=receipt["patches"],
                fieldTrailSha256=hashlib.sha256(gate.encode()).hexdigest(),
                quests=[69212,69308,69544],result=result,
                open=["production-ledger","capture-timing","69308-held-BH-debit","other-orders","live"])
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)

if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
