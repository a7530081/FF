"""Replay three short journeys with separate synthetic characters."""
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
BASE="34dbe92"

def run():
    scope.BASE=scope.full.BASE=BASE
    short=b.module(HAND/"short-main")
    assert json.loads(json.dumps(short.verify()))==read(short.HERE/"verified.json")["rows"]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([69298,70062,70424]):
        assert k["requirements"]["previous"]==[70000 if n==70062 else n-1]
        assert t["ExpFactor"]==(400 if n==70424 else 20)
        assert ("IsAcceptEvent" in ops)==(n==70424)
        assert ops["OnScene00000"][0 if n==70424 else 3][3]=="QuestOffer"
        r=ops["OnScene00004" if n==70062 else "OnScene00003"]
        pay,done,jump={69298:(43,49,54),70062:(641,647,674),70424:(61,67,69)}[n]
        assert r[pay][3]=="QuestReward" and r[done][3]=="QuestCompleted" and r[pay+5]==("JMP",0,jump,0)
        if n==70062:
            assert ops["OnScene00002"][35][3]=="QuestAccepted"
            assert [r[i][3] for i in [0,2,5,17,20,40,43,55]]==["GetRace","GetSex","RACE_LALAFELL","RACE_ROEGADYN","SEX_MALE","RACE_JJM","SEX_MALE","SEX_MALE"]
            assert [r[i][2] for i in (7,16,19,22,31,39,42,45,54,57,65)]==[17,73,40,32,73,73,55,55,73,66,73]
            assert [tab[r[i+1][3]] for i,v in enumerate(r[:-1]) if v[3]=="CreateCharacter"]==[1042856,1042855,1042854,1042855,1042853,1042854]
            assert r[355][3]=="Menu" and r[363:365]==[("EQ",0,7,1),("JMP",0,412,0)]
            assert [(t[f"Reward[{i}]"],t[f"ItemCountReward[{i}]"],t[f"Unknown{i}"]) for i in range(5)]==[(37078+i,1,False) for i in range(5)]
        if n==69298:
            assert [t[f"OptionalItemReward[{i}]"] for i in range(4)]==[27891,27883,27884,27994]
            assert all(t[f"OptionalItemCountReward[{i}]"]==2 and not t[f"OptionalItemIsHQReward[{i}]"] for i in range(4))
        if n==70424:
            levels=short.u.native("Level",set(range(10318149,10318153)))
            for i in range(1,5):
                pos=10318148+i
                assert tab[r[(i-1)*3+1][3]]==pos
                assert levels[pos]["Type"]==8 and levels[pos]["Territory"]==1188
                assert levels[pos]["Object"]==1046667+i==t[f"QuestListenerParams[{i}].Listener"]
                assert t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==255
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    patch=walking.write_patch(HERE/"short.patch","FinalShortJourney",(HERE/"FinalShortJourney.cs.in").read_text(encoding="utf8"))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for n in (69298,70062,70424):
            assert not book[n]["enabled"] and not book[n]["rewards"]["systemRewards"]
            assert [(s["seq"],s["type"]) for s in book[n]["steps"]]==[(0,"accept"),(255,"report")]
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["paid"]==result["run"]==21 and result["checks"]>result["denied"]>0
    record=dict(base=BASE,live=False,registered=False,synthetic=True,priorAssumed=[69297,70000,70423],
                open=["70000-result","missing-callbacks","race-mapping","scene-order","zone-change","skip","live-credit"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)

if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run()
