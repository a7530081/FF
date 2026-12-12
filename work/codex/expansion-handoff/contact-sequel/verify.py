"""Correlate a second, host-confirmed event with two committed receipts and the final independent offer."""
from pathlib import Path
from difflib import unified_diff
import json
import sys
HERE=Path(__file__).resolve().parent
HAND=HERE.parent
WORK=HAND.parent
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as batch
from verify import driver,scope,read
BASE="ce2adf1"
settle=batch.module(HAND/"contact-settlement")
quality=batch.module(HAND/"duty-reward-quality")


def actor(v):
    return dict(npc=v["npc"],level=v["level"],zone=v.get("area",v.get("zone")),slot=v["slot"])


def cs(v):
    return "new("+",".join(map(json.dumps,v.values()))+")"


def crowd(values):
    return "["+",".join(map(cs,values))+"]"


def cases():
    first=read(WORK/"shb-base/69313-receiver/verified.json")
    second=read(WORK/"dt-base/70481-receiver/verified.json")
    ledger={r["quest"]:r for r in batch.module(HAND/"duty-talk-service").build()[0]}
    quotes={r["id"]:r for r in read(HAND/"quest-reward-quality-audit/verified.json")["rows"]}
    ids={69313,70481}
    fields={"ItemRewardType","ExpFactor","GilReward","OtherReward"}
    for j in range(5):
        fields.update(f"{k}[{j}]" for k in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward"))
    tc=batch.module(HAND/"duty-stage-links").u.native("Quest",ids,fields)
    assert first["cutscene"]["cutscene"]==2385 and first["cutscene"]["fieldGuard"]==1033852
    assert first["next"]["choices"]==[51,52] and first["finish"]["completePC"]==53
    assert second["inspect"]["mainCandidate"]==45 and second["finish"]["successPC"]==61
    assert second["inspect"]["promptScenes"]==[42,44] and second["inspect"]["createdActor"]==1051089
    assert first["definitionHash"]==quotes[69313]["definitionHash"]
    assert second["source"]["definitionSha256"]==quotes[70481]["definitionHash"]
    cases=[]
    plans=[]
    rules=[]
    for doc in (first,second):
        q=doc["quest"]
        late=q==70481
        stages=doc["steps" if late else "stages"]
        one,two,report=stages[-3:]
        old=ledger[q]
        scene="scene" if late else "candidate"
        assert (old["after"],old["npc"],old["scene"],old["following"])==(one["stage"],one["npc"],one[scene],two["stage"])
        assert report["stage"]==255 and report[scene]==doc["finish"]["scene"]
        movie=None if late else doc["cutscene"]["cutscene"]
        created=doc["inspect"]["createdActor"] if late else None
        guests=list(map(actor,doc["sceneBindings"]["45"])) if late else []
        end=list(map(actor,doc["sceneBindings"]["56"])) if late else []
        following=doc["nextQuest" if late else "next"]
        follow=[actor(g) for g in following["bindings"]] if late else []
        if late:
            assert [g["slot"] for g in guests]==[52,49,50,44,45,46,51,47,48]
            assert [g["npc"] for g in end]==[g["npc"] for g in reversed(follow)]==[1048161,1048159]
            assert following["localActor"]==1047302 and [g["slot"] for g in follow]==[0,2]
        target=actor(two)
        receiver=actor(report)
        assert (following["actor"],following["level"],following["previous"],following["quest"])==(
            receiver["npc"],receiver["level"],q,q+1)
        assert following.get("zone",following.get("area"))==receiver["zone"]
        r=tc[q]
        assert r["OtherReward"]==0 and r["ItemRewardType"]==1 and not quotes[q]["items"]
        opts=quotes[q]["optionalItems"]
        assert len(opts)==(5 if late else 0)
        plan=dict(id=q,gil=r["GilReward"],exp=r["ExpFactor"],items=[],optionalItems=[])
        assert (plan["gil"],plan["exp"])==((8711,400) if late else (5353,20))
        for i in range(5):
            n=r[f"OptionalItemReward[{i}]"]
            if not late:
                assert not n
                continue
            a=opts[i]
            assert a["item"]==n and a["slot"]==i and a["count"]==r[f"OptionalItemCountReward[{i}]"]==2
            assert r[f"OptionalItemIsHQReward[{i}]"] is a["hq"] is False and a["stain"]==0
            plan["optionalItems"].append(dict(item=n,count=2,hq=False))
        plans.append(plan)
        values=[str(two["stage"]),cs(target),str(two[scene]),json.dumps(movie),json.dumps(created),crowd(guests),
                cs(receiver),str(report[scene]),crowd(end),str(len(opts)),str(q+1),crowd(follow)]
        rules.append(f'        [{q}]=new('+','.join(values)+'),')
        cases.append(dict(**old,second=target,secondScene=two[scene],movie=movie,created=created,cast=guests,
                     end=receiver,endScene=report[scene],endCast=end,nextCast=follow,options=plan["optionalItems"],gil=plan["gil"]))
    return cases,rules,plans


def addition(plans):
    # Two new allow-list entries. They are reachable only via the new report proof.
    before=[s[1:] for s in (HAND/"duty-reward-quality/quality.patch").read_text(encoding="utf8").splitlines()[5:]]
    at=next(i for i,s in enumerate(before) if "[70284]=" in s)
    after=before[:at]+quality.render(plans)+before[at:]
    path="src/Reimagined.Runs/QualityDuty.cs"
    lines=[f"diff --git a/{path} b/{path}",*unified_diff(before,after,"a/"+path,"b/"+path,n=3,lineterm="")]
    file=HERE/"awards.patch"
    body="\n".join(lines)+"\n"
    if file.exists():assert file.read_text(encoding="utf8")==body
    else:file.write_text(body,encoding="utf8",newline="\n")
    return file


def main():
    records,rules,plans=cases()
    scope.BASE=scope.full.BASE=BASE
    patch=driver.patch(HERE,"later.patch","SecondContact.cs.in",rules)
    stack=settle.stack()+[addition(plans),patch]
    result=driver.replay(HERE,BASE,stack,lambda tree:settle.data(tree,records),settle.extra())
    assert result["paid"]==result["next"]==7 and len(result["paths"])==7
    proof=dict(base=BASE,live=False,synthetic=True,registered=False,
               patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(proof,indent=1)+"\n",encoding="utf8",newline="\n")
    print({k:v for k,v in result.items() if k!="paths"})


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    main()
