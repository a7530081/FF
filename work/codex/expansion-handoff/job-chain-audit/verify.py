from pathlib import Path
import json,hashlib
from collections import Counter
h=Path('work/codex/expansion-handoff')
def get(name):return json.loads((h/("job-"+name)/"verified.json").read_bytes())
import sys
if not __debug__:raise RuntimeError()
here=Path(__file__).resolve().parent
index=get("accept-gate")["proof"]
allq={x["q"]:x for x in index}
stages=json.loads((h/"job-coverage/stages.json").read_bytes())["stages"]
assert len(allq)==len(index)==153 and len(stages)==948 and {x["quest"] for x in stages}==set(allq)
sets={"direct-four":{x["q"] for x in get("direct-four")["direct"]},"unlock-eleven":{r["q"] for x in get("unlock-eleven")["proof"] for r in x["chain"]},
      "native-accept":{x["identity"][0] for x in get("native-accept")["proof"]},
      "blue-reward":{get("blue-reward")["result"]["claim"]},
      "battle-sweep":{x["identity"][0] for x in get("battle-sweep")["proof"]},
      "item-progress":{x["q"] for x in get("item-progress")["proof"] if x["end"]==255}}
for key,values in sets.items():
 assert values<=allq.keys() and not get(key)["live"]
assert list(map(len,sets.values()))==[4,25,3,1,47,5]
jobs=list(dict.fromkeys(x["job"] for x in index))
assert len(jobs)==12
titles=["接取至回報","戰鬥起段","物品起段","OPEN"]
rows=[]
for x in index:
 q=x["q"]
 evidence=[k for k,v in sets.items() if q in v]
 level=next((v for k,v in zip(sets,[0,0,0,0,1,2]) if k in evidence),3)
 trace=[(r["sequence"],r["definition"]) for r in stages if r["quest"]==q]
 assert trace and all(r["job"]==x["job"] for r in stages if r["quest"]==q)
 rows.append(dict(q=q,job=x["job"],previous=x["prev"],coverage=titles[level],sources=evidence,stages=trace))
counts=Counter(r["coverage"] for r in rows)
assert [counts[k] for k in titles]==[33,35,5,80]
sources=[h/("job-"+k)/"verified.json" for k in ["accept-gate",*sets]]+[h/"job-coverage/stages.json"]
out=dict(live=False,sha256LF={p.relative_to(h).as_posix():hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest() for p in sources},counts=counts,rows=rows)
s=json.dumps(out,ensure_ascii=False,indent=1)+"\n"
p=here/"coverage.json"
if sys.argv[1:]==["--emit"]:p.write_bytes(s.encode())
assert p.read_text(encoding="utf8")==s
for j in jobs:
 block=[x for x in rows if x["job"]==j]
 print("|"+j+"|"+"|".join(str(sum(x["coverage"]==t for x in block)) for t in titles)+"|")
print("next",[(r["q"],r["stages"]) for r in rows if r["coverage"]=="OPEN"][:2])
