from pathlib import Path
import json,re,hashlib
from collections import Counter
here=Path(__file__).resolve().parent
h=here.parent
if not __debug__:raise RuntimeError()
def read(p):return json.loads((h/p).read_bytes())
def text(p):return (h/p).read_text(encoding="utf-8-sig")
def write(name,value):(here/name).write_bytes((json.dumps(value,ensure_ascii=False,indent=2)+"\n").encode())
def key(r):return r["quest"],r["sequence"]
cat=read("job-stage-catalog/catalog.json")
base={key(r):r for r in cat}
defs=json.loads("\n".join(x[1:] for x in text("job-quests/job-quests.patch").splitlines()[5:] if x.startswith("+")))["quests"]
quests={q["questId"]:q for q in defs}
steps={(q["questId"],s["seq"]):s for q in defs for s in q["steps"]}
assert len(base)==len(cat)==len(steps)==948 and base.keys()==steps.keys()
assert len(quests)==153 and not any(q["enabled"]for q in defs)
delta=read("job-contest-report/stage-delta.json")["delta"]
pending={k for k,r in base.items()if r["type"]=="unresolved" and not r["capabilities"]}
assert len(delta)==len(pending)==240 and {key(x)for x in delta}==pending
index={}
returns={}
line=next(x for x in text("job-contest-report/verify.py").splitlines() if x.startswith("stack="))
paths=re.findall('HAND/"([^"]+.patch)"',line)+["job-contest-report/contest.patch"]
manifest=[]
for p in paths:
 name=p.split("/")[0]
 manifest.append(dict(path=p,sha256LF=hashlib.sha256(text(p).encode()).hexdigest()))
 if name=="job-quests":continue
 for r in read(name+"/verified.json")["proof"]:
  k=tuple(r["identity"][:2])if "identity"in r else (r["quest"],r["stage"])
  assert k not in index,k
  index[k]=name
  if "route"in r:
   prev=(k[0],r["route"][0])
   assert prev[1]+1==k[1] and base[prev]["capabilities"].get("battle")=="guard"
   returns[prev]=k
  if name=="job-range-rescue" and k[0]==70388:index[(70388,5)]=name
assert index.keys()==pending,(pending-index.keys(),index.keys()-pending)
assert len(returns)==24
counts=Counter()
jobs={}
out=[]
for n,q in quests.items():
 job=q["job"]
 order=[s["seq"] for s in q["steps"]]
 assert order==sorted(set(order)) and order[0]==0 and order[-1]==255
 for i,seq in enumerate(order):
  k=n,seq
  r=base[k];caps=r["capabilities"]
  assert r["type"]==steps[k]["type"]
  if k in index:kind="conditional"
  elif k in returns:kind="battle-linked"
  elif "guard"in caps.values():kind=next(c for c,v in caps.items()if v=="guard")+"-guard"
  elif caps:kind="credit-only"
  else:kind="baseline"
  counts[kind]+=1
  jobs.setdefault(job,Counter())[kind]+=1
  out.append(dict(quest=n,sequence=seq,job=job,kind=kind,definition=r["type"],next=order[i+1]if i+1<len(order)else None,
   source=index.get(k) or index.get(returns.get(k)),baseline=caps))
assert len(jobs)==12 and counts["battle-guard"]==23 and counts["location-guard"]==17 and counts["item-guard"]==2
write("stages.json",dict(live=False,registered=False,jobs=jobs,counts=counts,stages=out))
write("stack.json",manifest)
lines=["# 仍只有受理檢查的階段","","MEASURED　依 948 站原始清單與後續提案比對。以下尚未核實從受理到下一段的結果。","","|職業|任務|段落|類別|下一段|待辦|","|---|---|---|---|---|---|"]
for x in out:
 if x["kind"].endswith("-guard"):
  n,j=x["quest"],x["sequence"]
  label=" / ".join(a["text"].replace("\n"," ") for a in steps[n,j]["todos"])
  lines.append(f'|{x["job"]}|{n}|{j}|{x["kind"]}|{x["next"]}|{label}|')
(here/"open.md").write_bytes(("\n".join(lines)+"\n").encode())
print(counts,len(paths))
