"""Check TC placement and scene evidence, then replay one conditional host route in isolation."""
from pathlib import Path
import json
import sys
import shutil
import subprocess

HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="2805125"


def prepare():
    intro=HERE.parent/"70445-intro"
    subprocess.run([sys.executable,"-B","-X","utf8","-c",
        'import json,verify; a=verify.collect(); assert json.loads(json.dumps(a))==verify.read(verify.HERE/"verified.json")'],
        cwd=intro,check=True)
    src=read(intro/"verified.json")
    assert src["base"]==BASE and [r["quest"] for r in src["accept"]]==[70445,70446]
    a,n=src["accept"]
    assert a["guard"]=="requires-confirmed-SEQ_0" and n["guard"]=="external-only" and src["seqZero"] is None
    assert [row["guard"] for row in src["stages"]]==["AL0-and-flag1-clear","host","host","AL0-and-flag1-clear"]
    assert [[r[k] for k in ("stage","actor","level","slot","scene")] for r in src["stages"]]==[
        [1,1047701,10321480,5,7],[2,1047623,10764814,11,13],[3,2013658,10321499,12,15],[4,1047707,10321500,13,16]]
    assert src["bound"]=={"1":[10321462,10321465,10321467,10321468,10321470],"7":list(range(10321482,10321487)),
                          "35":[10306323,10306324,10306325]}
    assert src["created"]=={"7":[1047302,1036997],"15":[1047302,1047302,1036997,1045158,1036118,1036119,1050363,1050362],
                            "18":[1047302,1036997,1045158,1036118,1036119,1047302]}
    m=src["mount"]
    assert m["candidate"]==[16,17,18] and m["mount"]==281 and m["paths"]==[10319984,10319985] and m["release"]==0
    assert m["hidden"]==[1047707,1051626] and m["marker"]==10804464 and src["geometry"]["sharedTail"]==3
    assert src["current"]["reward"]==2818429 and src["current"]["sideQuests"]==[70639,70650]
    assert src["arrival"]==dict(area=1185,slot=26,scene=31,movies=[3321],stage=6,pop=10306314)
    assert src["report"]["boundSlots"]==[30,31,32] and src["report"]["slot"]==29 and src["report"]["scene"]==35
    assert src["nextOffer"]==dict(warnings=[48,49],area=1185,actor=1046541,level=10312631,slot=None,stage=255)
    door,=[r for r in b.module(HAND/"duty-physical-entry").inputs()[0] if r["quest"]==70445]
    assert door["located"] and door["zero"] and door["obj"]==dict(zone=1189,level=10321547,eobj=2013659,handler=854746,arraySlot=0,guide=1900850)
    assert door["expected"]==dict(scene=18,method="LogMessageContentOpen",content=96,image=1251)
    assert [door[k] for k in ("stage","zone","cfc","slot","areaSlot","area","after")]==[5,1194,829,19,26,1185,255]
    trace,=[r for r in b.objective_cases(b.module(HAND/"duty-service").bindings()) if r["quest"]==70445]
    d=src["duty"]
    assert trace["texts"]==d["texts"]==list(range(38600,38606)) and trace["todo"]==d["todo"]==75
    assert trace["candidate"]==d["candidate"]==[12728,16839] and d["placedBoss"] is None
    reward,=[r for r in read(HAND/"duty-reward-quality/verified.json")["rows"] if r["id"]==70445]
    assert not reward["optionalItems"] and not reward["items"] and reward["gil"]==1343


def run():
    scope.BASE=scope.full.BASE=BASE
    prepare()
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    patch=walking.write_patch(HERE/"gold.patch","GoldJourney",(HERE/"GoldJourney.cs.in").read_text(encoding="utf8"))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[walking.HERE/"walk.patch",patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for n in (70445,70446):
            q=book[n]
            assert q["requirements"]["previous"]==[n-1] and q["level"]==95
            assert q["requirements"]["previousJoin"]=="all" and q["enabled"] is False
        q=book[70445]
        assert [(s["seq"],s["type"]) for s in q["steps"]]==[
            (0,"accept"),(1,"talk"),(2,"talk"),(3,"interact-eobj"),(4,"unresolved"),
            (5,"unresolved"),(6,"unresolved"),(255,"report")]
        a,=q["steps"][4]["targetEnpc"]
        assert a["enpcBaseId"]==1047707 and a["levelRow"]==10321500
        assert [(s["seq"],s["type"]) for s in book[70446]["steps"]]==[(0,"accept"),(255,"report")]
        r=q["rewards"]
        assert not r["items"] and not r["optionalItems"] and r["gil"]==1343 and r["expFactor"]==400
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and result["targets"]==6
    assert all(result[field]==1 for field in ("wins","returned","paid","following"))
    assert result["current"]==2818429 and result["gil"]==1343
    record=dict(base=BASE,live=False,registered=False,synthetic=True,
                open=["SEQ_0","host-stages-2-3","scene-dispatch","mount-routing","actual-flight","BNpcBase-placement",
                      "real-victory","arrival-31","reentry","70446-eligibility","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run()
