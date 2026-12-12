"""Static E27 data review. Never import lane code or read game state."""
import argparse
import hashlib
import json
import math
from collections import Counter
from pathlib import Path
import re
import subprocess

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
BASE="a071209f"
LANE="side-north"
PIN="5dbdb0aedc3a9cc424b1a73f3468ed3b5a25f48150d0c43c02724455043dfe55"
PREFIX="data/original-client/"+("quests/" if LANE=="side-north" else "")+"e27-"+LANE+"/"

def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def git(*args):
    return subprocess.check_output(["git","-C",str(ROOT),*args]).decode("utf8")

def unique(pairs):
    obj=dict(pairs)
    assert len(obj)==len(pairs)
    return obj

def source():
    file=LANE+(".patch" if LANE=="side-north" else "-0001.patch")
    text=git("show",f"{BASE}:work/e27/lanes/{LANE}/{file}")
    assert sha(text)==PIN
    out={}
    omitted=[]
    for block in re.split("^diff --git ",text,flags=re.M)[1:]:
        lines=block.splitlines()
        path=lines[0].split(" b/")[-1]
        assert path.startswith(PREFIX) and lines[0]==f"a/{path} b/{path}"
        name=path[len(PREFIX):]
        if not name.endswith(".json"):
            omitted.append(name)
            continue
        assert re.fullmatch(r"(?:scenes/)?[a-z0-9-]+\.json",name) and name not in out
        i=lines.index("--- /dev/null")
        body=lines[i+3:]
        if body[-1]==r"\ No newline at end of file":
            body.pop()
        assert lines[i+1:i+3]==["+++ b/"+path,f"@@ -0,0 +1,{len(body)} @@"]
        assert all(v.startswith("+") for v in body)
        out[name]=json.loads("\n".join(v[1:] for v in body),object_pairs_hook=unique)
    assert len(out)==100
    reg=out["register.json"]
    assert reg["lane"]==LANE and reg["enabled"] is False
    return out,omitted

def validate(files):
    reg=files["register.json"]
    assert reg["registered"] is False
    snap=files["sheet-snapshot.json"]["quests"]
    rows=files["inventory.json"]["quests"]
    inv={r["questId"]:r for r in rows}
    assert len(inv)==len(rows)==len(snap)==91
    groups=[[r["questId"] for r in reg[k]] for k in ("register","held","overlaps")]
    assert list(map(len,groups))==[21,55,15] and set(sum(groups,[]))==set(inv)
    assert sorted(reg["registerSceneFiles"])==sorted("scenes/"+str(q)+".json" for q in groups[0])
    for q,row in inv.items():
        s=snap[str(q)]
        assert row["issuerTerritory"] in (155,156) and row["level"]<=50
        assert all(row[k]==s[k] for k in ("name","level")) and [p["id"] for p in row["previous"]]==s["previous"]
        if q in groups[2]:continue
        d=files[f"{q}.json"]
        assert d["questId"]==q and all(d[k]==s[k] for k in ("name","nativeId","level"))
    seen=json.loads(git("show",BASE+":data/original-client/quests/playable.json"))
    served={q["questId"] for q in seen["quests"]}
    ready=[]
    blocked={}
    handover=[]
    for row in reg["register"]:
        q=row["questId"]
        assert q not in served
        assert row["sceneMapFile"]==f"scenes/{q}.json"
        scene=files[row["sceneMapFile"]]
        assert all(scene[k]==row[k] for k in ("name","nativeId","questId","level"))
        assert all(files[f"{q}.json"][k]==v for k,v in row.items())
        assert row["requirements"]["previous"]==snap[str(q)]["previous"]
        missing=sorted(set(snap[str(q)]["previous"])-served)
        if missing:blocked[str(q)]=missing
        else:ready.append(q)
        if "hand-over" in row["capabilities"]:handover.append(q)
    assert ready==[66454,66465,66470,66526,66528,66846,66957] and len(blocked)==14
    assert handover==[66470,66532,66957]
    return dict(inventory=91,prerequisiteIdsPresent=ready,missingPrerequisites=blocked,
                held=groups[1],otherLanes=groups[2],handOver=handover)

def collect():
    files,omitted=source()
    report=validate(files)
    sections=[]
    for name,row in files.items():
        path=PREFIX+name
        body=json.dumps(row,ensure_ascii=False,indent=1,allow_nan=False)
        assert not re.search(r'(?i)[a-z]:[\\/]|\\\\\\\\|"(?:/|~\/|\.\./)',body)
        lines=body.split("\n")
        sections.extend([f"diff --git a/{path} b/{path}","new file mode 100644","--- /dev/null",
                         "+++ b/"+path,f"@@ -0,0 +1,{len(lines)} @@"])
        sections.extend("+"+line for line in lines)
    patch="\n".join(sections)+"\n"
    report.update(baseline=BASE,lane=LANE,originalSha256LF=PIN,replacementSha256LF=sha(patch),
                  omitted=omitted,jsonFiles=len(files),live=False,registered=False,staticOnly=True)
    return {"replacement.patch":patch,"SHA256SUMS":sha(patch)+"  replacement.patch\n",
            "verified.json":json.dumps(report,ensure_ascii=False,indent=1)+"\n"}

if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    parser=argparse.ArgumentParser()
    parser.add_argument("--write",action="store_true")
    args=parser.parse_args()
    for filename,text in collect().items():
        p=HERE/filename
        if args.write:p.write_text(text,encoding="utf8",newline="\n")
        assert p.read_text(encoding="utf8")==text,filename
        print(LANE,filename,sha(text))
