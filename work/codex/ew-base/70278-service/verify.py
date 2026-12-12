"""70278 to 70279. Verify native evidence and replay only host-confirmed observations."""
from pathlib import Path
import json
import sys
import shutil
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="30c8f4d"


def prepare():
    folder=HERE.parent/"70278-continuation"
    src=read(folder/"verified.json")
    assert json.loads(json.dumps(b.module(folder).extract()))==src
    old=read(HERE.parent/"70278-intro/verified.json")
    assert src["mode"]=="noTodo" and not src["live"] and not src["registered"]
    a,n=old["issuers"]
    assert [(x["quest"],x["npc"],x["level"],x["area"],x["slot"],x["offerScene"],x["acceptedScene"])for x in [a,n]]==[
        (70278,1045482,9906225,1162,None,0,1),(70279,1045758,9943302,959,None,0,1)]
    assert not a["bound"] and [(r["npc"],r["level"],r["slot"])for r in n["bound"]]==[
        (1045757,9943301,0),(1045759,9943303,1),(1045488,9907002,2)]
    assert n["callbacks"]["created"]["npc"]==1042980 and src["nextOffer"]["acceptedPC"]==714
    assert [old["first"][k]for k in ("eobj","level","area","slot","sceneCandidates")]==[2013357,9906229,1162,3,[5,6,7]]
    assert [r["cut"]for r in src["movies"]]==[3068,3069,3070,3071]
    assert old["transport"]["toCube"]==dict(eobj=2013365,level=9906321,area=1162,slots=[11,14],announce=[True,False],questionCandidate=14)
    trip=src["travel"]
    assert trip["requiredRoute"]==trip["layerActivation"]=="OPEN" and not trip["directWarpToCube"]
    assert [tuple(row[k] for k in ("origin","base","level","handler","arraySlot","warp","destination","zone"))
            for row in trip["links"][:2]]==[(1159,2013366,9906959,854684,1,131528,9906322,1162),
                                         (1162,2013363,9906334,131527,None,131527,9879485,959)]
    assert [trip["placements"][k]["layer"]for k in ("9906959","10034926","9906334")]==[275058,275056,275042]
    assert trip["placements"]["9906959"]["xyz"]==trip["placements"]["10034926"]["xyz"]
    assert [old["returnEvent"][k]for k in ("stage","territory","bit","base","sceneCandidate","cutscene")]==[3,959,1,5020000,15,3071]
    assert [old["report"][k]for k in ("npc","level","slot","scene")]==[1045757,9943301,16,19]
    leg,=[r for r in b.module(HAND/"duty-physical-entry").inputs()[0]if r["quest"]==70278]
    assert leg["located"] and leg["obj"]==dict(zone=1159,level=9906958,eobj=2013364,handler=854676,arraySlot=0,guide=1900832)
    assert leg["expected"]==dict(scene=7,method="LogMessageContentOpen",content=20089,image=1174)
    trace,=[r for r in b.objective_cases(b.module(HAND/"duty-service").bindings())if r["quest"]==70278]
    assert [trace[k]for k in ("stage","cfc","content","zone","listener","slot")]==[2,949,20089,1140,8,12]
    assert not trace["texts"] and not trace["todo"] and not trace["candidate"]
    reward,=[r for r in read(HAND/"duty-reward-quality/verified.json")["rows"]if r["id"]==70278]
    assert (reward["gil"],reward["exp"])==(4063,20) and not reward["items"]
    assert [(r["item"],r["count"],r["hq"])for r in reward["optionalItems"]]==[(i,1,False)for i in range(33918,33921)]


def run():
    scope.BASE=scope.full.BASE=BASE
    prepare()
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    patch=walking.write_patch(HERE/"red-moon.patch","RedMoonJourney",(HERE/"RedMoonJourney.cs.in").read_text(encoding="utf8"))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for n in (70278,70279):
            assert book[n]["requirements"]["previous"]==[n-1] and book[n]["level"]==90 and not book[n]["enabled"]
        assert [(s["seq"],s["type"]) for s in book[70278]["steps"]]==[
            (0,"accept"),(1,"interact-eobj"),(2,"unresolved"),(3,"unresolved"),(255,"report")]
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert all(result[k]==3 for k in ("paid","following","opened","wins","returns"))
    assert result["prizes"]==[33918,33919,33920] and result["next"]==70279 and result["denied"]>=360
    record=dict(base=BASE,live=False,registered=False,synthetic=True,
                open=["eligibility","first-dispatch","seq-zero","reward-wire-index","cube-dispatch","moon-and-sea-order","layer-activation","physical-only","director-verdict","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run()
