"""Replay four two-stage Stormblood quests with independent role, cast and award checks."""
from pathlib import Path
import sys
import json
import shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="0213a81"

def run():
    scope.BASE=scope.full.BASE=BASE
    short=b.module(HAND/"short-main")
    assert json.loads(json.dumps(short.verify()))==read(short.HERE/"verified.json")["rows"]
    ids=[67984,67990,67997,68044]
    table={r["id"]:r for r in short.verify()}
    plans=[]
    def emit(v):
        if isinstance(v,dict):return "new("+",".join(map(emit,v.values()))+")"
        return json.dumps(v,separators=(",",":")) if not isinstance(v,list) else "["+",".join(map(emit,v))+"]"
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(ids):
        row=table[n]
        assert t["ExpFactor"]==400 and t["PreviousQuestJoin"]==1 and k["requirements"]["previousJoin"]=="all"
        prior=sorted(row["prior"])
        assert prior==([67990,67996] if n==67997 else [n-1])
        def args(s,method):
            r=ops[f"OnScene{s:05d}"]
            return [tab[r[i+1][3]] for i,v in enumerate(r[:-1]) if v[0]=="SELF" and v[3]==method]
        assert ops["OnScene00000"][6 if n==68044 else 3][3]=="QuestOffer"
        assert row["calls"]["QuestAccepted"][0]==1
        end,pc=row["calls"]["QuestReward"]
        s,done=row["calls"]["QuestCompleted"]
        seq=ops[f"OnScene{end:05d}"]
        assert s==end and seq[pc+4][0]=="TEST" and seq[pc+5][0]=="JMP" and seq[pc+5][2]>done
        def actor(a,slot):
            return dict(Npc=a["base"],Level=a["level"],Area=a["area"],Slot=slot)
        def cast(scene,stage):
            points=args(scene,"BindCharacter")
            levels=short.u.native("Level",set(points)) if points else {}
            out=[]
            for level in points:
                p=levels[level]
                assert p["Type"]==8 and p["Territory"]==row["start" if not stage else "finish"]["area"]
                slot,=[i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==p["Object"] and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
                out.append(dict(Npc=p["Object"],Level=level,Area=p["Territory"],Slot=slot))
            return dict(Scene=scene,Bound=out,Created=args(scene,"CreateCharacter"),Movies=[])
        choices=[dict(Id=x["itemId"],Count=x["count"],Hq=x["hq"]) for x in k["rewards"]["optionalItems"]]
        assert [(x["Id"],x["Count"],x["Hq"]) for x in choices]==[tuple(t[f"OptionalItem{f}Reward[{i}]"] for f in ("","Count","IsHQ")) for i in range(5) if t[f"OptionalItemReward[{i}]"]]
        assert not k["rewards"]["items"] and not k["rewards"]["systemRewards"]
        zero=n in (67984,67990)
        ev=ops["IsAcceptEvent"]
        if zero:assert [ev[i][3] for i in (5,8,12,19)]==["SEQ_0","ACTOR0","GetQuestUI8AL","GetQuestBitFlag8"]
        else:assert all(v[3]!="SEQ_0" for v in ev)
        movie={67984:9,67990:-1,67997:2,68044:2}[n]
        films=[z[2] for z in row["cutsceneReads"]]
        assert all(z[0]==movie for z in row["cutsceneReads"])
        plans.append(dict(Id=n,Level=k["level"],Prior=prior,Gil=t["GilReward"],Zero=zero,Give=actor(row["start"],None),
            Receive=actor(row["finish"],row["slot"]),Start=cast(1,0),End=cast(end,255),Films=films,MovieScene=movie,Choices=choices))
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    rows=",\n        ".join(str(p["Id"])+"=>"+emit(p) for p in plans)+","
    patch=walking.write_patch(HERE/"accord.patch","AccordJourney",(HERE/"AccordJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for n in ids:
            assert not book[n]["enabled"]
            assert [(s["seq"],s["type"]) for s in book[n]["steps"]]==[(0,"accept"),(255,"report")]
        (tree/"accord.json").write_text(json.dumps(plans),encoding="utf8")
        shutil.copyfile(HERE/"BeforeAccord.cs.in",tree/"src/Reimagined.Runs/BeforeAccord.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["paid"]==45 and result["checks"]>result["denied"]>0 and result["missing"]==2
    assert sorted(result["pairs"])==[10*i+j for i in range(5) for j in range(4)]
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,
        open=["68043-dispatch","SEQ_0","eligibility","live-cast","zone-change","skip","live-credit"],
        patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run()
