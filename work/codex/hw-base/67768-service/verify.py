"""Test three independent menu choices with the real quest and inventory rules."""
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
BASE="a0f53fc"


def prepare():
    src=read(HERE.parent/"67768-intro/verified.json")
    assert src["first"]["binds"]==[6080649,6184373] and src["second"]["slot"]==5
    assert src["report"]["item"]["item"]==14101 and src["report"]["gil"]==4500
    assert "stage-2-acceptance" in src["open"] and "next-offer-acceptance" in src["open"]
    scenes={s["scene"]:s["steps"] for s in read(driver.ROOT/"data/story/scenes/67768.json")["scenes"]}
    assert [sum(t["kind"]=="spawn" for t in scenes[i]) for i in (1,3,7,14)]==[0,2,6,0]
    assert [sum(t["kind"]=="bind" for t in scenes[i]) for i in (1,3,7,14)]==[1,2,0,0]
    assert [i for t in scenes[13] if t["kind"]=="cutscene" for i in t["cutsceneIds"]]==[1141,1142,3003,1143]
    menu,=[t for t in scenes[14] if t["kind"]=="menu"]
    assert len(menu["args"])==4
    leg,=[r for r in b.module(HAND/"duty-physical-entry").inputs()[0] if r["quest"]==67768]
    assert leg["located"] and leg["obj"]["guide"]==1900644 and leg["expected"]["image"]==371
    reward,=[r for r in read(HAND/"duty-reward-quality/verified.json")["rows"] if r["id"]==67768]
    assert not reward["optionalItems"] and reward["items"]==[dict(item=14101,count=1,hq=False)]
    trace,=[r for r in b.objective_cases(b.module(HAND/"duty-service").bindings()) if r["quest"]==67768]
    assert not trace["texts"] and not trace["candidate"]


def run():
    scope.BASE=scope.full.BASE=BASE
    prepare()
    sys.path.insert(0,str(HERE.parent/"67153-service"))
    import walking
    patch=walking.write_patch(HERE/"star.patch","StarJourney",(HERE/"StarJourney.cs.in").read_text(encoding="utf8"))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[walking.HERE/"walk.patch",patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for n in (67768,67769):
            assert book[n]["requirements"]["previous"]==[n-1] and book[n]["level"]==60
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["paid"]==result["following"]==3
    record=dict(base=BASE,live=False,registered=False,synthetic=True,
                open=["stage-2-acceptance","next-offer-acceptance","placement","travel","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run()
