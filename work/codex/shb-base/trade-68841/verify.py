from pathlib import Path
import hashlib,sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="4dbd7f33"
sys.path.insert(0,str(WORK/"hw-base/67153-service"))
from walking import scope,driver,read,write_patch,batch
def run():
    short=batch.module(HAND/"short-main")
    n,t,q,line,ref,ops,tab,seqs,digest=next(iter(short.sources([68841])))
    assert q["requirements"]["previous"]==[68840] and q["level"]==72 and not q["enabled"]
    assert tab["ITEM0"]==2002532 and tab["EOBJECT0"]==2009814
    assert [ops["GetEventItems"][i][3] for i in (14,15,25,26)]==["ITEM0","GetQuestUI8BH","ITEM0","GetQuestUI8CL"]
    assert ops["GetTodoArgs"][21][3]=="GetQuestUI8AH" and ops["GetTodoArgs"][24][2]==4
    targets=[]
    levels=short.u.native("Level",{7935371,7921460,7921461,7921463,7921465,7935372})
    for i,(field,level) in enumerate(zip(["CH","AL","BH","BL"],[7921460,7921461,7921463,7921465])):
        actor="ACTOR"+str(i+1)
        ann=ops["IsAnnounce"];pc=110+i*21
        assert ann[pc][3]==actor and ann[pc+4][3]=="GetQuestUI8"+field and ann[pc+13][2]==i+1
        trade=ops["getNpcTradeItemInfo"];pos=14+i*22
        assert trade[pos][3]==actor and trade[pos+4][3]=="ITEM0" and trade[pos+5][2]==1
        scene=13+i*3
        op=ops["OnScene%05d"%scene]
        assert op[25][3]=="NpcTrade" and op[26][3]=="NPC_TRADE_INVENTORY_MODE_EVENT" and op[30]==("EQ",0,6,1)
        assert (levels[level]["Territory"],levels[level]["Type"],levels[level]["Object"])==(813,8,tab[actor])
        targets.append([tab[actor],level,scene,"UI8"+field,i+1])
    assert levels[7935371]["Object"]==2009814 and levels[7935372]["Type"]==51
    assert ops["IsAcceptEvent"][263][3]=="BASE_ID_TERRITORY_TYPE" and tab[ops["IsAcceptEvent"][269][3]]==1028955
    assert q["steps"][5]["targetEnpc"][0]["levelRow"] is None
    scope.BASE=scope.full.BASE=BASE
    stack=[WORK/p for p in read(HAND/"battle-transitions/verified.json")["patches"]]
    stack.append(write_patch(HERE/"trade.patch","FeedCredit",(HERE/"Rule.cs.in").read_text(encoding="utf8")))
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        dst=tree/"src/Reimagined.Runs"
        (dst/"BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
        (dst/"Fixture.cs").write_text((HERE/"Fixture.cs.in").read_text(encoding="utf8"),encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,batch.module(HAND/"contact-settlement").extra())
    assert result["orders"]==24 and result["stage"]==5 and result["paid"]==0
    record=dict(base=BASE,live=False,registered=False,synthetic=True,quest=n,targets=targets,source=digest,result=result,
        patches=[p.relative_to(WORK).as_posix()for p in stack],sha256LF=hashlib.sha256(stack[-1].read_text(encoding="utf8").encode()).hexdigest())
    (HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
    print(result)
if __name__=="__main__":
    if not __debug__:raise ValueError()
    run()
