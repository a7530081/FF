"""Replay the existing 67177 and 67178 quests in the same isolated store."""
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
BASE="34e76ce"

def run():
    scope.BASE=scope.full.BASE=BASE
    short=b.module(HAND/"short-main")
    assert json.loads(json.dumps(short.verify()))==read(short.HERE/"verified.json")["rows"]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([67177,67178]):
        a=n==67177
        assert k["level"]==57 and t["GilReward"]==(752 if a else 470) and t["ExpFactor"]==400
        ev=ops["IsAcceptEvent"]
        assert [ev[i][3] for i in (5,8,12,19)]==["SEQ_0","ACTOR0","GetQuestUI8AL","GetQuestBitFlag8"]
        assert ev[38 if a else 44][3]==("ACTOR2" if a else "ACTOR3")
        level=5852706 if a else 5877111
        actor=1012580 if a else 1013076
        lv=short.u.native("Level",{level})[level]
        assert (lv["Type"],lv["Object"],lv["Territory"])==(8,actor,419 if a else 418)
        assert t["QuestListenerParams[0].Listener"]==actor and t["QuestListenerParams[0].ActorSpawnSeq"]==0
        def args(scene,method):
            r=ops[f"OnScene{scene:05d}"]
            return [tab[r[i+1][3]] for i,v in enumerate(r) if v[0]=="SELF" and v[3]==method]
        assert args(0,"BindCharacter")==([] if a else [level]) and args(1,"BindCharacter")==[level]
        assert args(3 if a else 4,"PlayCutScene")==([858,859,861,862] if a else [863])
        if a:
            assert args(4,"CreateCharacter")==[1011887,1012111,1008193]
            r=ops["OnScene00004"]
            assert r[189][3]=="Menu" and r[196][3]=="UI_SELECT_CANCEL"
            assert r[197:202]==[("EQ",1,6,7),("JMP",0,201,0),("EQ",0,6,0),("JMP",0,202,0),("LOADK",6,3,0)]
            assert [r[i] for i in (202,245,285)]==[("EQ",0,6,b) for b in (1,2,3)]
            assert ops["OnScene00009"][15][3]=="YesNo"
        r=ops["OnScene00005" if a else "OnScene00004"]
        assert r[10 if a else 32:12 if a else 34]==[("TEST",3,0,0),("JMP",0,26 if a else 45,0)]
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    patch=walking.write_patch(HERE/"change.patch","ChangeJourney",(HERE/"ChangeJourney.cs.in").read_text(encoding="utf8"))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for n in (67177,67178):
            assert not book[n]["enabled"] and not book[n]["rewards"]["systemRewards"]
            assert [(s["seq"],s["type"]) for s in book[n]["steps"]]==[(0,"accept"),(255,"report")]
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["paid"]==10 and result["checks"]>result["denied"]>0 and result["answers"]==[1,2,3,0,None]
    record=dict(base=BASE,live=False,registered=False,synthetic=True,priorAssumed=67176,
                open=["67176-dispatch","SEQ_0","scene-order","zone-change","skip","live-credit"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)

if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run()
