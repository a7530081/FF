"""Test a single TC quest through the next acceptance. No original client actions."""
from pathlib import Path
import json
import sys
import shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="cd4cb18"


def prepare():
    src=read(HERE.parent/"69913-intro/verified.json")
    assert src["seqZero"] is None and not src["live"] and not src["registered"]
    a,z=src["accept"]
    assert a["previous"]==[69903,69912] and z["previous"]==[69913]
    assert (a["guard"],z["guard"])==("external-only","requires-confirmed-SEQ_0")
    assert (a["issuer"],a["area"],a["location"],a["slot"])==(1040291,987,8956856,None)
    assert (z["issuer"],z["area"],z["location"],z["slot"],z["binding"])==(1040252,957,8932756,None,8932757)
    assert src["talk"]==dict(stage=1,npc=1037646,level=8866625,slot=0,scene=3,area=957,AL=0,flag1=False)
    assert src["offerMovie"]==dict(scene=2,movie=2616,pop=9020035,area=962,dispatch=None)
    w=src["wait"]
    assert [w[k] for k in ("stage","object","level","slot","scene","area","action","hidden","reply","image","content")]==[
        2,2011956,8945937,2,6,957,12,2011959,[45,46,47],996,78]
    assert w["created"]==[1036118,1036119,1026569,1026570,1026571,1032779,1036120,1016760,1038053]
    assert src["extraObject"]["id"]==2011957 and src["extraObject"]["level"] is None
    assert src["arrival"]==dict(stage=4,slot=16,area=957,scene=19,movies=[2617,2618],pop=8932820)
    assert src["report"]==dict(slot=17,scene=20,area=957,actor=1040252,level=8932756,bound=8932757,boundSlot=18,
                               pay=45,done=51,cancel=60,gil=3000)
    s={i:{v["scene"]:v["steps"] for v in read(driver.ROOT/f"data/story/scenes/{i}.json")["scenes"]}
       for i in [69913,69914]}
    for q,sc in [(69913,20),(69914,1)]:
        assert sum(t["kind"]=="bind" for t in s[q][sc])==1
        assert not any(t["kind"]=="spawn" for t in s[q][sc])
    for sc,order in [(2,[2616]),(19,[2617,2618])]:
        assert [i for t in s[69913][sc] if t["kind"]=="cutscene" for i in t["cutsceneIds"]]==order
    assert [t["kind"] for t in s[69913][20] if t["kind"].startswith("quest_")]==["quest_reward","quest_completed"]
    seq=[v["kind"] for v in s[69913][6]]
    assert seq.count("spawn")==9 and [k for k in seq if k in ("menu","log_message","screen_image")]==[
        "menu","screen_image","log_message"]
    d=src["duty"]
    assert d["todo"]==35 and d["texts"]==list(range(27100,27106)) and d["noExactName"] and d["boss"] is None
    door,=[r for r in b.module(HAND/"duty-physical-entry").inputs()[0] if r["quest"]==69913]
    assert door["located"] and door["obj"]==dict(zone=957,level=8945944,eobj=2011959,handler=854437,arraySlot=0,guide=1900788)
    assert door["expected"]==dict(scene=6,method="LogMessageContentOpen",content=78,image=996)
    assert [door[k] for k in ("zone","cfc","slot","areaSlot","area","after")]==[952,783,5,16,957,255]
    reward,=[r for r in read(HAND/"duty-reward-quality/verified.json")["rows"] if r["id"]==69913]
    assert not reward["optionalItems"] and not reward["items"] and reward["gil"]==3000


def run():
    scope.BASE=scope.full.BASE=BASE
    prepare()
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    patch=walking.write_patch(HERE/"tower.patch","TowerJourney",(HERE/"TowerJourney.cs.in").read_text(encoding="utf8"))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[walking.HERE/"walk.patch",patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for n,prev in [(69913,[69903,69912]),(69914,[69913])]:
            req=book[n]["requirements"]
            assert req["previous"]==prev and req["previousJoin"]=="all" and book[n]["level"]==81
            assert req["categoryId"]==142
        assert [(s["seq"],s["type"]) for s in book[69913]["steps"]]==[
            (0,"accept"),(1,"talk"),(2,"interact-eobj"),(3,"unresolved"),(4,"unresolved"),(255,"report")]
        shutil.copyfile(HERE/"Fixture.cs.in",tree/"src/Reimagined.Runs/TowerTestOnly.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["paid"]==result["following"]==result["wins"]==result["returned"]==3
    assert result["gil"]==3000 and result["targets"]==18 and result["prior"]==2
    record=dict(base=BASE,live=False,registered=False,synthetic=True,
                open=["69913-stage-0-host-eligibility","69914-SEQ_0","dispatch","live-placements","travel",
                      "wait-action","entrance-visibility","dungeon-mechanics","boss-identity","victory","skip"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run()
