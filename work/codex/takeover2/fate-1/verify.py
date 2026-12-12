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
LANE="fate-1"
PIN="d12d57de241e6a0705b103998ceeb72b590519ce82fab69de3dbcc7314a77499"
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
    assert len(out)==3
    reg=out["register.json"]
    assert reg["lane"]==LANE and reg["enabled"] is False
    return out,omitted

def validate(files):
    reg=files["register.json"]
    assert reg["playable"]==[]
    assert reg["catalog"]==PREFIX+"fates.json" and reg["packets"]==PREFIX+"packets.json"
    cat=files["fates.json"]
    rows=cat["fates"]
    assert len(rows)==len({r["fateId"] for r in rows})==207
    zones=Counter(str(r["territory"]["id"]) for r in rows)
    assert zones==cat["counts"]["byTerritory"] and len(zones)==10
    assert Counter(r["bnpcSourceAgreement"] for r in rows)==cat["counts"]["bnpcSourceAgreement"]
    located={}
    named=[]
    unresolved=[]
    for row in rows:
        l=row["location"]
        assert l["instanceId"]>0 and len(l["position"])==3 and all(map(math.isfinite,l["position"]))
        assert row["playable"] is False and row["name"]
        key=(row["territory"]["id"],l["instanceId"])
        assert located.setdefault(key,l["position"])==l["position"]
        for b in row["bnpcs"]:
            assert b["role"].startswith("OPEN")
        candidates=[b for b in row["bnpcs"] if b["bnpcNameId"] and b["tcName"] and b.get("points")]
        if any(b["attribution"] in ("layer-single-fate","layer-shared-and-observed-for-this-fate") for b in candidates):
            named.append(row["fateId"])
        elif candidates:unresolved.append(row["fateId"])
    assert len(named)==139 and len(unresolved)==14
    return dict(entries=len(rows),territories=zones,distinctLocations=len(located),
                anyBNpcRows=sum(bool(r["bnpcs"]) for r in rows),namedWithAttributedPoints=named,unresolvedSharedOnly=unresolved,playable=0)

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
