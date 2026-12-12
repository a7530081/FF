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
BASE="bb653dec"

def run():
    scope.BASE=scope.full.BASE=BASE
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    patch=walking.write_patch(HERE/"upland.patch","UplandPayment",(HERE/"UplandPayment.cs.in").read_text(encoding="utf8"))
    stack=[WORK/p for p in read(HAND/"battle-transitions/verified.json")["patches"]]+[patch]
    scope.BASE=scope.full.BASE=BASE
    n,t,k,line,ref,ops,tab,seqs,digest=next(b.module(HAND/"short-main").sources([67193]))
    assert digest==read(HERE.parent/"67193-field/evidence.json")["callbackSha256"]
    items={x["id"]:x for x in read(WORK.parents[1]/"data/original-client/items/items.json")["rows"]}
    awards=[10614,10632,10644,10650,5667]
    options=k["rewards"]["optionalItems"]
    for i,item in enumerate(awards):
        assert t[f"OptionalItemReward[{i}]"]==item and t[f"OptionalItemCountReward[{i}]"]==1
        assert t[f"OptionalItemIsHQReward[{i}]"]==(i<4) and bool(items[item].get("canHq"))==(i<4)
        assert (options[i]["itemId"],options[i]["hq"],options[i]["count"])==(item,i<4,1)
    assert [t[f"QuestListenerParams[{i}].Listener"] for i in (2,5,7)]==[1012416,1012418,1012097]
    assert [ops["IsAcceptEvent"][i][3] for i in (44,48,55,80,84,91)]==["ACTOR3","GetQuestUI8AL","GetQuestBitFlag8","ACTOR4","GetQuestUI8AL","GetQuestBitFlag8"]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        row,=[x for x in read(tree/driver.BOOK/"complete.json")["quests"] if x["questId"]==67193]
        assert not row["enabled"] and row["requirements"]["categoryId"]==142
        assert row["issuer"]["levelRow"]==5864082 and row["receiver"]["levelRow"]==5864082
        assert not row["rewards"]["systemRewards"]
        (tree/"src/Reimagined.Runs/FakeFull.cs").write_bytes((HAND/"duty-reward-quality/Blocked.cs.in").read_bytes())
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["paid"]==result["conflicts"]==result["full"]==5 and result["denied"]>80,result
    record=dict(base=BASE,registered=False,live=False,synthetic=True,quest=67193,options=options,callbackSha256=digest,result=result,
        patches=[p.relative_to(WORK).as_posix()for p in stack],sha256=hashlib.sha256(patch.read_bytes().replace(b"\r\n",b"\n")).hexdigest())
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
