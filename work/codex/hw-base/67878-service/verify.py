"""Test a single TC quest through the next acceptance. No original client actions."""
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
BASE="0c723aa"


def prepare():
    src=read(HERE.parent/"67878-intro/verified.json")
    assert not src["live"] and not src["registered"] and src["r10DutyEnabled"] is False
    a,z=src["issuers"]
    assert [a["quest"],z["quest"]]==[67878,67879]
    assert [(x["level"],x["slot"]) for x in a["bound"]]==[(6432928,0),(6432927,1)]
    assert [(x["level"],x["slot"]) for x in z["bound"]]==[(6432932,0),(6432933,1),(9616932,None)]
    spawn=a["callbacks"]["created"]
    assert [(x["npc"],x["anchorLevel"],x["arrangement"],x["distance"],x["hidden"]) for x in spawn]==[
        (1017696,6432928,"BASE_BACK",5,True),(1017696,6432927,"BASE_RIGHT",0.4,True)]
    assert src["first"]["slot"]==2 and src["second"]["slot"]==4 and src["second"]["binds"]==[6432931]
    assert [src["listeners"][str(i)]["behavior"] for i in (2,4,15)]==[30025]*3
    assert src["returnEvent"]["playerOnly"] and not src["returnEvent"]["announceChecksArea"]
    assert src["report"]["item"]["item"]==16818 and src["report"]["gil"]==5000
    s={i:{v["scene"]:v["steps"] for v in read(driver.ROOT/f"data/story/scenes/{i}.json")["scenes"]}
       for i in [67878,67879]}
    placed=[x["args"] for x in s[67878][1] if x["kind"]=="spawn"]
    assert [(args[1]["result"],args[2]["define"],args[3]) for args in placed]==[
        (1,"ARRANGE_TYPE_BASE_BACK",5),(2,"ARRANGE_TYPE_BASE_RIGHT",0.4)]
    assert sum(t["kind"]=="bind" for t in s[67879][1])==3
    assert [i for t in s[67878][12] if t["kind"]=="cutscene" for i in t["cutsceneIds"]]==[1256]
    assert [t["kind"] for t in s[67878][16] if t["kind"].startswith("quest_")]==["quest_reward","quest_completed"]
    audit=b.module(HAND/"quest-reward-quality-audit")
    levels={6432926:1017721,6432928:1017720,6432927:1017722,6432930:1017723,6432932:1017725,
            6432931:1017724,6432933:1017726,9616932:1044904}
    tc=audit.u.native("Level",set(levels),{"Type","Object","Territory"})
    for key,obj in levels.items():
        assert tc[key]==dict(Type=8,Object=obj,Territory=433 if key<6432930 else 155)
    door,=[r for r in b.module(HAND/"duty-physical-entry").inputs()[0] if r["quest"]==67878]
    assert door["located"] and door["obj"]==dict(zone=155,level=6445302,eobj=2007427,handler=853314,arraySlot=0,guide=1900660)
    assert door["expected"]==dict(scene=6,method="LogMessageContentOpen",content=46,image=442)
    assert [door[k] for k in ("zone","cfc","slot","areaSlot","area","after")]==[1113,182,7,11,155,255]
    trace,=[r for r in b.objective_cases(b.module(HAND/"duty-service").bindings()) if r["quest"]==67878]
    assert not trace["texts"] and not trace["candidate"]
    reward,=[r for r in read(HAND/"duty-reward-quality/verified.json")["rows"] if r["id"]==67878]
    assert not reward["optionalItems"] and reward["items"]==[dict(item=16818,count=1,hq=False)] and reward["gil"]==5000


def run():
    scope.BASE=scope.full.BASE=BASE
    prepare()
    sys.path.insert(0,str(HERE.parent/"67153-service"))
    import walking
    patch=walking.write_patch(HERE/"valley.patch","ValleyJourney",(HERE/"ValleyJourney.cs.in").read_text(encoding="utf8"))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[walking.HERE/"walk.patch",patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for n in (67878,67879):
            assert book[n]["requirements"]["previous"]==[n-1] and book[n]["level"]==60
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["paid"]==1 and result["following"]==67879 and result["gil"]==5000 and result["item"]==16818
    record=dict(base=BASE,live=False,registered=False,synthetic=True,
                open=["SEQ_0","dispatch","live-placements","travel","dungeon-mechanics","victory"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run()
