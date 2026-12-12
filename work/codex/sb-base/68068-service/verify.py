"""68068. Recheck static evidence and replay each item choice in an isolated synthetic character."""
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
    folder=HERE.parent/"68068-intro"
    src=read(folder/"verified.json")
    intro=b.module(folder)
    assert json.loads(json.dumps(intro.extract()))==src
    assert src["dispatch"]==src["seqZero"]=="OPEN" and not src["enabled"]
    a,n=[src["quests"][str(q)] for q in (68068,68069)]
    assert [r["base"] for r in a["route"]]==[1020827,1020589,2008200,1020593]
    assert [r["sceneHint"] for r in a["route"]]==[1,5,None,15]
    assert [r["slot"] for r in a["route"]]==[None,3,7,12]
    assert [(r["base"],r["level"],r["slot"]) for r in src["bindings"][:9]]==[
        (1020586,6853903,0),(1020587,6853905,1),(1020588,6853906,2),
        (1020590,6853912,4),(1020591,6853914,5),(1020592,6853915,6),
        (1020590,6853912,0),(1020591,6853914,1),(1020592,6853915,2)]
    assert n["route"][0]["base"]==1020589 and n["route"][0]["slot"] is None
    assert a["reward"]["scene"]==26 and a["slot"]==24 and a["receiver"]==1020592
    assert [r["field"] for r in src["resonance"]["counters"]]==["AL","AH"]
    assert src["resonance"]["emptyScenes"]==[9,10] and src["resonance"]["firstWarpScene"]=="OPEN"
    assert [(r["slot"],r["zone"]) for r in src["transfers"]["areas"]]==[(9,683),(23,612)]
    assert [r["cut"] for r in src["cuts"]]==[1465,1466,1467]
    assert src["menu"]["mergePC"]==97 and src["menu"]["requiredAnswer"]=="OPEN"
    assert (src["menu"]["content"],src["menu"]["image"])==(20048,502)
    scenes={s["scene"]:s["steps"] for s in read(driver.ROOT/"data/story/scenes/68068.json")["scenes"]}
    assert [sum(x["kind"]=="bind" for x in scenes[s]) for s in (1,5)]==[3,3]
    assert [v for s in (12,25) for x in scenes[s] if x["kind"]=="cutscene" for v in x["cutsceneIds"]]==[1465,1466,1467]
    assert [x["kind"] for x in scenes[26] if x["kind"].startswith("quest_")]==["quest_reward","quest_completed"]
    leg,=[r for r in b.module(HAND/"duty-physical-entry").inputs()[0] if r["quest"]==68068]
    assert leg["located"] and leg["obj"]["guide"]==1900689 and leg["expected"]["image"]==502
    reward,=[r for r in read(HAND/"duty-reward-quality/verified.json")["rows"] if r["id"]==68068]
    assert reward["gil"]==4229 and [[r["item"],r["count"],r["hq"]] for r in reward["optionalItems"]]==a["choices"]
    trace,=[r for r in b.objective_cases(b.module(HAND/"duty-service").bindings()) if r["quest"]==68068]
    assert not trace["texts"] and not trace["candidate"]


def run():
    scope.BASE=scope.full.BASE=BASE
    prepare()
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    patch=walking.write_patch(HERE/"bliss.patch","BlissJourney",(HERE/"BlissJourney.cs.in").read_text(encoding="utf8"))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[walking.HERE/"walk.patch",patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for n in (68068,68069):
            assert book[n]["requirements"]["previous"]==[n-1] and book[n]["level"]==67 and not book[n]["enabled"]
        assert [(s["seq"],s["type"]) for s in book[68068]["steps"]]==[
            (0,"accept"),(1,"talk"),(2,"interact-eobj"),(3,"unresolved"),(4,"talk"),
            (5,"unresolved"),(6,"unresolved"),(255,"report")]
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert all(result[k]==12 for k in ("paid","following","touched","arrived","wins","returns"))
    assert result["hq"]==9 and result["next"]==68069
    assert result["pairs"]==[dict(answer=a,option=b) for a in range(3) for b in range(4)]
    record=dict(base=BASE,live=False,registered=False,synthetic=True,
                open=["seq-zero","first-dispatch","resonance-action","warp-confirmation","placement","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print({k:v for k,v in result.items() if k!="pairs"})


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run()
