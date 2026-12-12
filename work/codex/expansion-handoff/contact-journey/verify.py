from pathlib import Path
import shutil
import sys
import json
HERE=Path(__file__).resolve().parent
HAND=HERE.parent
WORK=HAND.parent
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as batch
from verify import driver,scope,read
BASE="f19d362"
end=batch.module(HAND/"contact-sequel")


def prepare():
    old=end.cases()[0]
    sh=read(WORK/"shb-base/69313-receiver/verified.json")["intro"]
    dt=read(WORK/"dt-base/70481-receiver/verified.json")
    doors=batch.module(HAND/"duty-physical-entry").inputs()[0]
    objectives={v["cfc"]:v for v in batch.objective_cases(batch.module(HAND/"duty-service").bindings())}
    assert sh["openMessage"]==[12,32,75] and sh["scene11"]["cut"]==2323 and sh["scene33"]==[2324,2325,2326]
    assert dt["secondUnlock"]["cutscenes"]==[3375,3376,3377]
    lines=[]
    for r in old:
        q=r["quest"]
        legs=[d for d in doors if d["quest"]==q and d["located"]]
        assert [d["cfc"] for d in legs]==([737] if q==69313 else [825,995])
        for leg in legs:
            t=objectives[leg["cfc"]]
            leg.update(candidate=t["candidate"],texts=t["texts"],todo=t["todo"])
        assert legs[-1]["stage"]==r["stage"] and legs[0]["candidate"]
        actions=[]
        if q==69313:
            prior,lvl=sh["previous"],sh["minimum"]
            source=dict(npc=sh["issuer"],level=sh["level"],zone=sh["zone"],slot=None)
            actions.append(dict(stage=0,person=source,scene=1,movie=None,prompt=None,people=[]))
            for s in sh["steps"]:
                p=end.actor(dict(s,slot=s["listener"]))
                last=s["stage"]==2
                assert s["candidates"]==([11,12] if last else [2])
                actions.append(dict(stage=s["stage"],person=p,scene=s["candidates"][-1],movie=2323 if last else None,
                                    prompt=legs[0]["expected"] if last else None,people=[]))
        else:
            prior,lvl=70480,99
            for s in dt["steps"][:2]:
                guests=[end.actor(g) for g in dt["sceneBindings"][str(s["scene"])]]
                actions.append(dict(stage=s["stage"],person=end.actor(s),scene=s["scene"],movie=None,
                                    prompt=legs[0]["expected"] if s["stage"]==1 else None,people=guests))
            assert [p["slot"] for p in actions[0]["people"]]==[0,3,1,2]
            assert [p["slot"] for p in actions[1]["people"]]==[5,6,7,8,9]
        for a in actions:
            v=a["prompt"]
            open_cs="null" if not v else "new("+",".join(json.dumps(v[k]) for k in ("scene","method","content","image"))+")"
            if v: assert v["scene"]==a["scene"] and v["content"]==legs[0]["content"]
            lines.append('        [(%d,%d)]=new(%s,%d,%s,%s,%s),'%(q,a["stage"],end.cs(a["person"]),a["scene"],
                         json.dumps(a["movie"]),open_cs,end.crowd(a["people"])))
        r.update(actions=actions,prior=prior,levelRequired=lvl,legs=legs)
    return old,lines


def run():
    records,lines=prepare()
    scope.BASE=scope.full.BASE=BASE
    patch=driver.patch(HERE,"journey.patch","Journey.cs.in",lines)
    previous=read(HAND/"contact-sequel/verified.json")["patches"]
    stack=[WORK/p for p in previous]+[HAND/"duty-physical-entry/physical.patch",HAND/"duty-evidence/objective-win.patch",
        HAND/"duty-admission/admission.patch",HAND/"duty-paired-evidence/paired-objective.patch",
        HAND/"contact-complete/prologue.patch",patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        (tree/"contacts.json").write_text(json.dumps(records),encoding="utf8")
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/ChainFixture.cs")
        book={r["questId"]:r for r in read(tree/driver.BOOK/"complete.json")["quests"]}
        for r in records:
            q=book[r["quest"]]
            assert q["requirements"]["previous"]==[r["prior"]] and q["level"]==r["levelRequired"]
            for action in r["actions"]:
                step=q["steps"][action["stage"]]
                p=action["person"]
                assert [(s["enpcBaseId"],s["levelRow"],s["territoryId"]) for s in step["targetEnpc"]]==[(p["npc"],p["level"],p["zone"])]
    result=driver.replay(HERE,BASE,stack,setup,end.settle.extra())
    assert result["paid"]==result["next"]==7 and result["wins"]==result["returns"]==12 and result["objectives"]==7
    output=dict(base=BASE,synthetic=True,registered=False,live=False,patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(output,indent=1)+"\n",encoding="utf8",newline="\n")
    print({k:v for k,v in result.items() if k!="paths"})


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run()
