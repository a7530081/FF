"""Replay all pairs of three-way conversations, both reward choices and two distinct duty runs."""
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
BASE="07d39d9"


def prepare():
    src=read(HERE.parent/"67780-intro/verified.json")
    assert src["horn"]["eobj"]==2006956 and src["horn"]["cut"]==1174
    assert src["returnArea"]["argumentFromQuest"]==66608 and src["menu"]["mergePC"]==675
    assert src["nextArea"]["slot"]==1 and src["nextArea"]["zone"]==569
    assert src["report"]["choices"]==[[13637,5],[13638,5]]
    scenes={n:{s["scene"]:s["steps"] for s in read(driver.ROOT/f"data/story/scenes/{n}.json")["scenes"]}
            for n in (67780,67781,67782)}
    for (n,i),clips in {(67780,5):[1174],(67780,17):[1175],(67780,20):[1176],
                        (67781,3):[1199,1177,1178,1200,1201],(67781,28):[1179,1180]}.items():
        assert [a for t in scenes[n][i] if t["kind"]=="cutscene" for a in t["cutsceneIds"]]==clips
    assert [sum(t["kind"]=="spawn" for t in scenes[67780][i]) for i in (3,19)]==[5,4]
    for n,scene in [(67780,21),(67781,50)]:
        assert [t["kind"] for t in scenes[n][scene] if t["kind"] in {"quest_reward","quest_completed"}]==[
            "quest_reward","quest_completed"]
    audit=b.module(HAND/"quest-reward-quality-audit")
    fields={"IssuerStart","IssuerLocation","PreviousQuest[0]","ClassJobCategory0","ClassJobLevel[0]"}|{
        f"QuestListenerParams[{i}].{v}" for i in range(64) for v in ("Listener","ActorSpawnSeq")}
    native=audit.u.native("Quest",{67780,67781,67782},fields)
    for n,actor,level in [(67780,1016819,6273681),(67781,1016813,6211082),(67782,1016589,6197371)]:
        t=native[n]
        assert t["PreviousQuest[0]"]==n-1 and t["ClassJobCategory0"]==142 and t["ClassJobLevel[0]"]==60
        assert (t["IssuerStart"],t["IssuerLocation"])==(actor,level)
        assert not [j for j in range(64) if t[f"QuestListenerParams[{j}].Listener"]==actor and
                    t[f"QuestListenerParams[{j}].ActorSpawnSeq"]==0]
        assert any(s["kind"]=="quest_accepted" for s in scenes[n][1])
    t=native[67781]
    for slot,stage,source in [(1,1,5020000),(2,1,1016813),(4,2,5010000),(26,3,5020000),(48,255,1016589)]:
        assert t[f"QuestListenerParams[{slot}].Listener"]==source and t[f"QuestListenerParams[{slot}].ActorSpawnSeq"]==stage
    legs=[r for r in b.module(HAND/"duty-physical-entry").inputs()[0] if r["quest"] in (67780,67781)]
    assert [(r["cfc"],r["zone"],r["obj"]["guide"],r["expected"]["scene"],r["area"]) for r in legs]==[
        (171,1112,1900653,11,400),(169,559,1900654,4,418)]
    assert all(r["located"] and r["zero"] for r in legs)
    traces=[r for r in b.objective_cases(b.module(HAND/"duty-service").bindings()) if r["quest"] in (67780,67781)]
    assert len(traces)==2 and all(not r["candidate"] and not r["texts"] for r in traces)


def run():
    scope.BASE=scope.full.BASE=BASE
    prepare()
    sys.path.insert(0,str(HERE.parent/"67153-service"))
    import walking
    patch=walking.write_patch(HERE/"dragon.patch","DragonChapters",(HERE/"DragonChapters.cs.in").read_text(encoding="utf8"))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[walking.HERE/"walk.patch",patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for n in range(67780,67783):
            assert book[n]["requirements"]["previous"]==[n-1] and book[n]["level"]==60
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["paid"]==result["wins"]==36 and result["following"]==18
    assert len({(v["talk"],v["cut"],v["pick"]) for v in result["choices"]})==18
    assert {v["job"] for v in result["choices"]}=={True,False}
    record=dict(base=BASE,live=False,registered=False,synthetic=True,
                open=["first-dispatch","voice-choice","travel","job-argument","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print({k:v for k,v in result.items() if k!="choices"})


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run()
