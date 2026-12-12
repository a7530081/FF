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
BASE="e9b4c57"


def prepare():
    src=read(HERE.parent/"68680-intro/verified.json")
    assert src["dispatch"]=="OPEN" and not src["enabled"]
    a,z=[src["quests"][str(n)] for n in (68680,68681)]
    assert a["issuer"]==1025597 and a["end"]==z["issuer"]==1026268 and a["slot"]==20
    assert z["issuerSlot"] is None and z["issuerLevel"]==a["level"]==7592887
    assert all(v["needsZero"] for q in [a,z] for v in q["finish"].values())
    assert [(x["npc"],x["slot"],x["level"]) for x in a["bindings"]]==[
        (1025545,0,7343652),(1026259,1,7592104),(1026260,2,7592105)]
    assert [(x["npc"],x["slot"],x["level"]) for x in z["bindings"] if x["scene"]==1]==[
        (1026269,0,7592889),(1026270,1,7592895),(1026271,2,7592906),(1026272,3,7592908)]
    assert src["duty"]["missingFromR10"]==[3]
    assert src["duty"]["arrival"]==dict(stage=3,area=759,range=7592969,slot=19,flag=1,pc=167,scene=20,movie=1808)
    assert src["guard"]["before"]["sceneHint"]==5
    s={i:{v["scene"]:v["steps"] for v in read(driver.ROOT/f"data/story/scenes/{i}.json")["scenes"]}
       for i in [68680,68681]}
    for q,count in [(68680,3),(68681,4)]:
        assert sum(t["kind"]=="bind" for t in s[q][1])==count
        assert not any(t["kind"]=="spawn" for t in s[q][1])
    assert [i for t in s[68680][20] if t["kind"]=="cutscene" for i in t["cutsceneIds"]]==[1808]
    assert [t["kind"] for t in s[68680][21] if t["kind"].startswith("quest_")]==["quest_reward","quest_completed"]
    assert [v["kind"] for v in s[68680][6] if v["kind"] in ("log_message","screen_image")]==["screen_image","log_message"]
    audit=b.module(HAND/"quest-reward-quality-audit")
    levels={7350474:(1025597,744),7592853:(1026261,614),7592887:(1026268,759),7295572:(1025354,759)}
    tc=audit.u.native("Level",set(levels),{"Type","Object","Territory"})
    for key,(obj,area) in levels.items():
        assert tc[key]==dict(Type=8,Object=obj,Territory=area)
    door,=[r for r in b.module(HAND/"duty-physical-entry").inputs()[0] if r["quest"]==68680]
    assert door["located"] and door["obj"]==dict(zone=614,level=7603507,eobj=2009596,handler=853848,arraySlot=0,guide=1900730)
    assert door["expected"]==dict(scene=6,method="LogMessageContentOpen",content=63,image=637)
    assert [door[k] for k in ("zone","cfc","slot","areaSlot","area","after")]==[1173,585,11,19,759,255]
    trace,=[r for r in b.objective_cases(b.module(HAND/"duty-service").bindings()) if r["quest"]==68680]
    assert not trace["texts"] and not trace["candidate"]
    reward,=[r for r in read(HAND/"duty-reward-quality/verified.json")["rows"] if r["id"]==68680]
    assert not reward["optionalItems"] and not reward["items"] and reward["gil"]==4265


def run():
    scope.BASE=scope.full.BASE=BASE
    prepare()
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    patch=walking.write_patch(HERE/"burn.patch","BurnJourney",(HERE/"BurnJourney.cs.in").read_text(encoding="utf8"))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[walking.HERE/"walk.patch",patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for n in (68680,68681):
            assert book[n]["requirements"]["previous"]==[n-1] and book[n]["level"]==70
        assert [(s["seq"],s["type"]) for s in book[68680]["steps"]]==[
            (0,"accept"),(1,"talk"),(2,"unresolved"),(3,"unresolved"),(255,"report")]
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["paid"]==1 and result["following"]==68681 and result["gil"]==4265
    record=dict(base=BASE,live=False,registered=False,synthetic=True,
                open=["SEQ_0","dispatch","live-placements","travel","dungeon-mechanics","victory"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run()
