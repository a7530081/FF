"""Read only local TC and R10 data. Derive guarded alternatives for simple offer/report quests."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
HW=HERE.parent
sys.path.insert(0,str(HW/"relic-scene-route"))
import generate as first
core=first.core
native=first.prior.native
ROOT=core.ROOT
run=first.prior.run
SOURCE=HW/"optional-talk-route/sources.json"
MARKERS=("QuestOffer","QuestAccepted","QuestReward","QuestCompleted")
EXPECTED={67087,67286,67644,67739,67747,67761,67790,67796,67825,67876,67928}


def write(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")


def roles(doc,proof):
    path=(ROOT.parent/"nj4h96"/doc["source"]["raw"]).resolve()
    assert (ROOT.parent/"nj4h96/raw/luac").resolve() in path.parents
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==proof["rawSHA256"]
    funcs={p.path:p for p in native.iter_protos(native.parse(raw))}
    result={}
    for scene in doc["scenes"]:
        no=scene["scene"]
        f,=native.registered(funcs,scene["handler"])
        ops=list(map(native.decode_ins,f.code))
        calls={i:f.consts[c-256] for i,(op,a,b,c) in enumerate(ops) if op=="SELF" and c>=256}
        called=[kind for kind in calls.values() if kind in MARKERS]
        assert called==[m["method"] for m in scene["steps"] if m["method"] in MARKERS]
        if not called:
            continue
        result[no]={what:pc for pc,what in calls.items() if what in MARKERS}
        if called==["QuestReward","QuestCompleted"] and no==2 and proof["id"] in EXPECTED:
            r,c=[result[no][k] for k in called]
            assert [op[0] for op in ops[r+3:r+6]]==["CALL","TEST","JMP"]
            assert ops[r+3][1]==ops[r+4][1]==ops[r][1]
            assert r+6+ops[r+5][2]>c
            assert next(t for t in scene["steps"] if t["method"]=="QuestCompleted").get("condition","").startswith("ret#")
    return result


def assemble():
    proofs={int(i):v for i,v in core.read(SOURCE).items() if int(i)!=67748 and not v["nativeItemMethods"]}
    assert len(proofs)==26
    native_rows=core.rows("Quest",core.fields(),set(proofs))
    byjob=core.rows("ClassJob",["Abbreviation"],set(range(1,43)))
    categories=core.rows("ClassJobCategory",[j["Abbreviation"] for j in byjob.values()],{34,35,107})
    evidence={}
    stream=native.SCHEMA.parents[3]/"modules/quest_execution/data/quest_progress_execution.jsonl.gz"
    for line,ref in enumerate(native.records(stream),1):
        k=ref["quest_id"]
        if k in proofs:
            assert k not in evidence and ref["official_server_progression_verified"] is False
            evidence[k]=(line,ref)
    assert evidence.keys()==proofs.keys()
    outcomes={}
    candidates={}
    docs={}
    places={5927114,5787378}
    for k,pr in proofs.items():
        raw=core.read(ROOT/f"data/story/quests/quests/{k}.json")
        doc=core.read(ROOT/f"data/story/scenes/{k}.json")
        q=core.check_and_project(k,raw,native_rows[k])
        assert [s["seq"] for s in q["steps"]]==[0,255]
        calls=roles(doc,pr)
        line,ref=evidence[k]
        assert ref["callback_source_hashes"]==[pr["rawSHA256"]]
        row=outcomes[k]=dict(name=q["name"],script=pr["rawSHA256"],roles=calls,r10Line=line)
        if pr["steps"][-1][1]!="report":
            row["kind"]="object"
            continue
        if pr["playsCutScene"]:
            row["kind"]="cutscene"
            continue
        if not calls:
            row["kind"]="no-direct-roles"
            continue
        assert {n:list(c) for n,c in calls.items()}=={0:["QuestOffer"],1:["QuestAccepted"],2:["QuestReward","QuestCompleted"]},k
        assert not any(pr[x] for x in ("locks","startClass","grandCompany","acceptChecks","additionalClass","nativeQualificationCallback","classJobRequired"))
        assert pr["join"]=="all" and q["capabilities"]==["unverified-optional-quest"]
        route=[(s["sequence"],s["interaction"],c["actor_id"]) for s in ref["steps"] for c in s["remaining_consumers"]
               if c.get("consumer")=="accept_or_reward_scene_dispatch"]
        assert route==[(0,"AcceptQuest",q["issuer"]["enpcBaseId"]),(255,"CompleteQuest",q["receiver"]["enpcBaseId"])]
        todo,=raw["objectives"]["todos"]
        assert todo["completesSeq"]==255
        assert [l[0] for l in q["steps"][1]["listeners"] if l[1]==todo["index"]]==[q["receiver"]["enpcBaseId"]]
        for key,tag in (("issuer","issuer"),("target","receiver")):
            point=q[tag]
            if k==67286 and key=="target":
                place,=raw[key]["placementCandidates"]
                assert place["levelId"]==5787378 and todo["levels"]==[5927114]
                point.update(territoryId=place["territoryId"],levelRow=place["levelId"],position=place["position"],
                             evidence="single Level object plus layout marker; range is a separate row")
            else:
                place=raw[key]["placement"]
                if key=="target":
                    assert todo["levels"]==[point["levelRow"]]
            marker=place["sceneMarker"]
            assert marker["instanceId"]==point["levelRow"] and marker["kind"]=="eventNpcs" and marker["distanceToLevel"]<=0.001
            places.add(point["levelRow"])
        category=categories[q["requirements"]["categoryId"]]
        jobs=sorted(i for i,j in byjob.items() if category[j["Abbreviation"]])
        effect={n:v for n,v in q["additionalRewardFields"].items() if v}
        row.update(kind="effect" if effect else ("profession" if 19 not in jobs else "service"),jobs=jobs,
                   previous=pr["previous"],level=q["level"],issuer=q["issuer"],receiver=q["receiver"],
                   reward=q["rewards"],additional=effect,todo=todo["levels"])
        assert not q["rewards"]["optionalItems"]
        if row["kind"]=="effect":
            assert ("instanceContentUnlock" in effect) != ("otherReward" in effect)
        scenes={s["scene"]:s for s in doc["scenes"]}
        plans=[first.interaction(step,[scenes[n] for n in nums]) for step,nums in zip(q["steps"],((0,1),(2,)))]
        assert not any(sc["fadeOutWithoutFadeIn"] for it in plans for sc in it["scenes"])
        docs[k]=dict(schema=2,questId=k,nativeId=q["nativeId"],name=q["name"],interactions=plans)
        q.update(sceneSchema=2,trial={"order":"INFERRED","live":False})
        for st in q["steps"]:
            st["scenesBlocked"]="requires separate scene evidence"
        candidates[k]=q
    assert candidates.keys()==EXPECTED
    levels=core.rows("Level",["Territory","Type","Object","X","Y","Z","Radius"],places)
    for k,q in candidates.items():
        for key in ("issuer","receiver"):
            p=q[key]
            r=levels[p["levelRow"]]
            assert (r["Object"],r["Type"],r["Territory"])==(p["enpcBaseId"],8,p["territoryId"])
            assert [round(r[c],3) for c in "XYZ"]==p["position"]
    a,b=levels[5927114],levels[5787378]
    assert a["Type"]==51 and not a["Object"] and a["Territory"]==b["Territory"]==397
    assert sum((a[c]-b[c])**2 for c in "XYZ")<a["Radius"]**2
    return outcomes,candidates,docs


def package():
    groups,quests,docs=assemble()
    write(HERE/"cases.json",groups)
    contents={"candidates.json":dict(registered=False,quests=list(quests.values())),
              "checkpoints.json":{i:groups[i] for i in quests}}
    contents.update({f"scenes/{k}.json":v for k,v in docs.items()})
    files={name:json.dumps(v,ensure_ascii=False,separators=(",",":")) for name,v in contents.items()}
    files["route_guard.py"]=(HERE/"route_guard.py").read_text(encoding="utf8")
    patch=HERE/"scenes.patch"
    parts=[]
    for name,body in files.items():
        dest="tools/two-step-scenes/"+name
        lines=body.rstrip().splitlines()
        parts.extend([f"diff --git a/{dest} b/{dest}","new file mode 100644","--- /dev/null","+++ b/"+dest,
                      f"@@ -0,0 +1,{len(lines)} @@",*["+"+line for line in lines]])
    patch.write_text("\n".join(parts)+"\n",encoding="utf8",newline="\n")
    return patch,groups


if __name__=="__main__":
    print(Counter(r["kind"] for r in assemble()[0].values()))
