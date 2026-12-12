"""Replay a host-confirmed trade and a victory which has no return stage."""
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
BASE="37d6e2e"


def prepare():
    folder=HERE.parent/"67881-intro"
    src=read(folder/"verified.json")
    intro=b.module(folder)
    # Re-extract the native callbacks, listeners and R10 comparisons in memory, including raw file hashes.
    assert json.loads(json.dumps(intro.extract()))==src
    assert src["dispatch"]==src["seqZero"]=="OPEN" and not src["enabled"]
    a,q=[src["quests"][str(n)] for n in (67881,67882)]
    assert [r["sceneHint"] for r in a["route"]]==[1,4,11,18,29,36,40,43]
    assert [r["base"] for r in a["route"]]==[1016815,1017865,2007415,2007416,2007459,1018112,1017739,1017741]
    assert [r["slot"] for r in a["route"]]==[None,2,8,14,22,28,31,33]
    assert [r["level"] for r in a["route"]]==[6433079,6433683,6433678,6433679,6481000,6481756,6433088,6433126]
    assert all(r["zone"]==180 for r in a["route"])
    assert a["receiver"]==q["route"][0]["base"]==1017744 and a["level"]==q["route"][0]["level"]==6433133
    assert a["slot"]==40 and q["route"][0]["slot"] is None
    assert a["reward"]["rewardPC"]==472 and a["reward"]["completePC"]==478 and a["reward"]["skipPC"]==483
    assert src["objects"]["temporary"]==2007461 and [r["base"] for r in src["objects"]["previousTargets"]]==[2007415,2007416]
    assert src["trade"]==dict(stages=[2,3,4,5],item=2002012,quantityGetter="GetQuestUI8BH",quantity=2,
        receiver=1018112,tradeStage=5,tradeScene=36,tradePC=49,tradeResult=1,grantAndConsume="OPEN")
    native=intro.u.native("Quest",{67881})[67881]
    for (scene,pc,lid,base),(stage,no) in zip(src["cast"]["bound"],[(0,0),(0,1),(2,11),(2,9),(2,10),(5,29),(5,30)],strict=True):
        assert native[f"QuestListenerParams[{no}].Listener"]==base
        assert native[f"QuestListenerParams[{no}].ActorSpawnSeq"]==stage
    scenes={r["scene"]:r["steps"] for r in read(driver.ROOT/"data/story/scenes/67881.json")["scenes"]}
    assert [sum(t["kind"]=="bind" for t in scenes[i]) for i in (1,11,37)]==[2,3,2]
    assert any(t["kind"]=="trade" for t in scenes[36]) and any(t["kind"]=="system_talk" for t in scenes[28])
    assert [v for t in scenes[41] if t["kind"]=="cutscene" for v in t["cutsceneIds"]]==[1258]
    assert [t["kind"] for t in scenes[49] if t["kind"].startswith("quest_")]==["quest_reward","quest_completed"]
    assert [r[3] for r in src["cast"]["created"] if r[0]==67881 and r[1]==49]==[1017687,1017689,1011887]
    assert src["duty"]["areaStage"] is None and src["duty"]["prior"]["area"] is None
    entry=src["duty"]["entry"]
    assert [entry[k] for k in ("cfc","content","instanceZone","slot","level","handler","arraySlot","guide")]==[
        60,20005,293,36,4374449,852444,0,1900565]
    trace,=[r for r in b.objective_cases(b.module(HAND/"duty-service").bindings()) if r["quest"]==67881]
    assert not trace["texts"] and not trace["candidate"]
    reward,=[r for r in read(HAND/"duty-reward-quality/verified.json")["rows"] if r["id"]==67881]
    assert reward["gil"]==1500 and not reward["items"] and not reward["optionalItems"]


def run():
    scope.BASE=scope.full.BASE=BASE
    prepare()
    sys.path.insert(0,str(HERE.parent/"67153-service"))
    import walking
    patch=walking.write_patch(HERE/"crystal.patch","CrystalJourney",(HERE/"CrystalJourney.cs.in").read_text(encoding="utf8"))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[walking.HERE/"walk.patch",patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for n in (67881,67882):
            assert book[n]["requirements"]["previous"]==[n-1] and book[n]["level"]==60 and not book[n]["enabled"]
        plan=book[67881]["steps"]
        assert [s["seq"] for s in plan]==[*range(9),255]
        assert [s["type"] for s in plan]==["accept","talk",*(["interact-eobj"]*3),"unresolved","talk","talk","unresolved","report"]
        assert plan[5]["targetEnpc"][0]["enpcBaseId"]==1018112
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["paid"]==result["following"]==result["wins"]==1 and result["returns"]==0
    assert result["trade"]==2 and result["gil"]==1500 and result["next"]==67882 and result["denied"]>100
    record=dict(base=BASE,live=False,registered=False,synthetic=True,
                open=["scene-dispatch","seq-zero","item-transitions","search-sequence","physical-path","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run()
