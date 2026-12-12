"""Join unique quest IDs and reverse-index object placement candidates without running the game."""
from collections import Counter
from pathlib import Path
import sys,json,hashlib
if not __debug__:raise RuntimeError("assertions required")
here=Path(__file__).resolve().parent
h=here.parent
w=h.parent
sys.path.insert(0,str(h/'duty-batch'))
import verify as b
read=b.read
a=b.module(h/'quest-reward-quality-audit')
q={k:v[1] for k,v in a.proposals().items()}

sys.path.insert(0,str(w/"systems/solo-round2"))
from native import rows as native_rows
prior=read(h/"object-coverage/verified.json")
index={v["id"]:v for v in prior["rows"]}
g=prior["unresolved"]
short=b.module(h/"short-main")
suites={}
for f in ["hw-base/arrival-routes","hw-base/arrival-late","sb-base/arrival-routes","shb-base/arrival-routes","ew-base/arrival-routes","dt-base/arrival-routes"]:
 d=read(w/f/"verified.json")
 assert d["synthetic"] and not d["live"] and not d["registered"]
 assert d["result"]["routes"]==len(d["plans"]) and all((w/p).is_file() for p in d["patches"])
 suites[f]=d["result"]
 for p in d["plans"]:
  n=p["Id"]
  row=index[n]
  assert row["status"]=="queued" and not q[n]["enabled"]
  assert [s["seq"] for s in q[n]["steps"]]==sorted(set(x["Stage"] for x in p["Steps"]))
  assert p["Prior"]==q[n]["requirements"]["previous"] and p["Gil"]==q[n]["rewards"]["gil"]
  if n!=67122:
   src,=[v for v in read(h/"arrival-coverage/verified.json") if v["id"]==n]
   assert not src["review"] and p["Sha"]==src["sha"]
   info=d["placements"][str(n)]["travel"]
   assert info[:5]==[src["events"][0],src["origin"],src["areas"]["TERRITORYTYPE0"],src["listener"],src["level"]]
   if len(info)==6:assert [info[5]]==src["candidates"]
  row.update(status="paid",reference=f)
counts=Counter(r["status"] for r in index.values())
assert counts==dict(paid=238,pending=27,queued=410,full=46,end=5,open=11),counts
nums=[int(n) for n,v in g.items() if any(x["tag"]=="one-npc" for x in v)]
probes=[]
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(nums):
 r=ops.get("getNpcTradeItemInfo",[])
 if not r:continue
 for row in g[str(n)]:
  if row["tag"]!="one-npc":continue
  actor=int(next(iter(row["npcs"])))
  stage=row["stage"]
  pc=[i for i,x in enumerate(r) if i>=4 and str(x[3]).startswith("ITEM") and tab.get(r[i-4][3])==actor]
  if not pc:continue
  i,=pc
  inv=ops["GetEventItems"]
  seq=[v[3] for v in r[:i] if str(v[3]).startswith("SEQ_")][-1]
  code=r[i][3]
  scenes=[int(name[7:]) for name,body in ops.items() if name.startswith("OnScene") and any(v[3]=="NpcTrade" or v[2]=="NpcTrade" for v in body)]
  fields=[[j,v[3]] for j,v in enumerate(inv) if j and inv[j-1][3]==code and str(v[3]).startswith("GetQuestUI")]
  slot=[s for s,a in row["listeners"] if a==actor]
  gaps=[]
  if seq!=f"SEQ_{stage}":gaps.append("stage")
  if len(slot)!=1:gaps.append("listener")
  if len(scenes)!=1:gaps.append("scene")
  if not fields or len(set(f for j,f in fields))!=1:gaps.append("field")
  if len(g[str(n)])!=1:gaps.append("other")
  if r[i+1][0]!="LOADK" or not isinstance(r[i+1][2],int) or r[i+1][2]<=0:gaps.append("count")
  probes.append(dict(id=n,stage=stage,slot=slot,actor=actor,item=tab[code],count=r[i+1][2],seq=seq,pc=i,fields=fields,scenes=scenes,gaps=gaps,sha=digest))
assert len(probes)==74
table=["# 單一 NPC 交易候選","","僅列本機腳本指令線索。數量欄為道具後一條指令的參數，須配合缺口判讀。","","|任務|段|NPC|物品|數量|PC|場景|缺口|","|---|---|---|---|---|---|---|---|"]
for p in probes:
 table.append("|"+"|".join(str(p[a]) for a in ("id","stage","actor","item","count","pc","scenes","gaps"))+"|")
print(counts,len(set(p["id"] for p in probes)),Counter(a for p in probes for a in p["gaps"]),[p["id"] for p in probes if not p["gaps"]])
(here/"trades.md").write_text("\n".join(table)+"\n",encoding="utf8",newline="\n")
(here/"verified.json").write_text(json.dumps(dict(rows=list(index.values()),suites=suites,counts=counts,trades=probes,live=False),indent=1)+"\n",encoding="utf8",newline="\n")
