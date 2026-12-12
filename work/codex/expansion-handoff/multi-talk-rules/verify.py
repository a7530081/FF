"""Link the seven groups with no item or effect prerequisite to confirmed synthetic observations."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys

HERE=Path(__file__).resolve().parent
HAND=HERE.parent
WORK=HAND.parent
ROOT=WORK.parents[1]
FLAGS=HAND/"multi-talk-flags"
MOG=WORK/"hw-base/mog-dialogues"
sys.path.insert(0,str(FLAGS))
import driver
sys.path.insert(0,str(HAND/"stable-books"))
import replay as stable
BASE="d753f718c3c19b19064f407daf90fd679faa20d8"
READ=lambda path:json.loads(path.read_bytes())

# Candidate assignments. No source is claimed to be a server scene selector.
NAMES={
  67198:[(17,"LUCIA"),(19,"TATARU"),(21,"HILDA")],
  67248:[(2,"ROSTNSTHAL"),(3,"JOYE"),(4,"CELESTAUX"),(5,"BAURENDOUIN")],
  67698:[(20,"BEAUTY02162"),(22,"MAELIE"),(24,"ISHGARDIANPRIEST02162")],
  68064:[(14,"BURLYPRIVATE02638"),(15,"ALAMHIGAN02528"),(16,"STRAPPINGLAD02528")],
  68087:[(27,"KANESENNA"),(37,"MERLWYB"),(39,"AYMERIC")],
  68089:[(28,"ALPHINAUD"),(39,"MNAAGO"),(41,"RAUBAHN"),(43,"YUGIRI")],
  69928:[(3,"MARCELLINUS"),(4,"OCTAVIA")]
}


def facts():
    # Defer loading project.py until the isolated catalog has been composed.
    sys.path.insert(0,str(ROOT/"tools/story"))
    from luab_decode import parse,iter_protos,decode_ins
    people=READ(WORK/"hw-base/multi-talk-placements/verified.json")["targets"]
    evidence=READ(HAND/"multi-talk-evidence/verified.json")["results"]
    flags=READ(FLAGS/"evidence.json")["rows"]
    results={}
    for k,numbers in NAMES.items():
        old=evidence[str(k)]
        seq=old["seq"]
        doc=READ(ROOT/f"data/story/scenes/{k}.json")
        path=(ROOT.parent/"nj4h96"/doc["source"]["raw"]).resolve()
        assert (ROOT.parent/"nj4h96/raw/luac").resolve() in path.parents
        raw=path.read_bytes()
        assert sha256(raw).hexdigest()==old["digest"]
        functions=list(iter_protos(parse(raw)))
        actual=sorted([x for x in people if x["quest"]==k],key=lambda x:x["todo"])
        group=[]
        for (scene,tag),t in zip(numbers,actual,strict=True):
            f,=[x for x in flags if (x["quest"],x["seq"],x["npc"])==(k,seq,t["npc"])]
            assert f["counter"]==t["counter"] and f["effect"] is None and t["sequence"]==seq
            s,=[s for s in doc["scenes"] if s["scene"]==scene]
            target=[a["textKey"] for a in s["steps"] if a.get("actor")=="target" and a.get("textKey")]
            assert target and ("_"+tag+"_") in target[0]
            calls=[a["method"] for a in s["steps"]]
            assert not set(calls).intersection({"QuestReward","QuestAccepted","QuestCompleted","PlayCutScene",
                "YesNoQuestBattle","SetFreeWorkBitFlag","SyncWorkOperation","Menu","Trade"})
            assert not [a for a in s["steps"] if a["method"]=="return" and a["args"]]
            assert any(set(target)<=set(p.consts) and "Talk" in p.consts for p in functions)
            def linked(method):
                return [doc["defines"][a["args"][0]["define"]]["value"] for a in s["steps"] if a["method"]==method]
            bound=linked("BindCharacter")
            create=linked("CreateCharacter")
            alternates=[item["scene"] for item in doc["scenes"] if item!=s and any(
                 a.get("actor")=="target" and "_"+tag+"_" in a.get("textKey","") for a in item["steps"])]
            departure=any(m in calls for m in ("WalkOut","PathWalkOut"))
            if f["acceptChecksBit"]:
                assert departure
            else:
                assert scene+1 in alternates
                other=next(item for item in doc["scenes"] if item["scene"]==scene+1)
                assert len(target)>1 and sum(t0["method"]=="Talk" for t0 in other["steps"])==1
            assert ("GetEventItems" not in doc["hooks"])
            group.append(dict(npc=t["npc"],name=t["npcName"],territory=t["territory"],marker=t["marker"],
                      level=t["instance"],todo=t["todo"],counter=t["counter"],bit=f["bit"],speaker=tag,scene=scene,
                      excluded=alternates,departure=departure,canRetalk=not f["acceptChecksBit"],bound=bound,created=create))
        results[k]=dict(name=doc["name"],seq=seq,next=old["next"],people=group,clientDispatchVerified=False)
    return results


def build(results):
    lines=[]
    for k,v in results.items():
        lines.append(f'        [{k}] = new({v["seq"]},{v["next"]},[')
        for p in v["people"]:
            lines.append('            new(new(%d,%d,%d,%d,"%s"),%s,%s),'%(
                p["npc"],p["level"],p["territory"],p["scene"],p["counter"],p["bound"],p["created"]))
        lines.append("        ]),")
    return driver.patch(HERE,"talk.patch","CheckedConversation.cs.in",lines)


def prepare(tree,results):
    temp=tree/"scope"
    temp.mkdir()
    shutil.copyfile(stable.HERE/"stable.patch",tree/"stable.patch")
    stable.HERE=tree
    shared=stable.isolate(temp)
    full=shared.module("full",HAND/"full-named-catalog/verify.py")
    assert full.common is shared
    full.BASE=BASE
    dst=tree/"whole"
    dst.mkdir()
    book,_,_,report=full.compose(dst)
    assert report["sha256"]==READ(HAND/"multi-talk-audit/verified.json")["fullDigest"]
    complete=READ(book/"catalog.json")
    original={q["questId"]:q for q in complete["quests"] if q["questId"] in NAMES}
    assert len(original)==len(NAMES)
    assert all(q.get("enabled",False) is False for q in original.values())
    assert len({k for k in original if any(x["questId"]==k for x in READ(tree/driver.BOOK/"playable.json")["quests"])})==0
    shared.write(tree/"groups.json",results)
    shared.write(tree/driver.BOOK/"before.json",dict(registered=False,quests=list(original.values())))
    overlay=shared.module("propose",tree/"tools/quest-proposals/group_counters.py")
    assert overlay.project(complete,results) is complete
    new=overlay.project(complete,results,enabled=True)
    assert new==overlay.project(new,results,enabled=True)
    updated={q["questId"]:q for q in new["quests"] if q["questId"] in NAMES}
    assert all(a==b for a,b in zip(complete["quests"],new["quests"],strict=True) if a["questId"] not in NAMES)
    assert READ(book/"catalog.json")==complete
    shared.write(tree/driver.BOOK/"updated.json",dict(registered=False,quests=list(updated.values())))
    levels=shared.rows("Level",["Type","Object","Territory"],{n for v in results.values() for p in v["people"] for n in p["bound"]})
    assert {k:v["Object"] for k,v in levels.items()}=={6870672:1021708,7031300:1020389,6870738:1021727,6925951:1022727}
    assert all(v["Territory"]==621 and v["Type"]==8 for v in levels.values())
    assert [p["created"] for v in results.values() for p in v["people"] if p["created"]]==[[1015848,1015858,1015848]]
    assert len(shared.rows("ENpcResident",["Singular"],{1015848,1015858}))==2
    jobs=shared.rows("ClassJob",["Abbreviation"],set(range(1,43)))
    cats=shared.rows("ClassJobCategory",[j["Abbreviation"] for j in jobs.values()],{96,142})
    allow={c:{i for i,j in jobs.items() if x[j["Abbreviation"]]} for c,x in cats.items()}
    assert allow=={96:{31},142:set(range(1,8))|set(range(19,36))|set(range(37,43))}
    for k,q in original.items():
        raw=READ(ROOT/f"data/story/quests/quests/{k}.json")
        assert raw["requirements"]["classJobCategory"]["id"]==(96 if k==67248 else 142)
    fixture=(WORK/"hw-base/two-step-scenes/Fixture.cs").read_text(encoding="utf8")
    assert fixture.count("Level=60")==1
    (tree/"src/Reimagined.Runs/Fixture.cs").write_text(fixture.replace("Level=60","Level=90"),encoding="utf8")


if __name__=="__main__":
    groups=facts()
    patch=build(groups)
    files=[MOG/"independent.patch",FLAGS/"flags.patch",HERE/"counters.patch",patch]
    extra=["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",
           driver.BOOK/"quest-exp.json",driver.BOOK/"playable.json"]
    result=driver.replay(HERE,BASE,files,lambda tree:prepare(tree,groups),extra)
    output=dict(base=BASE,registered=False,live=False,groups=groups,replay=result)
    (HERE/"verified.json").write_text(json.dumps(output,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
    print(result)
