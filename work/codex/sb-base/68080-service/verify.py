"""Verify candidate placements and replay all payout combinations on isolated synthetic characters."""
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
BASE="e9b4c57"


def prepare():
    intro=HERE.parent/"68080-intro"
    subprocess.run([sys.executable,"-B","-X","utf8","-c",
        'import json,verify; a=verify.collect(); assert json.loads(json.dumps(a))==verify.read(verify.HERE/"verified.json")'],
        cwd=intro,check=True)
    src=read(intro/"verified.json")
    assert [r["stage"] for r in src["stages"]]==[1,2,4]
    assert [r["firstStage"] for r in src["quests"]]==[1,255]
    assert [x["base"] for r in src["stages"] for x in r["members"]]==[7553,7554,8045,8033,8040,7568]
    assert [x["level"] for r in src["stages"] for x in r["members"]]==list(range(7021931,7021937))
    assert sum(bool(x["referencedElsewhere"]) for r in src["stages"] for x in r["members"])==5
    assert src["opening"]["created"]==[1011887,1011887,1019541,1021989]
    assert src["returnArea"]["movies"]==[1475,1476] and src["layout"]["enemyMatches"]==0
    leg,=[r for r in b.module(HAND/"duty-physical-entry").inputs()[0] if r["quest"]==68080]
    assert leg["located"] and leg["zero"] and leg["obj"]["guide"]==1900690
    assert [leg[f] for f in ("stage","slot","zone","cfc","content","area","areaSlot")]==[6,42,1145,242,55,620,45]
    assert leg["expected"]==dict(scene=48,method="LogMessageContentOpen",content=55,image=495)
    case,=[r for r in b.objective_cases(b.module(HAND/"duty-service").bindings()) if r["quest"]==68080]
    assert not case["texts"] and case["candidate"] is None
    quality=read(HAND/"quest-reward-quality-audit/verified.json")["rows"]
    for quest in src["quests"]:
        row,=[r for r in quality if r["id"]==quest["id"]]
        assert not row["issues"] and not row["items"]
        assert quest["report"]["choices"]==[[v["item"],v["count"],v["hq"]] for v in row["optionalItems"]]
        assert all(v["canHq"]==v["hq"] for v in row["optionalItems"])
    return src


def run():
    scope.BASE=scope.full.BASE=BASE
    src=prepare()
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    patch=walking.write_patch(HERE/"fort.patch","FortJourney",(HERE/"FortJourney.cs.in").read_text(encoding="utf8"))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[walking.HERE/"walk.patch",patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for n,row in zip((68080,68081),src["quests"],strict=True):
            q=book[n]
            assert q["requirements"]["previous"]==[n-1] and q["level"]==69
            middle=[(1,"unresolved"),(2,"unresolved"),(3,"talk"),(4,"unresolved"),
                    (5,"interact-eobj"),(6,"unresolved"),(7,"unresolved")] if n==68080 else []
            assert [(s["seq"],s["type"]) for s in q["steps"]]==[(0,"accept"),*middle,(255,"report")]
            r=q["rewards"]
            assert not r["items"] and r["gil"]==row["report"]["gil"] and r["expFactor"]==400
            assert [[v["itemId"],v["count"],v["hq"]] for v in r["optionalItems"]]==row["report"]["choices"]
        for stage in src["stages"]:
            step=book[68080]["steps"][stage["stage"]]
            todo,=step["todos"]
            obj,=step["targetEobj"]
            assert todo["qty"]==2 and todo["counter"] is None and not step["kills"]
            assert (obj["eobjId"],obj["levelRow"])==(stage["obj"],stage["level"])
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and result["groups"]==60
    assert all(result[field]==20 for field in ("wins","returned","paid","following","secondPaid"))
    assert (result["hq"],result["secondHq"])==(16,15)
    assert {(r["pick"],r["final"]) for r in result["paths"]}=={(i,j) for i in range(5) for j in range(4)}
    assert {r["order"] for r in result["paths"]}==set(range(8))
    record=dict(base=BASE,live=False,registered=False,synthetic=True,
                open=["scene-dispatch","seq-zero","travel","actual-spawn","ownership","death-credit",
                      "counter-reset","victory","player-return","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print({k:v for k,v in result.items() if k!="paths"})


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run()
