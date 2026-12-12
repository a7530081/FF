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
BASE="42028ab"


def prepare():
    intro=HERE.parent/"69305-intro"
    subprocess.run([sys.executable,"-B","-X","utf8","-c",
        'import json,verify; a=verify.collect(); assert json.loads(json.dumps(a))==verify.read(verify.HERE/"verified.json")'],
        cwd=intro,check=True)
    src=read(intro/"verified.json")
    assert src["base"]==BASE and [r["quest"] for r in src["accept"]]==[69305,69306]
    assert src["accept"][0]["bind"]==[8262663] and src["accept"][1]["bind"]==[8260754,8260755,8260756,8260758]
    assert src["opening"]==dict(scenes=[4,5],movie=2244,image=861,content=74)
    assert src["arrival"]==dict(area=918,slot=14,scene=17,movie=2245)
    assert src["reentry"]["area"]==814 and src["reentry"]["level"]==8260765
    assert src["exit"]==dict(obj=2010954,area=918,level=8270123,handler=854231,arraySlot=1,warp=131363,landing=8341503)
    assert src["report"]["created"]==[1026571,1026571,1026568,1026567,1026569,1026570,1027137]
    assert src["report"]["visibility"]==[[7,2,"VISIBLE_HIDE"],[28,3,"VISIBLE_HIDE"],[400,5,"VISIBLE_HIDE"],[524,5,"VISIBLE_SHOW"]]
    door,=[r for r in b.module(HAND/"duty-physical-entry").inputs()[0] if r["quest"]==69305]
    assert door["located"] and door["zero"] and door["obj"]==dict(zone=814,level=8260764,eobj=2010952,handler=854212,arraySlot=0,guide=1900760)
    assert door["expected"]==dict(scene=5,method="LogMessageContentOpen",content=74,image=861)
    assert [door[k] for k in ("stage","zone","cfc","slot","areaSlot","area","after")]==[2,898,714,7,14,918,255]
    trace,=[r for r in b.objective_cases(b.module(HAND/"duty-service").bindings()) if r["quest"]==69305]
    obj=src["duty"]["objective"]
    assert trace["texts"]==obj["texts"]==list(range(24100,24106)) and trace["todo"]==obj["todo"]==14
    assert trace["candidate"]==[obj["bnpcName"],obj["baseCandidate"]]==[9264,11519] and not obj["baseVerified"]
    reward,=[r for r in read(HAND/"duty-reward-quality/verified.json")["rows"] if r["id"]==69305]
    assert not reward["optionalItems"] and not reward["items"] and reward["gil"]==4000


def run():
    scope.BASE=scope.full.BASE=BASE
    prepare()
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    patch=walking.write_patch(HERE/"depths.patch","DepthsJourney",(HERE/"DepthsJourney.cs.in").read_text(encoding="utf8"))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[walking.HERE/"walk.patch",patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for n in (69305,69306):
            q=book[n]
            assert q["requirements"]["previous"]==[n-1] and q["level"]==80
            assert q["requirements"]["previousJoin"]=="all" and q["enabled"] is False
        q=book[69305]
        assert [(s["seq"],s["type"]) for s in q["steps"]]==[
            (0,"accept"),(1,"talk"),(2,"unresolved"),(3,"unresolved"),(255,"report")]
        a,=q["steps"][1]["targetEnpc"]
        assert a["enpcBaseId"]==1032539 and a["levelRow"]==8260753
        obj,=q["steps"][3]["targetEobj"]
        assert obj["eobjId"]==2010953 and obj["levelRow"] is None
        r=q["rewards"]
        assert not r["items"] and not r["optionalItems"] and r["gil"]==4000 and r["expFactor"]==20
        assert book[69306]["steps"][1]["seq"]==1 and book[69306]["steps"][1]["type"]=="unresolved"
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and result["targets"]==6
    assert all(result[field]==1 for field in ("wins","returned","paid","following"))
    record=dict(base=BASE,live=False,registered=False,synthetic=True,
                open=["scene-dispatch","actual-visibility","real-transfer","real-spawn","BNpcBase-placement",
                      "real-victory","arrival","reentry","next-819","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run()
