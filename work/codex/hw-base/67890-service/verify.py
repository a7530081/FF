"""Recheck the TC inputs and replay two distinct observed outcomes on isolated characters."""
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
BASE="37d6e2e"


def prepare():
    # Keep the native reader's import names local to its process. collect() does not write its own report.
    intro=HERE.parent/"67890-intro"
    subprocess.run([sys.executable,"-B","-X","utf8","-c",
        'import json,verify; a=verify.collect(); assert json.loads(json.dumps(a))==verify.read(verify.HERE/"verified.json")'],
        cwd=intro,check=True)
    src=read(intro/"verified.json")
    assert src["firstArea"]["zone"]==351 and src["firstArea"]["slot"]==1
    assert src["door"]["todo"]==6487638 and src["door"]["destinationLayout"]==4498659
    assert src["returnArea"]["zone"]==152 and src["returnArea"]["slot"]==24
    assert [(r["scene"],r["cut"]) for r in src["cuts"]]==[(19,1300),(19,1301),(27,1302),(27,1303),(27,1304)]
    assert src["cuts"][-1]["voiceMenu"]=="03500/Q4" and src["cuts"][-1]["requiredAnswer"]=="OPEN"
    assert [r["level"] for r in src["bind"]]==[6449999,6495212]
    assert [len(r["actors"]) for r in src["create"]]==[9,6,1,5,5]
    assert src["quests"]["67891"]["acceptedPC"]==39 and src["nextReport"]["slot"]==5
    assert [(r["actor"],r["slot"]) for r in src["stages"]]==[
        (1018020,None),(5020000,1),(1018022,2),(1018023,9),(1018024,16),(1018025,18),(1018026,26)]
    door,=[r for r in b.module(HAND/"duty-physical-entry").inputs()[0] if r["quest"]==67890]
    assert door["located"] and door["zero"] and door["obj"]["guide"]==1900675
    assert [door[f] for f in ("stage","slot","zone","cfc","content","area","areaSlot")]==[6,21,1114,219,48,152,24]
    assert door["expected"]==dict(scene=22,method="LogMessageContentOpen",content=48,image=470)
    case,=[r for r in b.objective_cases(b.module(HAND/"duty-service").bindings()) if r["quest"]==67890]
    assert not case["texts"] and case["candidate"] is None
    quality=read(HAND/"quest-reward-quality-audit/verified.json")["rows"]
    for n,tag,gil,item in [(67890,"report",5000,17635),(67891,"nextReport",848,17631)]:
        record=src[tag]
        assert (record["gil"],record["item"],record["qty"])==(gil,item,1)
        q,=[r for r in quality if r["id"]==n]
        line,=q["items"]
        assert not q["issues"] and not q["optionalItems"] and not line["hq"] and not line["canHq"]
        assert (line["item"],line["count"])==(item,1)


def run():
    scope.BASE=scope.full.BASE=BASE
    prepare()
    sys.path.insert(0,str(HERE.parent/"67153-service"))
    import walking
    patch=walking.write_patch(HERE/"wall.patch","WallJourney",(HERE/"WallJourney.cs.in").read_text(encoding="utf8"))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[walking.HERE/"walk.patch",patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for n,gil,item in [(67890,5000,17635),(67891,848,17631)]:
            q=book[n]
            assert q["requirements"]["previous"]==[n-1] and q["level"]==60
            middle=[(1,"unresolved"),*[(i,"talk") for i in range(2,6)],(6,"unresolved"),(7,"unresolved")] if n==67890 else []
            assert [(r["seq"],r["type"]) for r in q["steps"]]==[(0,"accept"),*middle,(255,"report")]
            r=q["rewards"]
            line,=r["items"]
            assert [r["gil"],r["expFactor"],line["itemId"],line["count"]]==[gil,20,item,1]
            assert not r["optionalItems"]
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["answers"]==[0,1] and result["checks"]>result["denied"]>0
    assert all(result[field]==2 for field in ("wins","returned","paid","following","secondPaid"))
    record=dict(base=BASE,live=False,registered=False,synthetic=True,
                open=["scene-dispatch","seq-zero","travel","player-arrival","victory","voice-branch","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    run()
