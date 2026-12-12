"""Static replacement for E27. No project code or original lane code is executed."""
import argparse
import hashlib
import json
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
LANES=ROOT/"work/e27/lanes"
LANE="gap-data-6"
PIN="9cd2759d7ca35621109d07daa824e236c532d8e6db6e09cbdf0aa552e2f411f1"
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
    other=source("gap-data-4")
    cap=source("gap-cap-4")
    unlock=source("gap-unlock-1")
    group=sorted(q["id"] for q in status if q["status"]!="等實機" and
                 re.search("no scene mapping|no BNpcName|spawn group|not placed|placement",q["reason"],re.I))
    assert len(group)==reg["selection"]["groupSize"]==75
    assert group[5::6]==reg["selection"]["ids"]==sorted(ids(docs)+[66613])
    assert group[3::6]==other["register.json"]["selection"]["slice_ids"]
    assert not set(ids(other)) & set(ids(docs))
    assert any(x["questId"]==69398 and x["ownerLane"]==LANE for x in other["register.json"]["crossLane"])
    assert set(ids(cap)) & set(ids(docs))=={65798,65993,69398}
    assert set(ids(unlock)) & set(ids(docs))=={66060}
    retired=[66060,66211,66718]
    assert not set(ids(docs)) & served
    for r in reg["quests"]:
        k=r["questId"]
        row=docs[f"{k}.json"]
        d=core(row)
        assert checks[k]["v2Lane"]==LANE
        assert row["baseDefinitionSha256"]==sha(json.dumps(records[k],sort_keys=True,ensure_ascii=False))
        assert row["closed"] is r["closed"] is True
        assert r["remainingGates"]==row["closedBecause"]["remainingGates"]==d["gates"] and d["gates"]
        assert r["capabilities"]==row["closedBecause"]["capabilities"]==d["capabilities"]
        if k in retired:
            assert checks[k]["v2State"]=="out-of-scope" and d["issuer"]["enpcBaseId"]==1034221
            assert checks[k]["baseDiff"]==["receiver","gates"]
            if k==66060:
                checks[k]["unlockDiff"]=differences(d,core(unlock["66060.json"]))
            continue
        assert checks[k]["baseDiff"]==["steps","gates"]
        if k in ids(cap):
            alt=cap[f"{k}.json"]
            checks[k]["cap4Diff"]=differences(d,alt)
            assert set(alt["capabilities"])==set(d["capabilities"])|{"eobj-interact"}
            triggers=[(st["seq"],it["actorId"]) for st in d["steps"] for it in st["interactions"]
                      if it["trigger"]=="interact-eobj"]
            assert triggers
            checks[k]["objectTriggers"]=triggers
            for obj in (d,row["closedBecause"],r):
                obj["capabilities"]=sorted(alt["capabilities"])
            if k==69398:r["alsoIn"]=["gap-cap-4"]
    refs=[x for r in docs["65624.json"]["resolutions"] for x in r["evidence"] if "scripts_readable/" in x["ref"]]
    ref,=refs
    ref["ref"]="scripts_readable/"+ref["ref"].split("scripts_readable/",1)[1]
    assert ref["ref"].startswith("scripts_readable/game_script/quest/000/gaiuse418_00088.txt ")
    kills=[k for s in core(docs["65684.json"])["steps"] for k in s["kills"]]
    assert sorted((k["bnpcBaseId"],k["bnpcNameId"],k["name"]) for k in kills)==[(i,None,None) for i in (2864,2865,2866)]
    heads={(st["seq"],i["actorId"],i["headScene"]) for st in core(docs["69398.json"])["steps"] for i in st["interactions"]}
    assert {(3,1006201,6),(4,1006203,8),(4,2002271,9),(4,2001954,10)}<=heads
    assert any("order-dp" in g for g in core(docs["69398.json"])["gates"])
    reg["note"]="Closed data proposal. No shared definitions, scene maps or capability lists changed. Per-object capability retained on three overlapping rows. Retired variants excluded."
    reg["outOfScope"]=retired
    return sorted(set(ids(docs))-set(retired)),dict(retired=retired,groupSize=len(group),
        data4MentionOnly=[69398],unknownEnemyBases=[2864,2865,2866],open=["scene-dispatch","enemy-name-check","live"])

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
    assert sha(snapshot)=="40c66fb6ee8af48407840267ef78deded4649774ab10edc86e7c8bda04df6c63", "snapshot changed; review and repin"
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
    assert sha(outputs["verified.json"])=="40c66fb6ee8af48407840267ef78deded4649774ab10edc86e7c8bda04df6c63", "new source state; review before repinning"
    for filename,text in outputs.items():
        p=HERE/filename
        if args.write:p.write_text(text,encoding="utf8",newline="\n")
        assert p.read_text(encoding="utf8")==text,filename
        print(LANE,filename,sha(text))
