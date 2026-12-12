"""69598 to 69599. Verify native evidence and replay only host-confirmed observations."""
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
BASE="e48f976"


def prepare():
    folder=HERE.parent/"69598-intro"
    src=read(folder/"verified.json")
    assert json.loads(json.dumps(b.module(folder).extract()))==src
    assert src["dispatch"]==src["seqZero"]=="OPEN" and not src["enabled"]
    a,n=[src["quests"][str(q)]for q in (69598,69599)]
    assert [(r["base"],r["level"],r["zone"],r["slot"],r["sceneHint"])for r in a["route"]]==[
        (1036352,8659261,402,None,1),(1036368,8667007,130,3,5),(1036374,8680512,130,9,11)]
    assert [v["callbacks"]["IsAcceptEvent"]["pc"]for v in a["route"]]==[5,47,101]
    assert (a["slot"],a["receiver"],a["receiverLevel"])==(25,1036376,8680516)
    assert [n["route"][0][k]for k in ("base","level","zone","slot")]==[1036376,8680516,130,None]
    assert [(r["quest"],r["stage"],r["scene"])for r in src["bindings"]]==[
        (69598,0,1),(69598,1,5),(69598,2,11),(69598,255,26),(69599,0,1)]
    assert [[(v["npc"],v["level"],v["slot"])for v in g["bound"]]for g in src["bindings"]]==[
        [(1036351,8659260,2)],
        [(1036371,8667010,4),(1036372,8667011,5),(1036369,8697979,6),(1036370,8697980,7),
         (1036373,8697981,8),(1001380,2469766,None),(1001381,2469767,None),(1011818,5675650,None)],
        [],[],[(1036375,8680515,0),(1036377,8680518,1),(1036378,8680520,2),
               (1036379,8680522,3),(1036380,8680528,4),(1036387,8680539,5)]]
    assert [v["created"]for v in src["bindings"]]==[[1022448],[1022448,1022448,1003873],[],[],[1022448,1022448,1003873]]
    assert [v["cut"]for v in src["movies"]]==[2482,2483]
    duty=src["duty"]
    assert duty["area"]["listener"]["slot"]==24 and duty["area"]["needsSeqZero"]
    assert [r["scene"]for r in duty["menu"]]==list(range(18,24))
    leg,=[r for r in b.module(HAND/"duty-physical-entry").inputs()[0]if r["quest"]==69598]
    assert leg["located"] and leg["obj"]==dict(zone=130,level=8680737,eobj=2011521,handler=854316,arraySlot=0,guide=1900784)
    assert leg["expected"]==dict(scene=11,method="LogMessageContentOpen",content=77,image=974)
    trace,=[r for r in b.objective_cases(b.module(HAND/"duty-service").bindings())if r["quest"]==69598]
    assert [trace[k]for k in ("stage","cfc","content","zone","listener","slot")]==[3,777,77,938,16,24]
    assert trace["todo"]==28 and trace["texts"]==duty["objectiveTexts"]==list(range(25100,25106))
    assert trace["candidate"]==[duty["candidate"]["nameId"],duty["candidate"]["baseId"]]==[10077,12650]
    reward,=[r for r in read(HAND/"duty-reward-quality/verified.json")["rows"]if r["id"]==69598]
    assert (reward["gil"],reward["exp"])==(0,20) and not reward["items"] and src["reward"]["scene"]==26
    assert [(r["item"],r["count"],r["hq"])for r in reward["optionalItems"]]==[
        (r["itemId"],r["count"],r["hq"])for r in src["reward"]["choices"]]==[(i,1,False)for i in range(26728,26731)]


def run():
    scope.BASE=scope.full.BASE=BASE
    prepare()
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    patch=walking.write_patch(HERE/"paglthan.patch","PaglthanJourney",(HERE/"PaglthanJourney.cs.in").read_text(encoding="utf8"))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for n in (69598,69599):
            assert book[n]["requirements"]["previous"]==[n-1] and book[n]["level"]==80 and not book[n]["enabled"]
        assert [(s["seq"],s["type"]) for s in book[69598]["steps"]]==[
            (0,"accept"),(1,"talk"),(2,"talk"),(3,"unresolved"),(4,"unresolved"),(255,"report")]
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert all(result[k]==3 for k in ("paid","following","opened","wins","returns"))
    assert result["prizes"]==[26728,26729,26730] and result["next"]==69599 and result["denied"]>=300
    record=dict(base=BASE,live=False,registered=False,synthetic=True,
                open=["eligibility","first-dispatch","seq-zero","reward-wire-index","dawn-menu","candidate-placement","physical-only","director-verdict","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run()
