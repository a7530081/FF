"""Replay the existing 70445 route unchanged, then verify the 70446 reward in the same isolated store."""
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
BASE="7d9aa3e"

def run():
    scope.BASE=scope.full.BASE=BASE
    old=HERE.parent/"70445-service"
    b.module(old).prepare()
    short=b.module(HAND/"short-main")
    rows=short.verify()
    assert json.loads(json.dumps(rows))==read(short.HERE/"verified.json")["rows"]
    src,=[r for r in rows if r["id"]==70446]
    assert src["finish"]==dict(base=1047726,level=10306545,area=1185,kind=8) and src["slot"]==0
    assert src["calls"]==dict(QuestAccepted=[1,33],QuestReward=[3,33],QuestCompleted=[3,39])
    assert src["cutsceneReads"]==[[2,7,3322],[2,10,3323],[4,2,3324]]
    assert src["gil"]==1120 and src["choiceCount"]==0 and src["prior"]==[70445]
    n,t,k,line,ref,ops,tab,seqs,digest=next(short.sources([70446]))
    assert ops["OnScene00003"][37:39]==[("TEST",3,0,0),("JMP",0,44,0)]
    assert ops["IsAcceptEvent"][11:13]==[("LOADBOOL",7,1,0),("RETURN",7,2,0)]
    assert src["callbackReads"][:2]==[(5,"SEQ_FINISH"),(8,"ACTOR1")]
    assert (HERE/"Probe.cs").read_text(encoding="utf8").startswith((old/"Probe.cs").read_text(encoding="utf8").split("Console.WriteLine(")[0])
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    patch=walking.write_patch(HERE/"day.patch","DawnClaim",(HERE/"DawnClaim.cs.in").read_text(encoding="utf8"))
    prev=read(old/"verified.json")
    stack=[WORK/p for p in prev["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        assert not book[70446]["enabled"] and not book[70446]["rewards"]["systemRewards"]
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    for key,val in prev["result"].items():
        if key in ("checks","denied"):assert result[key]>val
        else:assert result[key]==val
    assert result["netGil"]==2463 and result["secondPaid"]==1
    record=dict(base=BASE,live=False,registered=False,synthetic=True,
                open=prev["open"]+["70446-scene-binding","scene4-order","skip","real-credit","70447"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result,
                added={k:result[k]-prev["result"][k] for k in ("checks","denied")})
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)

if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run()
