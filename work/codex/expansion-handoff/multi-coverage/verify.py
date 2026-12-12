"""Join unique quest IDs and reverse-index object placement candidates without running the game."""
from collections import Counter
from pathlib import Path
import sys,json,math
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
prior=read(h/"talk-coverage/verified.json")
rows=prior["rows"]
index={r["id"]:r for r in rows}
assert len(index)==len(rows)==737 and index.keys()==q.keys()
pending={67133:"QB105",67142:"QB108",69151:"active-location",69172:"quiz",69916:"active-location",69987:"effects",70070:"object-report",70468:"quality",70909:"actor-keys"}
suites={}
for folder in ["hw-base/multi-talk","sb-base/multi-talk","sb-base/multi-talk-late","shb-base/multi-talk","ew-base/multi-talk","dt-base/multi-talk"]:
 d=read(w/folder/"verified.json")
 assert d["synthetic"] and not d["registered"] and not d["live"] and all((w/p).is_file() for p in d["patches"])
 expected=0
 for p in d["plans"]:
  n=p["Id"]
  row=index[n]
  assert row["group"]=="talk" and row["status"]=="queued" and row["era"]==folder.split("-")[0]
  assert p["Sha"] in prior["signals"][str(n)]["sha"]
  assert p["Prior"]==q[n]["requirements"]["previous"] and not q[n]["enabled"]
  assert sorted({x["Stage"] for x in p["Steps"]})==[x["seq"] for x in q[n]["steps"]]
  for s in q[n]["steps"]:
   if s["type"]!="talk":continue
   people={a["enpcBaseId"] for a in s["targetEnpc"]}
   if n==68066 and s["seq"]==2:people.remove(1020573)
   assert people=={x["Actor"]["Npc"] for x in p["Steps"] if x["Stage"]==s["seq"]}
  assert p["Gil"]==q[n]["rewards"]["gil"] and p["Fixed"]==[x["itemId"] for x in q[n]["rewards"]["items"]]
  assert [(x["Id"],x["Count"],x["Hq"]) for x in p["Options"]]==[(x["itemId"],x["count"],x["hq"]) for x in q[n]["rewards"]["optionalItems"]]
  menus=math.prod(max(1,x["Menu"]) for x in p["Steps"])
  menus={67127:2,67776:1,68828:8}.get(n,menus)
  orders=math.prod(math.factorial(x) for x in Counter(s["Stage"] for s in p["Steps"]).values())
  expected+=orders if n==69300 else orders*menus*max(1,len(p["Options"]))
  row.update(status="pending" if n in pending else "paid",gap=pending.get(n),reference=folder)
 assert expected==d["result"]["paid"],(folder,expected,d["result"])
 suites[folder]=d["result"]
counts=Counter(r["status"] for r in rows)
assert counts==dict(full=46,end=5,open=11,paid=166,pending=16,queued=493)
groups=Counter(r["group"] for r in rows if r["status"]=="queued")
assert groups==dict(object=64,unknown=299,mixed=130)
objects={}
for r in rows:
 if r.get("group")!="object":continue
 n=r["id"]
 objects[n]=[dict(seq=s["seq"],id=a["eobjId"],level=a["levelRow"],area=a["territoryId"]) for s in q[n]["steps"] for a in s["targetEobj"]]
 assert objects[n]
ids={a["id"] for v in objects.values() for a in v}
lookup={i:[] for i in ids}
for key,v in native_rows("Level",["Object","Territory","Type"]).items():
 if v["Object"] in lookup:lookup[v["Object"]].append([key,v["Territory"],v["Type"]])
from collections import defaultdict
listeners=defaultdict(list)
m=b.module(w/'sb-base/68005-intro')
for n,t in m.u.native("Quest",set(objects)).items():
 for i in range(64):
  key=f"QuestListenerParams[{i}]."
  if t.get(key+"Listener") in ids: listeners[(n,t[key+"Listener"],t[key+"ActorSpawnSeq"])].append(i)
signals=Counter()
slots=Counter()
table=["# 物件交談 64 件","","按版本和站序列出段號、物件及 Level 候選。括號內依序為區域和類型。唯一同號也須核對場次與監聽列。","","|版|站|任務|段號／物件|Level 候選|","|---|---:|---|---|---|"]
for n,entries in objects.items():
 r=index[n]
 lines=[]
 for a in entries:
  a["matches"]=v=lookup[a["id"]]
  assert len(v)==1 and v[0][2]==45
  a["slots"]=listeners[n,a["id"],a["seq"]]
  slots[len(a["slots"])]+=1
  if a["level"]:assert (a["level"],a["area"])==tuple(v[0][:2]),(n,a)
  a["status"]="known" if a["level"] else "absent" if not v else "candidate" if len(v)==1 else "multiple"
  signals[a["status"]]+=1
  lines.append(("已列 " if a["level"] else "")+(", ".join(f"{i} ({z}, {t})" for i,z,t in v) or "OPEN")+" 槽 "+(",".join(map(str,a["slots"])) or "OPEN"))
 table.append("|"+"|".join([r["era"],str(r["station"]),str(n),"、".join(str(a["seq"])+"/"+str(a["id"]) for a in entries),"、".join(lines)])+"|")
print(counts,signals,slots)
(here/"objects.md").write_text("\n".join(table)+"\n",encoding="utf8",newline="\n")
(here/"verified.json").write_text(json.dumps(dict(counts=counts,groups=groups,rows=rows,suites=suites,objects=objects,signals=signals,slotCounts=slots,live=False,registered=False),indent=1)+"\n",encoding="utf8",newline="\n")
