"""69945 to 69946. Verify native evidence and replay only host-confirmed observations."""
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
    folder=HERE.parent/"69945-intro"
    src=read(folder/"verified.json")
    assert json.loads(json.dumps(b.module(folder).extract()))==src
    assert src["dispatch"]==src["seqZero"]=="OPEN" and not src["enabled"]
    a,n=[src["quests"][str(q)]for q in (69945,69946)]
    assert [(r["base"],r["level"],r["zone"],r["slot"],r["sceneHint"])for r in a["route"]]==[
        (1038969,8951431,962,None,1),(1038978,8951447,957,11,13)]
    assert a["route"][0]["callbacks"] is None and a["route"][1]["callbacks"]["IsAcceptEvent"]["pc"]==113
    assert (a["slot"],a["receiver"],a["receiverLevel"])==(42,1038992,8951510)
    assert [n["route"][0][k]for k in ("base","level","zone","slot")]==[1038992,8951510,963,None]
    assert [(r["quest"],r["stage"],r["scene"])for r in src["bindings"]]==[
        (69945,0,1),(69945,1,2),(69945,2,4),(69945,3,13),(69945,255,43),(69946,0,1)]
    assert [[(v["npc"],v["level"],v["slot"])for v in g["bound"]]for g in src["bindings"]]==[
        [],[],[],[(1038979+i,8951448+i,12+i)for i in range(6)],[(1039000,8951519,50)],
        [(1038993+i,8951511+i,i)for i in range(7)]]
    assert [v["created"]for v in src["bindings"]]==[[],[1036118,1036118,1036119,1026569,1026571,1032779,1036120,1015833,1035457],
        [],[1036118],[],[]]
    hall=src["hall"]
    assert [hall[k]for k in ("source","handler","arraySlot","warp","destination","zone")]==[
        2011936,854378,1,131403,8929915,987]
    assert [(r["zone"],r["instance"],r["type"])for r in hall["placements"]]==[(962,8929654,45),(987,8929915,40)]
    assert [(r["stage"],r["slot"],r["zone"])for r in src["areas"]["arrivals"]]==[(1,0,987),(2,2,957),(5,40,963)]
    assert src["areas"]["hallPosition"]==8951483 and src["areas"]["guard"]["transfer"]=="OPEN"
    assert [(v["scene"],v["cut"],v["background"])for v in src["movies"]]==[(4,2656,957),(41,2657,970)]
    duty=src["duty"]
    assert duty["area"]["listener"]["slot"]==40 and not duty["area"]["needsSeqZero"]
    assert [r["scene"]for r in duty["menu"]]==list(range(28,34))
    leg,=[r for r in b.module(HAND/"duty-physical-entry").inputs()[0]if r["quest"]==69945]
    assert leg["located"] and leg["obj"]==dict(zone=957,level=8951468,eobj=2012228,handler=854519,arraySlot=0,guide=1900789)
    assert leg["expected"]==dict(scene=13,method="LogMessageContentOpen",content=83,image=998)
    trace,=[r for r in b.objective_cases(b.module(HAND/"duty-service").bindings())if r["quest"]==69945]
    assert [trace[k]for k in ("stage","cfc","content","zone","listener","slot")]==[4,789,83,970,25,40]
    assert trace["todo"]==33 and trace["texts"]==duty["objectiveTexts"]==list(range(30200,30206))
    assert trace["candidate"]==[duty["candidate"]["nameId"],duty["candidate"]["baseId"]]==[10719,13291]
    reward,=[r for r in read(HAND/"duty-reward-quality/verified.json")["rows"]if r["id"]==69945]
    assert (reward["gil"],reward["exp"])==(3000,400) and not reward["items"] and src["reward"]["scene"]==43
    assert [(r["item"],r["count"],r["hq"])for r in reward["optionalItems"]]==[
        (r["itemId"],r["count"],r["hq"])for r in src["reward"]["choices"]]==[
        (5765,2,False),(5766,2,False),(5770,2,False),(5825,1,False)]


def run():
    scope.BASE=scope.full.BASE=BASE
    prepare()
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    patch=walking.write_patch(HERE/"sky.patch","SkyJourney",(HERE/"SkyJourney.cs.in").read_text(encoding="utf8"))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for n in (69945,69946):
            assert book[n]["requirements"]["previous"]==[n-1] and book[n]["level"]==85 and not book[n]["enabled"]
        assert [(s["seq"],s["type"]) for s in book[69945]["steps"]]==[
            (0,"accept"),(1,"unresolved"),(2,"unresolved"),(3,"talk"),(4,"unresolved"),(5,"unresolved"),(255,"report")]
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert all(result[k]==4 for k in ("doors","halls","islands","paid","following","opened","wins","returns"))
    assert result["prizes"]==[5765,5766,5770,5825] and result["next"]==69946 and result["denied"]>=500
    record=dict(base=BASE,live=False,registered=False,synthetic=True,
                open=["eligibility","first-dispatch","hall-required","island-travel","guard-transfer","seq-zero","reward-wire-index","dawn-menu","candidate-placement","physical-only","director-verdict","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run()
