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
LANE="leve"
PIN="dda62b33443f3e1a28260c084a7dde9a91fac5c267b81f6bf281a1604f76f538"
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
    assert reg["capabilities"]==reg["openLeves"]==[]
    assert set(reg["data"])==set(files)-{"register.json"}
    providers=files["levemetes.json"]["levemetes"]
    byId={v["npcId"]:v for v in providers}
    assert len(byId)==len(providers)==20
    book=files["battle-leves.json"]
    rows=book["leves"]
    summary=book["summary"]
    assert len(rows)==len({r["leveId"] for r in rows})==191
    assert Counter(r["ruleClass"] for r in rows)==summary["byRuleClass"]
    assert Counter(r["spawnTierWorst"] for r in rows)==summary["bySpawnTierWorst"]
    slots=[]
    for row in rows:
        assert row["openStatus"]=="closed" and row["closedReasons"]
        npc=row["levemete"]
        assert all(npc[k]==byId[npc["npcId"]][k] for k in ("name","position","territory","levelRow"))
        assert row["leveDataId"]==row["battleLeveRow"]
        assert row["start"]["objectType"]==51
        assert len(row["monsters"])==len({m["slot"] for m in row["monsters"]})
        slots.extend(row["monsters"])
    assert Counter(s["slotKind"] for s in slots)==summary["slotKinds"]
    assert Counter(s["spawnEvidence"]["tier"] for s in slots)==summary["slotTiers"]
    monsters=[s for s in slots if s["slotKind"]=="monster"]
    names={s["bnpcNameId"]:s["displayName"] for s in monsters}
    assert len(monsters)==576 and len(names)==239
    def check_name(slot):
        assert slot["displayName"] and names[slot["bnpcNameId"]]==slot["displayName"],"slot name mismatch"
    for m in monsters:check_name(m)
    modified=dict(monsters[0],displayName="MUTATED")
    try:check_name(modified)
    except AssertionError as e:assert str(e)=="slot name mismatch"
    else:raise AssertionError("name mutation accepted")
    deps=git("ls-tree","-r","--name-only",BASE,"work/lane-leves/schemas",
             "work/lane-leves/leves.json","tools/story/_msq_schema.py").splitlines()
    assert "tools/story/_msq_schema.py" in deps
    assert "work/lane-leves/leves.json" not in deps
    schema=[p for p in deps if p.endswith(".yml")]
    assert "work/lane-leves/schemas/BattleLeve.yml" in schema
    return dict(leves=len(rows),providers=len(providers),slots=len(slots),monsterSlots=len(monsters),
                names=len(names),slotNameMutationRejected=True,ruleClasses=summary["byRuleClass"],
                worstTier=summary["bySpawnTierWorst"],trackedYml=len(schema),
                msqSchemaTracked=True,sourceLevesTracked=False,opened=0)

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
