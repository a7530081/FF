"""68856 to 68857. Verify native evidence and replay only host-confirmed observations."""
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
BASE="42028ab"


def prepare():
    folder=HERE.parent/"68856-intro"
    src=read(folder/"verified.json")
    assert json.loads(json.dumps(b.module(folder).extract()))==src
    assert src["dispatch"]==src["eligibility"]=="OPEN" and not src["enabled"]
    assert src["offerBranch"]=="no-sequence-zero"
    a,n=[src["quests"][str(q)] for q in (68856,68857)]
    assert (a["issuer"],a["start"],a["acceptedPC"])==(1027690,7817597,36)
    assert (a["slot"],a["receiver"],a["receiverLevel"],a["reward"]["scene"])==(6,1029583,7924194,8)
    assert all(not r["needsZero"] for r in a["finish"].values())
    assert [(r["stage"],r["base"],r["level"],r["slot"])for r in a["route"]]==[(1,2009840,7935423,0)]
    assert [n["issuer"],n["start"],n["acceptedPC"],n["issuerSlot"]]==[1029584,7924191,149,None]
    assert n["route"][0]["stage"]==0 and n["route"][0]["callbacks"]["IsAcceptEvent"]["pc"]==5
    assert [(v["slot"],v["npc"],v["level"]) for v in src["nextOffer"]["bind"] if v["scene"]==1]==[
        (3,1029583,7924194),(0,1029585,7924192),(1,1029586,7924202),(2,1029587,7924203)]
    gate=src["gate"]
    assert [gate[k] for k in ("scene","hidden","created","screen","content","exactAction")]==[3,2009840,1028110,751,20062,"OPEN"]
    assert gate["fieldCurrent"]==[2010063,7936894,2818277] and gate["questCurrent"]==2818263
    assert [(r["scene"],r["cut"],r["background"])for r in src["cuts"]if r["quest"]==68856]==[(6,1997,845),(6,1998,816)]
    duty=src["duty"]
    assert duty["mode"]=="noTodo" and duty["required"]=="host-confirmed-result" and duty["physicalRouteRequired"]=="OPEN"
    assert duty["area"]["listener"]["slot"]==4 and not duty["area"]["needsSeqZero"]
    leg,=[r for r in b.module(HAND/"duty-physical-entry").inputs()[0]if r["quest"]==68856]
    assert leg["located"] and leg["obj"]==dict(zone=816,level=7935424,eobj=2009841,handler=854019,arraySlot=0,guide=1900751)
    assert leg["expected"]==dict(scene=3,method="LogMessageContentOpen",content=20062,image=751)
    assert leg["other"]==[dict(arraySlot=1,guide=1900752,content=20063)]
    trace,=[r for r in b.objective_cases(b.module(HAND/"duty-service").bindings())if r["quest"]==68856]
    assert [trace[k]for k in ("stage","cfc","content","zone","listener","slot")]==[2,657,20062,845,2,4]
    assert not trace["texts"] and not trace["candidate"]
    reward,=[r for r in read(HAND/"duty-reward-quality/verified.json")["rows"]if r["id"]==68856]
    assert (reward["gil"],reward["exp"])==(3290,400) and not reward["optionalItems"] and not reward["items"]


def run():
    scope.BASE=scope.full.BASE=BASE
    prepare()
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    patch=walking.write_patch(HERE/"feast.patch","FeastJourney",(HERE/"FeastJourney.cs.in").read_text(encoding="utf8"))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for n in (68856,68857):
            assert book[n]["requirements"]["previous"]==[n-1] and book[n]["level"]==73 and not book[n]["enabled"]
        assert [(s["seq"],s["type"]) for s in book[68856]["steps"]]==[
            (0,"accept"),(1,"interact-eobj"),(2,"unresolved"),(3,"unresolved"),(255,"report")]
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert all(result[k]==1 for k in ("paid","following","opened","wins","returns"))
    assert result["gil"]==3290 and result["next"]==68857 and result["denied"]>=100
    record=dict(base=BASE,live=False,registered=False,synthetic=True,
                open=["eligibility","first-dispatch","68857-seq-zero","action-id","physical-only","director-verdict","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run()
