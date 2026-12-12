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
BASE="42028ab"


def prepare():
    src=read(HERE.parent/"68836-intro/verified.json")
    assert src["dispatch"]=="OPEN" and not src["enabled"]
    a,z=[src["quests"][str(n)] for n in (68836,68837)]
    assert a["previous"]==[68826,68835] and z["previous"]==[68836]
    assert a["issuer"]==1028923 and z["issuer"]==1029846 and a["slot"] is None and z["slot"] is None
    assert [(v["npc"],v["level"],v["slot"],v["sceneHint"]) for v in a["contacts"]]==[
        (1028923,7919070,0,2),(1028928,7919040,1,3),(1029846,7929693,2,4)]
    assert [bool(v["conditions"]) for v in a["contacts"]]==[False,False,True]
    assert [(x["npc"],x["slot"],x["level"]) for x in a["bindings"]]==[
        (1029847,3,7929694),(1029848,4,7929695),(1029849,5,7929696)]
    assert [(x["npc"],x["slot"],x["level"]) for x in z["bindings"]]==[
        (1029847,0,7929694),(1029848,1,7929695),(1029849,2,7929696),(1028930,3,7928725)]
    d=a["duty"]
    assert d["arrival"]==dict(stage=5,territory=813,level=7929697,slot=11,bit=1,pc=83)
    assert d["cut"]["order"]==[1976,1977,1978] and not d["cut"]["branches"]
    assert d["report"]["slot"]==12 and d["report"]["reward"]["scene"]==13
    assert not any(v["needsZero"] for v in d["report"]["finish"].values())
    s={i:{v["scene"]:v["steps"] for v in read(driver.ROOT/f"data/story/scenes/{i}.json")["scenes"]}
       for i in [68836,68837]}
    for q,sc,count in [(68836,4,3),(68837,1,4)]:
        assert sum(t["kind"]=="bind" for t in s[q][sc])==count
        assert not any(t["kind"]=="spawn" for t in s[q][sc])
    for sc,order in [(1,[1975]),(12,d["cut"]["order"])]:
        assert [i for t in s[68836][sc] if t["kind"]=="cutscene" for i in t["cutsceneIds"]]==order
    assert [t["kind"] for t in s[68836][13] if t["kind"].startswith("quest_")]==["quest_reward","quest_completed"]
    assert [v["kind"] for v in s[68836][4] if v["kind"] in ("log_message","screen_image")]==["screen_image","log_message"]
    audit=b.module(HAND/"quest-reward-quality-audit")
    levels={7919070:(1028923,844),7919040:(1028928,813),7929693:(1029846,813),7928725:(1028930,813)}
    tc=audit.u.native("Level",set(levels),{"Type","Object","Territory"})
    for key,(obj,area) in levels.items():
        assert tc[key]==dict(Type=8,Object=obj,Territory=area)
    t=audit.u.native("Quest",{68836})[68836]
    assert t["PreviousQuestJoin"]==1 and [t[f"PreviousQuest[{j}]"] for j in range(3)]==[68826,68835,0]
    door,=[r for r in b.module(HAND/"duty-physical-entry").inputs()[0] if r["quest"]==68836]
    assert door["located"] and door["obj"]==dict(zone=813,level=7929698,eobj=2009808,handler=853991,arraySlot=0,guide=1900745)
    assert door["expected"]==dict(scene=4,method="LogMessageContentOpen",content=72,image=742)
    assert [door[k] for k in ("zone","cfc","slot","areaSlot","area","after")]==[837,676,6,11,813,255]
    trace,=[r for r in b.objective_cases(b.module(HAND/"duty-service").bindings()) if r["quest"]==68836]
    assert trace["texts"]==d["objectiveIds"]==list(range(22100,22106)) and trace["todo"]==6
    assert trace["candidate"]==d["candidate"]==[8301,10124]
    reward,=[r for r in read(HAND/"duty-reward-quality/verified.json")["rows"] if r["id"]==68836]
    assert not reward["optionalItems"] and not reward["items"] and reward["gil"]==4663


def run():
    scope.BASE=scope.full.BASE=BASE
    prepare()
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    patch=walking.write_patch(HERE/"ward.patch","WardJourney",(HERE/"WardJourney.cs.in").read_text(encoding="utf8"))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[walking.HERE/"walk.patch",patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for n,prev in [(68836,[68826,68835]),(68837,[68836])]:
            req=book[n]["requirements"]
            assert req["previous"]==prev and req["previousJoin"]=="all" and book[n]["level"]==71
        assert [(s["seq"],s["type"]) for s in book[68836]["steps"]]==[
            (0,"accept"),(1,"talk"),(2,"talk"),(3,"talk"),(4,"unresolved"),(5,"unresolved"),(255,"report")]
        shutil.copyfile(HERE/"Fixture.cs.in",tree/"src/Reimagined.Runs/WardTestOnly.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["paid"]==1 and result["following"]==68837 and result["gil"]==4663
    assert result["targets"]==6 and result["prior"]==2
    record=dict(base=BASE,live=False,registered=False,synthetic=True,
                open=["68836-stages-0-1-2-host-eligibility","68837-SEQ_0","dispatch","live-placements","travel",
                      "aether-currents","dungeon-mechanics","victory","skip"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run()
