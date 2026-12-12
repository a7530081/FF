"""Replay the existing 67185 and 67204 quests in independent synthetic stores."""
from pathlib import Path
import sys
import json
import shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="c3debb9"

def run():
    scope.BASE=scope.full.BASE=BASE
    short=b.module(HAND/"short-main")
    assert json.loads(json.dumps(short.verify()))==read(short.HERE/"verified.json")["rows"]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([67185,67204]):
        a=n==67185
        assert t["GilReward"]==(564 if a else 705) and t["ExpFactor"]==400
        assert k["level"]==(57 if a else 59) and k["requirements"]["previous"]==[n-1]
        def args(scene,method):
            r=ops[f"OnScene{scene:05d}"]
            return [tab[r[i+1][3]] for i,v in enumerate(r) if v[0]=="SELF" and v[3]==method]
        assert args(1,"CreateCharacter")==([1011887,1008193,1012494,1012492,1012125] if a else [1012464])
        assert args(2 if a else 3,"PlayCutScene")==([872,873] if a else [897,898,899])
        assert ops["OnScene00000"][0 if a else 3][3]=="QuestOffer"
        assert ops["OnScene00001"][310 if a else 228][3]=="QuestAccepted"
        assert ops["OnScene00008" if a else "OnScene00003"][30 if a else 51][3]=="QuestCompleted"
        if a:
            assert [ops["IsAcceptEvent"][i][3] for i in (5,8,12,19,59,62)]==["SEQ_0","ACTOR0","GetQuestUI8AL","GetQuestBitFlag8","SEQ_FINISH","ACTOR6"]
            assert k["issuer"]["name"]==k["receiver"]["name"]
            assert ops["OnScene00008"][24][3]=="QuestReward" and ops["OnScene00008"][29]==("JMP",0,32,0)
        else:
            assert "IsAcceptEvent" not in ops and t["MountRequired"]==0 and tab["MOUNT0"]==50
            assert k["steps"][-1]["targetEobj"][0]["eobjId"]==2005465
            assert ops["OnScene00002"][9][3]=="QuestReward" and ops["OnScene00002"][14]==("JMP",0,23,0)
            assert not any(op[3]=="MOUNT0" for r in ops.values() for op in r)
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    patch=walking.write_patch(HERE/"sky.patch","SkyJourney",(HERE/"SkyJourney.cs.in").read_text(encoding="utf8"))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for n in (67185,67204):
            assert not book[n]["enabled"] and not book[n]["rewards"]["systemRewards"]
            assert [(s["seq"],s["type"]) for s in book[n]["steps"]]==[(0,"accept"),(255,"report")]
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["paid"]==2 and result["checks"]>result["denied"]>0
    record=dict(base=BASE,live=False,registered=False,synthetic=True,priorAssumed=[67184,67203],
                open=["67204-interaction","scene-2-to-3","mount-entitlement","SEQ_0","scene-order","zone-change","skip","live-credit"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)

if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run()
