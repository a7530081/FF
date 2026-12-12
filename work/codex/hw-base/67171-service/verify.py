"""Replay the existing 67171 and 67172 quests in the same isolated store."""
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
BASE="7b95e49"

def run():
    scope.BASE=scope.full.BASE=BASE
    short=b.module(HAND/"short-main")
    assert json.loads(json.dumps(short.verify()))==read(short.HERE/"verified.json")["rows"]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([67171,67172]):
        a=n==67171
        assert k["level"]==(55 if a else 56) and t["ExpFactor"]==400
        assert [x[3] for x in ops["OnScene00000"] if x[0]=="SELF"]==["LookAt","QuestOffer"]
        assert [(r[3],tab.get(code[i+1][3])) for f,code in ops.items() if f.startswith("OnScene")
                for i,r in enumerate(code[:-1]) if r[0]=="SELF" and r[3] in ("BindCharacter","PlayCutScene")]==(
                [("BindCharacter",5899672)]+[("PlayCutScene",x) for x in [843,844,845]] if a else
                [("PlayCutScene",x) for x in (846,847,849,850)])
        ev=ops["IsAcceptEvent"]
        if a:assert all(r[3]!="SEQ_0" for r in ev)
        else:
            assert [ev[i][3] for i in [5,8,12,19,35,38]]==["SEQ_0","ACTOR0","GetQuestUI8AL","GetQuestBitFlag8","SEQ_FINISH","ACTOR2"]
            assert [tuple(t[f"OptionalItem{field}Reward[{i}]"] for field in ("","Count","IsHQ")) for i in range(4)]==[(10806,1,True),(10890,1,True),(10932,1,True),(5825,5,False)]
        assert ops["OnScene00004"][13 if a else 19:15 if a else 21]==[("TEST",3,0,0),("JMP",0,20 if a else 23,0)]
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    patch=walking.write_patch(HERE/"song.patch","SongJourney",(HERE/"SongJourney.cs.in").read_text(encoding="utf8"))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/'duty-service/scope.json')
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for n in (67171,67172):
            assert not book[n]["enabled"] and not book[n]["rewards"]["systemRewards"]
            assert [(s["seq"],s["type"]) for s in book[n]["steps"]]==[(0,"accept"),(255,"report")]
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["paid"]==8 and result["checks"]>result["denied"]>0 and result["prizes"]==[10806,10890,10932,5825]
    record=dict(base=BASE,live=False,registered=False,synthetic=True,priorAssumed=67170,
                open=["67170-dispatch","SEQ_0","scene-order","zone-change","skip","live-credit"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)

if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run()
