"""68005. Recheck static evidence and replay each item choice in an isolated synthetic character."""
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
    folder=HERE.parent/"68005-intro"
    src=read(folder/"verified.json")
    intro=b.module(folder)
    tc=intro.u.native("Quest",{68005,68006})
    assert src["dispatch"]=="OPEN" and not src["enabled"]
    assert src["boarding"]["firstHint"]==8 and src["boarding"]["defaultNo"]
    assert src["boarding"]["reboardHints"]==[14,18,27,35]
    assert [(r["slot"],r["zone"]) for r in src["travel"]["areas"]]==[(5,680),(25,628)]
    assert src["travel"]["scene13Actors"]==[1011887,1019541,1018509,1019542]
    assert src["travel"]["opening"]==[491,52]
    for quest,stage,slot,npc in [(68005,1,0,1020439),(68005,2,6,1020442),(68005,2,5,5020000),
                                 (68005,3,11,1020447),(68005,4,16,5010000),(68005,5,25,5020000),
                                 (68005,255,28,1020454),*((68006,0,i,n) for i,n in enumerate(
                                     [1020451,1020452,1020453,1020454,1021740]))]:
        pre=f"QuestListenerParams[{slot}]."
        assert tc[quest][pre+"ActorSpawnSeq"]==stage and tc[quest][pre+"Listener"]==npc
    assert [(r["base"],r["level"]) for r in src["after"]["bindings"] if r["scene"]==1]==[
        (1020453,6848151),(1020451,6848150),(1020452,6880137),(1020454,6848152),(1021740,6880112)]
    def scenes(q):
        return {s["scene"]:s["steps"] for s in read(driver.ROOT/f"data/story/scenes/{q}.json")["scenes"]}
    first,following=scenes(68005),scenes(68006)
    def movies(steps):
        return [i for t in steps if t["kind"]=="cutscene" for i in t["cutsceneIds"]]
    assert movies(first[7])==[1398,1399] and movies(first[26])==[1400,1401] and movies(following[2])==[1402]
    assert sum(t["kind"]=="spawn" for t in first[13])==4 and sum(t["kind"]=="bind" for t in following[1])==5
    assert sum(t["kind"]=="yes_no" for t in first[8])==1
    assert [t["kind"] for t in first[29] if t["kind"].startswith("quest_")]==["quest_reward","quest_completed"]
    leg,=[r for r in b.module(HAND/"duty-physical-entry").inputs()[0] if r["quest"]==68005]
    assert leg["located"] and leg["obj"]["guide"]==1900688 and leg["expected"]["image"]==491
    reward,=[r for r in read(HAND/"duty-reward-quality/verified.json")["rows"] if r["id"]==68005]
    assert not reward["items"] and reward["gil"]==4358
    assert src["optional"]==[[v["item"],v["count"],v["hq"]] for v in reward["optionalItems"]]==[
        [18070,1,True],[18082,1,True],[18088,1,True],[5668,3,False]]
    trace,=[r for r in b.objective_cases(b.module(HAND/"duty-service").bindings()) if r["quest"]==68005]
    assert not trace["texts"] and not trace["candidate"]


def run():
    scope.BASE=scope.full.BASE=BASE
    prepare()
    intro=HERE.parent/"68005-intro"
    assert json.loads(json.dumps(b.module(intro).extract()))==read(intro/"verified.json")
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    patch=walking.write_patch(HERE/"voyage.patch","VoyageJourney",(HERE/"VoyageJourney.cs.in").read_text(encoding="utf8"))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[walking.HERE/"walk.patch",patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for n in (68005,68006):
            assert book[n]["requirements"]["previous"]==[n-1] and book[n]["level"]==61
        assert [(s["seq"],s["type"]) for s in book[68005]["steps"]]==[
            (0,"accept"),(1,"talk"),(2,"unresolved"),(3,"talk"),(4,"unresolved"),(5,"unresolved"),(255,"report")]
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["paid"]==result["following"]==result["boarded"]==result["wins"]==4 and result["hq"]==3
    record=dict(base=BASE,live=False,registered=False,synthetic=True,
                open=["68005-offer-eligibility","dispatch","first-vs-reboard","travel","other-ways-to-arrive",
                      "placement","68006-seq-zero","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run()
