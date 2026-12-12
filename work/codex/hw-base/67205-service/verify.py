"""Isolated replay with positive host observations. Both missing permissions remain OPEN."""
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
BASE="2fbd0ce"


def prepare():
    one=read(HERE.parent/"67205-intro/verified.json")
    two=read(HERE.parent/"67205-route/verified.json")
    assert one["quests"]["67205"]["sha256"]==two["sha256"] and one["intro"]["stage2Gate"]=="OPEN"
    assert all(2 not in [s[1] for s in p] for p in two["paths"].values())
    assert one["actors"][:2]==[[67205,19,"LOC_ACTOR0",5912494,1012858],[67692,1,"LOC_ACTOR0",5912494,1012858]]
    points=one["intro"]["points"]
    assert points==two["points"] and len({p["level"] for p in points})==6
    audit=b.module(HAND/"quest-reward-quality-audit")
    lvl=audit.u.native("Level",{p["level"] for p in points},{"Object","Type","Territory"})
    for p in points:
        assert lvl[p["level"]]==dict(Type=9,Object=p["base"],Territory=402)
    fields={"IssuerStart","IssuerLocation","PreviousQuest[0]","ClassJobCategory0","ClassJobLevel[0]"}|{
        f"QuestListenerParams[{i}].{v}" for i in range(64) for v in ("Listener","ActorSpawnSeq")}
    native=audit.u.native("Quest",{67205,67692},fields)
    for n,prev in [(67205,67204),(67692,67205)]:
        t=native[n]
        assert t["PreviousQuest[0]"]==prev and t["ClassJobCategory0"]==142 and t["ClassJobLevel[0]"]==60
        assert (t["IssuerStart"],t["IssuerLocation"])==((1012848,5867844) if n==67205 else (1012857,5912493))
        def slots(a):
            return [(i,t[f"QuestListenerParams[{i}].ActorSpawnSeq"]) for i in range(64)
                    if t[f"QuestListenerParams[{i}].Listener"]==a]
        assert slots(1012858)==([(19,255)] if n==67205 else [])
        if n==67205:
            assert slots(1012850)==[(0,1),(8,2)]
            assert slots(1013604)==[(10,3),(12,4),(15,5),(17,6)]
            assert slots(1012857)==[(18,255)]
    scenes={s["scene"]:s["steps"] for s in read(driver.ROOT/"data/story/scenes/67205.json")["scenes"]}
    def projection(i):
        return [(s["kind"],s["cutsceneIds"][0] if s["kind"]=="cutscene" else s["args"][0])
                for s in scenes[i] if s["kind"] in ("cutscene","staff_roll")]
    assert projection(12)==[("cutscene",902),("cutscene",977)]
    assert projection(17)==[("cutscene",i) for i in [904,905,906,907,860,910]]+[("staff_roll",2)]+[
        ("cutscene",i) for i in [908,909,970]]
    physical=[r for r in b.module(HAND/"duty-physical-entry").inputs()[0] if r["quest"]==67205]
    assert [(r["stage"],r["obj"]["zone"],r["obj"]["guide"],r["expected"]["scene"]) for r in physical]==[
        (3,402,1900622,10),(5,402,1900627,13),(5,507,1900627,13)]
    assert all(r["located"] and not r["zero"] for r in physical)
    data=dict(points=points,legs=physical)
    lines=[f'        new({p["slot"]},{p["level"]},{p["base"]}),' for p in points]
    return data,lines


def run():
    scope.BASE=scope.full.BASE=BASE
    data,lines=prepare()
    patch=driver.patch(HERE,"finale.patch","Finale.cs.in",lines)
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[HAND/"duty-admission/admission.patch",patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        q=book[67205]
        assert [(s["seq"],s["type"]) for s in q["steps"]]==[(0,"accept"),(1,"unresolved"),(2,"talk")]+[
            (n,"unresolved") for n in range(3,7)]+[(255,"report")]
        assert q["steps"][1]["todos"][0]["qty"]==6 and book[67692]["requirements"]["previous"]==[67205]
        (tree/"finale.json").write_text(json.dumps(data),encoding="utf8")
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["returns"]==result["wins"]==4 and result["following"]==2 and result["payments"]==2
    record=dict(base=BASE,live=False,registered=False,synthetic=True,
                open=["offer-dispatch","field-counter","stage-2-acceptance","return-order","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run()
