import json,sys
from pathlib import Path
from collections import Counter
import re
if not __debug__:raise RuntimeError("assertions required")
here=Path(__file__).resolve().parent
w=here.parents[1]
sys.path.insert(0,str(w/'systems/solo-round2'))
import native
base=json.loads((w/'dt-base/lab-objects/quest-status.json').read_bytes())
rows={x["id"]:x for era in ["hw","sb","shb","ew","dt"] for x in json.loads((w/base["parent"]/(era+'-quest-status.json')).read_bytes())}
for c in base['delta']:rows[c["id"]].update(c)
sys.path.insert(0,str(w/'expansion-handoff/duty-batch'))
import verify as b
short=b.module(w.resolve()/'expansion-handoff/short-main')
fixed=[(i,r['itemId'],r['count'])for i,a in short.q.items() for r in a['rewards']['items']]
data=native.rows('Item',['CanBeHq'],{r[1] for r in fixed})

assert set(rows)==set(short.q) and len(rows)==737
counts=Counter(x["status"]for x in rows.values())
counts.setdefault('queued',0)
assert counts==base["counts"]
assert all(i in data for q,i,n in fixed)
sheet=short.u.native("Quest",set(rows))
risks=[]
for q,a in sorted(short.q.items()):
    t=sheet[q]
    raw=[(t[key],t["ItemCountReward["+key.split("[")[1]]) for key in sorted(t) if key.startswith("Reward[") and t[key]]
    actual=[(v["itemId"],v["count"])for v in a["rewards"]["items"]]
    assert raw==actual,(q,raw,actual)
    for item,n in actual:
        if data[item]["CanBeHq"] or not n:
            risks.append(dict(id=q,item=item,count=n,issue="quality" if n else "quantity",status=rows[q]["status"],reference=rows[q]["reference"]))
assert [(v["id"],v["item"])for v in risks if not v["count"]]==[(70493,41759)]
def check_progress(path):
    line=next(x for x in path.read_text(encoding="utf-8-sig").splitlines()if x.startswith("**下一項**"))
    expected=[counts[k]for k in ("full","end","open","paid","pending","queued")]
    got=list(map(int,re.findall(r"(\d+) 件",line)))
    assert got==expected,(got,expected)
if "--check-progress" in sys.argv:check_progress(w/"PROGRESS.md")
out=dict(counts=dict(counts,queued=counts["queued"]),fixed=len(fixed),issues=risks,paidQualityOpen=sorted({v['id']for v in risks if v['status']=='paid'}))
(here/"audit.json").write_bytes((json.dumps(out,indent=2,ensure_ascii=False)+"\n").encode())
print(len(fixed),len(risks),len(out["paidQualityOpen"]))
