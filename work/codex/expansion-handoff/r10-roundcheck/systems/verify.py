"""Read the R10 index as data, compare a small selection against TC EXD and replay exact refunds."""
from collections import Counter
from math import gcd
from functools import reduce
import base64
import gzip
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path.insert(0,str(ROOT/"work/codex/sb-base/tools"))
from routes import EXD, scan
R10 = EXD.parents[2]/"FFXIV_TW73_R10_2026-12-10"
CAT = R10/"legacy/r6/catalog"

def packed(name, ids=None):
    with gzip.open(CAT/"data/rows"/(name+".jsonl.gz"),"rt",encoding="utf8") as page:
        result={}
        for line in page:
            row=json.loads(line)
            if ids is None or row["row_id"] in ids:
                result[row["row_id"]]=row["values"]
            if ids is not None and len(result)==len(ids):
                break
    return result

def schema(name):
    row=json.loads((CAT/"schema"/(name+".json")).read_bytes())
    assert hashlib.sha256((EXD/(name+".exh")).read_bytes()).hexdigest()==row["header_sha256"]
    return row

def check_refusal(action):
    try:
        action()
    except ValueError:
        return
    raise AssertionError("unresolved or disabled input accepted")

def main():
    db=sqlite3.connect((R10/"ENTITY_INDEX.sqlite").as_uri()+"?mode=ro&immutable=1",uri=True)
    try:
        links={i:db.execute("SELECT label FROM entities WHERE key=?",(f"ContentFinderCondition:{i}",)).fetchone()[0] for i in (640,641,642)}
    finally:
        db.close()
    cfcs=dict(scan("ContentFinderCondition",[1,2,3,43]))
    assert all(cfcs[i][3]==label=="空軍裝甲駕駛員" for i,label in links.items())
    sheets=["HousingLandSet","RideShooting","RideShootingTargetType","RideShootingScheduler",
            "RideShootingTargetScheduler","RideShootingTextData","GoldSaucerContent","TripleTriadRule"]
    heads={name:schema(name)["header_sha256"] for name in sheets}
    assert packed("rideshootingtargettype")==dict(scan("RideShootingTargetType",range(6)))
    assert packed("rideshooting")==dict(scan("RideShooting",range(118)))
    assert packed("goldsaucercontent")==dict(scan("GoldSaucerContent",range(4)))
    assert not any(row[3] in links for row in packed("goldsaucercontent").values())
    named_unknown = [f["original_index"] for f in schema("RideShooting")["fields"] if "Unknown" in f["name"]]
    assert all(c in named_unknown for c in (1,2,3,4))
    tt=dict(scan("TripleTriadRule",[0,1,2]))
    for i,row in packed("tripletriadrule_tc",{12,13}).items():
        assert row[:3]==tt[i]
    type_guide = dict(scan("custom/002/CmnGscTripleTriadGuide_00238",[1]))
    assert all(phrase in type_guide[i][0] for i,phrase in [(76,"有幾張在場"),(77,"強化到A"),(79,"有幾張在場"),(80,"削弱到1")])
    words={6426:("15%","上限"),6428:("15%","上限"),7046:("現地價15%","不會超過"),7123:("50%",)}
    tc=dict(scan("Addon",[0]))
    r10text=packed("addon_tc",set(words))
    for i,need in words.items():
        r10 = base64.b64decode(r10text[i][0]["raw_base64"]).decode("utf8","replace")
        assert r10 == tc[i][0]
        for phrase in need:
            assert phrase in r10
    lands=packed("housinglandset")
    prices=dict(scan("HousingLandSet",range(240,300)))
    assert {i:r[240:300] for i,r in lands.items()}==prices
    entry=[(i,slot,price) for i,slots in prices.items() for slot,price in enumerate(slots)]
    assert len(entry)==300 and all(p>0 for _,_,p in entry)
    for fname in ("gold_saucer_static_systems","gold_saucer_venues"):
        with gzip.open(R10/"world_views"/(fname+".jsonl.gz"),"rt",encoding="utf8") as view:
            rows=[json.loads(line) for line in view]
        assert not any(row.get("runtime_verified_here") for row in rows)
    name="relocation_refund.py"
    lines=(HERE/"refund.py").read_text("utf-8-sig").splitlines()
    patch=HERE/"relocation.patch"
    patch.write_text(f"diff --git a/{name} b/{name}\nnew file mode 100644\n--- /dev/null\n+++ b/{name}\n@@ -0,0 +1,{len(lines)} @@\n"+"".join("+"+s+"\n" for s in lines),encoding="utf8",newline="\n")
    git=lambda *args,cwd=ROOT:subprocess.check_output(["git",*map(str,args)],cwd=cwd)
    base=git("rev-parse","origin/main").decode().strip()
    checked=capped=0
    with tempfile.TemporaryDirectory(dir=HERE) as td:
        tree=Path(td)/"copy"
        git("clone","--quiet","--local","--shared","--no-checkout",ROOT,tree)
        git("read-tree",base,cwd=tree)
        git("apply","--cached","--check",patch,cwd=tree)
        git("apply","--cached",patch,cwd=tree)
        (tree/name).write_bytes(git("show",":"+name,cwd=tree))
        sys.path.insert(0,str(tree))
        from relocation_refund import relocation_refund
        for old_group,old_slot,value in entry:
            for new_group,new_slot,fee in entry:
                if (old_group,old_slot)==(new_group,new_slot):
                    continue
                result=relocation_refund(value,fee,enabled=True)
                assert value*15%100==0
                assert result==min(value*15//100,fee)
                checked+=1
                capped+=value*15>fee*100
        check_refusal(lambda:relocation_refund(100,10))
        check_refusal(lambda:relocation_refund(101,100,enabled=True))
        check_refusal(lambda:relocation_refund(None,100,enabled=True))
        check_refusal(lambda:relocation_refund(100,True,enabled=True))
        assert relocation_refund(101,15,enabled=True)==15
    report=dict(base=base,headers=heads,airforceCfc=list(links),defaultOff=True,
                targetScores={i:r[1] for i,r in packed("rideshootingtargettype").items() if i},
                housingPlots=len(entry),distinctInitialPrices=sorted({v for _,_,v in entry}),
                priceGcd=reduce(gcd,(v for _,_,v in entry)),distinctPlotPairs=checked,
                feeLowerThanExactRebate=capped,roundingPromoted=False)
    (HERE/"verified.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(base,len(entry),checked,capped)

if __name__=="__main__":
    main()
