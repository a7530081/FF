"""Static replacement for E27. No project code or original lane code is executed."""
import argparse
import hashlib
import json
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
LANES=ROOT/"work/e27/lanes"
LANE="gap-cap-4"
PIN="267b2d493cbfbf4d5e7b2391b8e383b7a4104616f4b9507ea034bb5a6197916c"
PREFIX="data/original-client/quests/e27-"
def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))

def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def unique(pairs):
    obj=dict(pairs)
    assert len(obj)==len(pairs)
    return obj

def source(lane):
    file,=(LANES/lane).glob("*.patch")
    text=file.read_text(encoding="utf-8")
    if lane==LANE:
        assert sha(text)==PIN,"changed upstream; review before regenerating"
    out={}
    for block in text.split("diff --git ")[1:]:
        lines=block.splitlines()
        path=lines[0].split(" b/")[-1]
        folder=PREFIX+lane+"/"
        if not path.startswith(folder) or not re.fullmatch(r"(?:[0-9]{5}|register|selection)\.json",path[len(folder):]):
            continue
        name=path[len(folder):]
        assert lines[0]==f"a/{path} b/{path}" and name not in out
        i=lines.index("--- /dev/null")
        body=lines[i+3:]
        if body[-1]==r"\ No newline at end of file":
            body.pop()
        assert lines[i+1:i+3]==["+++ b/"+path,f"@@ -0,0 +1,{len(body)} @@"]
        assert all(v.startswith("+") for v in body)
        out[name]=json.loads("\n".join(v[1:] for v in body),object_pairs_hook=unique)
    return out

def ids(docs):
    return sorted(int(k[:5]) for k in docs if k[0].isdecimal())

def core(d):
    return d.get("definition",d)

def differences(a,b):
    fields=("issuer","receiver","steps","requirements","gates","capabilities","rewards","questBattles","instances")
    assert all(a[k]==b[k] for k in ("questId","nativeId","name"))
    return [k for k in fields if a.get(k)!=b.get(k)]

def validate():
    docs=source(LANE)
    reg=docs["register.json"]
    assert reg["lane"]==LANE and sorted(r["questId"] for r in reg["quests"])==ids(docs)
    v2={v["id"]:v for v in read(LANES/"arr-quest-status-v2.json")["quests"]}
    status=read(ROOT/"work/codex/arr-base/quest-status.json")
    base=ROOT/"data/original-client/quests/definitions-e25d.json"
    records={q["questId"]:q for q in read(base)["quests"]}
    served={q["questId"] for q in read(base.parent/"playable.json")["quests"]}
    checks={}
    for qid in ids(docs):
        row=docs[f"{qid}.json"]
        q=core(row)
        assert row["questId"]==q["questId"]==qid and row["name"]==v2[qid]["name"]
        s=read(ROOT/f"data/story/scenes/{qid}.json")
        assert s["questId"]==qid and s["nativeId"]==q["nativeId"]
        heads=[it["headScene"] for step in q["steps"] for it in step["interactions"]]
        assert set(heads)<={v["scene"] for v in s["scenes"]},qid
        checks[qid]=dict(baseDiff=differences(records[qid],q),sceneHeads=len(heads),
                         v2State=v2[qid]["state"],v2Lane=v2[qid]["definitionLane"])
    selected,extra=decide(docs,reg,status,records,v2,served,checks,base)
    files={f"{i}.json":docs[f"{i}.json"] for i in selected}
    reg["quests"]=[v for v in reg["quests"] if v["questId"] in selected]
    assert sorted(q["questId"] for q in reg["quests"])==selected
    assert all(q["file"]==str(q["questId"])+".json" and q["file"] in files for q in reg["quests"])
    reg.update(enabled=False,registered=False,live=False)
    files["register.json"]=reg
    return files,dict(lane=LANE,sourceSha256LF=PIN,reviewPresent=(LANES/LANE/"REVIEW.md").exists(),
                      selected=selected,comparison=checks,staticOnly=True,registered=False,live=False,**extra)

def decide(docs,reg,status,records,v2,served,checks,base):
    group=sorted(q["id"] for q in status if q["status"]=="OPEN" and
                 re.search("等待前端能力|能力清單缺|event enem|quest battle|emote|hand|wait|capab",q["reason"],re.I))
    assert len(group)==reg["groupSize"]==164 and group==reg["groupIdsSorted"]
    assert len(reg["covered"])==16 and len(ids(docs))==25
    assert group[3::4]==reg["sliceIds"]==sorted(ids(docs)+[x["questId"] for x in reg["covered"]])
    assert sorted(x["id"] for x in docs["selection.json"]["authored"])==ids(docs)
    raw=base.read_text(encoding="utf-8")
    assert reg["definitionsSha256"] in {sha(raw),sha(raw.replace("\n","\r\n"))}
    assert reg["mergeableNow"]==[] and set(ids(docs))&served=={65660}
    overrides={"gap-data-3":[65589,70127],"gap-data-5":[65682],"gap-data-6":[65798,65993,69398],
               "gap-cap-1":[65879,65915,65954,66055,66895],"gap-cap-2":[65620,65899,66274],
               "gap-cap-3":[66346],"gap-order-3":[67255]}
    skip={65660:"playable.json"}
    for owner,expected in overrides.items():
        peer=source(owner)
        assert sorted(set(ids(peer))&set(ids(docs)))==expected,owner
        for k in expected:
            assert k not in skip
            skip[k]=owner
            q=docs[f"{k}.json"]
            other=core(peer[f"{k}.json"])
            checks[k]["preferred"]=owner
            checks[k]["peerDiff"]=differences(q,other)
            checks[k]["extraTokensForReview"]=sorted(set(q["capabilities"])-set(other["capabilities"]))
            assert checks[k]["v2Lane"] in ({owner,LANE} if k==65682 else {owner})
    assert v2[65660]["state"]=="playable-untested"
    assert '+++ b/'+PREFIX+'gap-data-5/scenes/65682.json' in next((LANES/"gap-data-5").glob("*.patch")).read_text(encoding="utf8")
    selected=sorted(set(ids(docs))-skip.keys())
    assert selected==[65749,65769,66154,66322,66422,66477,66540,69419]
    for entry in reg["quests"]:
        k=entry["questId"]
        q=docs[f"{k}.json"]
        assert q["status"]=="closed" and q["registrable"] is False and entry["mergeable"] is False
        assert q["capabilities"]==entry["requiredCapabilities"] and q["missingCapabilities"]==entry["missingCapabilities"]
        assert set(q["capabilities"])>=set(records[k]["capabilities"])
        assert all(q[a]==v for a,v in records[k].items() if a!="capabilities")
        if k not in skip:
            assert checks[k]["v2Lane"]==LANE and q["missingCapabilities"]
            assert set(q["missingCapabilities"])==set(v2[k]["closedTokens"]),k
    reg["deferredTo"]={str(k):skip[k] for k in sorted(skip)}
    reg["status"]="Closed data only. Original slice retained as provenance. Only quests listed in quests have definitions here."
    return selected,dict(originalDefinitions=25,groupSize=164,excluded=skip,
        v2Override=[k for k,owner in skip.items() if owner!='playable.json' and checks[k]['v2Lane']!=owner],open=["full-review","registration","capabilities","live"])

def collect():
    files,report=validate()
    sections=[]
    for name,row in files.items():
        path=PREFIX+LANE+"/"+name
        body=json.dumps(row,ensure_ascii=False,indent=1,allow_nan=False)
        assert not re.search(r'(?i)[a-z]:[\\/]|\\\\\\\\|"(?:/|~\/|\.\./)',body)
        lines=body.split("\n")
        sections.extend([f"diff --git a/{path} b/{path}","new file mode 100644","--- /dev/null",
                         "+++ b/"+path,f"@@ -0,0 +1,{len(lines)} @@"])
        sections.extend("+"+line for line in lines)
    patch="\n".join(sections)+"\n"
    report["replacementSha256LF"]=sha(patch)
    return {"replacement.patch":patch,"SHA256SUMS":sha(patch)+"  replacement.patch\n",
            "verified.json":json.dumps(report,ensure_ascii=False,indent=1)+"\n"}

def offline():
    # The working v2 file is ignored, and the source lanes can change independently.
    # Bind the reviewed snapshot and replacement, without importing those files.
    snapshot=(HERE/"verified.json").read_text(encoding="utf8")
    assert sha(snapshot)=="1f549cd7fd5743daf77d8f577aba66c857da4965d863e8f93b47680c415eb27b", "snapshot changed; review and repin"
    record=json.loads(snapshot)
    text=(HERE/"replacement.patch").read_text(encoding="utf8")
    digest=sha(text)
    assert digest==record["replacementSha256LF"]
    assert (HERE/"SHA256SUMS").read_text(encoding="utf8")==digest+"  replacement.patch\n"
    assert record["sourceSha256LF"]==PIN and record["lane"]==LANE
    assert not re.search(r'(?i)[a-z]:[\\/]|\\\\\\\\|"(?:/|~\/|\.\./)',text)
    out={}
    for block in text.split("diff --git ")[1:]:
        lines=block.splitlines()
        path=lines[0].split(" b/")[-1]
        name=path.split("/")[-1]
        assert path==PREFIX+LANE+"/"+name and name not in out
        assert lines[:5]==[f"a/{path} b/{path}","new file mode 100644","--- /dev/null","+++ b/"+path,
                          f"@@ -0,0 +1,{len(lines)-5} @@"]
        assert all(l.startswith("+") for l in lines[5:])
        out[name]=json.loads("\n".join(l[1:] for l in lines[5:]),object_pairs_hook=unique)
    selected=record["selected"]
    assert len(selected)==len(set(selected))==8
    assert set(out)=={"register.json"}|{str(k)+".json" for k in selected}
    reg=out["register.json"]
    assert reg["lane"]==LANE and all(reg[x] is False for x in ("enabled","registered","live"))
    assert sorted(r["questId"] for r in reg["quests"])==selected
    sourceDir=ROOT/"data/original-client/quests"
    base={r["questId"]:r for r in read(sourceDir/"definitions-e25d.json")["quests"]}
    assert not set(selected)&{r["questId"] for r in read(sourceDir/"playable.json")["quests"]}
    for entry in reg["quests"]:
        k=entry["questId"]
        assert entry["file"]==f"{k}.json"
        row=out[entry["file"]]
        q=core(row)
        assert q["questId"]==k and q["name"]==entry["name"]==base[k]["name"]
        assert q["nativeId"]==base[k]["nativeId"]
        assert all(q[a]==v for a,v in base[k].items() if a not in ("capabilities","steps","gates"))
        assert set(base[k]["capabilities"])<=set(q["capabilities"])
        if LANE=="gap-data-6":
            assert row["closed"] is entry["closed"] is True
            assert entry["remainingGates"]==row["closedBecause"]["remainingGates"]==q["gates"] and q["gates"]
            assert entry["capabilities"]==row["closedBecause"]["capabilities"]==q["capabilities"]
            if k in (65798,65993,69398):assert "eobj-interact" in q["capabilities"]
        else:
            assert entry["mergeable"] is row["registrable"] is False and q["status"]=="closed"
            assert entry["requiredCapabilities"]==q["capabilities"] and entry["missingCapabilities"]==q["missingCapabilities"]
            assert q["steps"]==base[k]["steps"] and q["gates"]==base[k]["gates"]
    print(LANE,"snapshot and data-only patch verified",digest)

if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    parser=argparse.ArgumentParser()
    parser.add_argument("--write",action="store_true")
    parser.add_argument("--sources",action="store_true",help="also compare the original lane and local v2")
    args=parser.parse_args()
    if not args.write:
        offline()
        if not args.sources:raise SystemExit(0)
    outputs=collect()
    assert sha(outputs["verified.json"])=="1f549cd7fd5743daf77d8f577aba66c857da4965d863e8f93b47680c415eb27b", "new source state; review before repinning"
    for filename,text in outputs.items():
        p=HERE/filename
        if args.write:p.write_text(text,encoding="utf8",newline="\n")
        assert p.read_text(encoding="utf8")==text,filename
        print(LANE,filename,sha(text))
