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
BASE="ddeb09b"


def prepare():
    src=read(HERE.parent/"70782-intro/verified.json")
    assert src["dispatch"]=="OPEN" and not src["enabled"] and not src["live"]
    a,z=[src["quests"][str(n)] for n in (70782,70783)]
    for v,params in [(a,[70781,1052202,11040241,1186,None,3,1,72]),
                     (z,[70782,1052217,11041023,1254,None,3,1,117])]:
        assert [v[p] for p in ("previous","issuer","level","area","slot","offerPC","acceptScene","acceptPC")]==params
    d=a["duty"]
    r=a["report"]
    for src,slots,areas,actors in [
        (a,0,1186,[(1052198,11040229),(1052199,11040230),(1052200,11040232),(1052201,11040239),(1052203,11040243)]),
        (z,0,1254,[(1052213,11041018),(1052214,11041020),(1052215,11041021),(1052216,11041022),(1052218,11041024)]),
        (d["contact"],18,1191,[(1052208,11040805),(1052209,11040818),(1052210,11040822),(1052211,11040828),(1052212,11040830)]),
        (r,36,1254,[(1052214,11041020),(1052215,11041021),(1052216,11041022),(1052217,11041023),(1052218,11041024)])]:
        assert [(v["npc"],v["level"],v["slot"],v["area"]) for v in src["bindings"]]==[
            (npc,level,i,areas) for i,(npc,level) in enumerate(actors,slots)]
    topics=a["topics"]
    assert topics["marker"]==11125603 and topics["qty"]==3 and topics["counter"]=="AL"
    assert topics["requiredOrder"]=="OPEN" and topics["repeatedScenes"]==[[8,21],[11,22]]
    assert [(v["npc"],v["level"],v["area"],v["slot"],v["sceneHint"],v["row"],v["flag"],
             v["item"],v["display"],v["obtained"]) for v in topics["actors"]]==[
        (1052204,11040491,1191,5,7,59,1,2003712,"BH","OPEN"),
        (1052205,11040563,1191,6,9,64,2,2003713,"BL","OPEN"),
        (1052206,11040623,1191,7,10,70,3,2003714,"CH","OPEN")]
    e=a["exchange"]
    assert [e[k] for k in ("npc","level","area","slot","scene","tradePC","mode","result","receipt")]==[
        1048161,10414091,1207,8,12,46,"event",1,"OPEN"]
    assert e["items"]==[dict(slot=j+1,item=2003712+j,count=1) for j in range(3)]
    assert [d["contact"][k] for k in ("npc","level","area","slot","sceneHint","hide","create")]==[
        1052207,11040793,1191,17,23,1052240,1047302]
    assert d["movies"]=={"14":3523,"38":3524}
    assert d["arrival"]==dict(stage=5,area=1254,range=11041072,slot=33,bitClear=1)
    assert d["reentryHint"]["required"]=="OPEN"
    assert [r[k] for k in ("npc","level","area","slot","gil","stain")]==[1052213,11041018,1254,35,3261,0]
    assert r["reward"]["scene"]==40 and all(v["needsZero"] for v in r["conditions"].values())
    tc=b.module(HAND/"quest-reward-quality-audit").u.native("Quest",{70782})[70782]
    assert tc["TodoParams[0].ToDoQty"]==3 and [tc[f"TodoParams[0].ToDoLocation[{j}]"] for j in range(3)]==[11125603]*3
    scenes={s["scene"]:s["steps"] for s in read(driver.ROOT/"data/story/scenes/70782.json")["scenes"]}
    for sc,video in [(14,3523),(38,3524)]:
        assert [i for t in scenes[sc] if t["kind"]=="cutscene" for i in t["cutsceneIds"]]==[video]
    assert all(sum(s["kind"]=="system_talk" for s in scenes[i])==1 for i in (7,9,10))
    assert [t["kind"] for t in scenes[40] if t["kind"].startswith("quest_")]==["quest_reward","quest_completed"]
    door,=[r for r in b.module(HAND/"duty-physical-entry").inputs()[0] if r["quest"]==70782]
    assert door["located"] and door["obj"]==dict(zone=1191,level=11107555,eobj=2014476,handler=854936,arraySlot=0,guide=1900859)
    assert door["expected"]==dict(scene=23,method="InstanceDungeonOpenDisplay",content=100,image=1358)
    assert [door[k] for k in ("zone","cfc","slot","areaSlot","area","after")]==[1242,1008,25,33,1254,255]
    trace,=[v for v in b.objective_cases(b.module(HAND/"duty-service").bindings()) if v["quest"]==70782]
    assert trace["texts"]==d["objectives"]==list(range(40900,40906)) and trace["todo"]==87
    assert trace["candidate"]==d["candidate"]==[13610,17996]
    reward,=[v for v in read(HAND/"duty-reward-quality/verified.json")["rows"] if v["id"]==70782]
    assert not reward["items"] and reward["gil"]==3261
    assert reward["optionalItems"]==[dict(item=item,count=1,hq=False) for item in (41757,41761,41768,41769)]
    assert reward["optionalItems"]==[dict(item=v["itemId"],count=v["count"],hq=v["hq"]) for v in r["optional"]]


def run():
    scope.BASE=scope.full.BASE=BASE
    prepare()
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    patch=walking.write_patch(HERE/"topics.patch","TopicJourney",(HERE/"TopicJourney.cs.in").read_text(encoding="utf8"))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[walking.HERE/"walk.patch",patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for n in (70782,70783):
            req=book[n]["requirements"]
            assert req["previous"]==[n-1] and req["previousJoin"]=="all" and book[n]["level"]==100
        steps=book[70782]["steps"]
        assert [(s["seq"],s["type"]) for s in steps]==[
            (0,"accept"),(1,"unresolved"),(2,"unresolved"),(3,"talk"),(4,"unresolved"),(5,"unresolved"),(255,"report")]
        assert [[t["enpcBaseId"] for t in s["targetEnpc"]] for s in steps[1:4]]==[
            [1052204,1052205,1052206],[1048161],[1052207]]
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/TopicTestOnly.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["paid"]==result["following"]==result["trades"]==result["wins"]==6 and result["grants"]==18
    assert sorted(result["orders"])==["012","021","102","120","201","210"]
    assert result["picks"]==[41757,41761,41768,41769,41757,41761]
    record=dict(base=BASE,live=False,registered=False,synthetic=True,
                open=["SEQ_0","dispatch","live-placements","grant-receipts","credit-order","trade-commit",
                      "trade-cutscene-order","travel","reentry","dungeon-mechanics","victory","skip"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run()
