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
prior=read(h/"multi-coverage/verified.json")
rows=prior["rows"]
index={r["id"]:r for r in rows}
assert len(index)==len(rows)==737 and index.keys()==q.keys()
source=read(h/"objective-args/sources.json")
pending={67175:"QB109",67201:"travel",68172:"quantity",68483:"quantity",68014:"active-location",
         68852:"quantity",68829:"item-target",69971:"success-target",69996:"active-location"}
suites={}
base=b.module(w/'sb-base/68005-intro')
for folder in ["hw-base/object-routes","sb-base/object-routes","shb-base/object-routes","shb-base/object-reports","ew-base/object-routes","ew-base/object-branches","dt-base/object-routes"]:
 d=read(w/folder/"verified.json")
 assert d["synthetic"] and not d["registered"] and not d["live"] and all((w/p).is_file() for p in d["patches"])
 assert len(d["plans"])==d["result"]["routes"]
 for p in d["plans"]:
  n=p["Id"]
  row=index[n]
  assert row["group"]=="object" and row["status"]=="queued" and row["era"]==folder.split("-")[0]
  assert p["Sha"] ==source[str(n)]["sha256"]
  path=(base.ARCH/source[str(n)]["raw"]).resolve()
  assert (base.ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac" and hashlib.sha256(path.read_bytes()).hexdigest()==p["Sha"]
  assert p["Prior"]==q[n]["requirements"]["previous"] and not q[n]["enabled"]
  assert sorted({x["Stage"] for x in p["Steps"]})==[x["seq"] for x in q[n]["steps"]]
  for a in prior["objects"][str(n)]:
   if n==69996 and a["seq"]==255:
    assert a["id"]==2012796 and d["placements"][str(n)]["alternate"]==a
    continue
   target,=[x["Actor"] for x in p["Steps"] if x["Stage"]==a["seq"] and x["Actor"]["Npc"]==a["id"]]
   assert [target["Level"],target["Area"],45] in a["matches"] and target["Slot"] in a["slots"]
  assert p["Gil"]==q[n]["rewards"]["gil"] and p["Fixed"]==[x["itemId"] for x in q[n]["rewards"]["items"]]
  assert [(x["Id"],x["Count"],x["Hq"]) for x in p["Options"]]==[(x["itemId"],x["count"],x["hq"]) for x in q[n]["rewards"]["optionalItems"]]
  row.update(status="pending" if n in pending else "paid",gap=pending.get(n),reference=folder)
 suites[folder]=d["result"]
for key,c in read(w/"shb-base/object-conditions/verified.json").items():
 r=index[int(key)]
 assert r["status"]=="queued" and c["status"]=="OPEN" and not c["enabled"]
 r.update(status="pending",gap=c["missing"],reference="shb-base/object-conditions")
counts=Counter(r["status"] for r in rows)
assert counts==dict(full=46,end=5,open=11,paid=219,pending=27,queued=429),counts
todo=[r for r in rows if r["status"]=="queued"]
assert Counter(r["group"] for r in todo)==dict(unknown=299,mixed=130)
levels=native_rows("Level",["Object","Territory","Type"])
from collections import defaultdict
back=defaultdict(list)
for i,v in levels.items():
 if v["Type"]==8:back[v["Object"]].append([i,v["Territory"]])
m=b.module(w/"sb-base/68005-intro")
tc=m.u.native("Quest",{r["id"] for r in todo})
gaps={}
kind=Counter()
for r in todo:
 n=r["id"]
 t=tc[n]
 entries=[]
 for s in q[n]["steps"]:
  if s["type"]!="unresolved":continue
  stage=s["seq"]
  locs=[i for a in s["areaRows"] for i in a["rows"]]
  people=[p["enpcBaseId"] for p in s["targetEnpc"]]
  listeners=[[i,t[f"QuestListenerParams[{i}].Listener"]] for i in range(64) if t.get(f"QuestListenerParams[{i}].ActorSpawnSeq")==stage and t.get(f"QuestListenerParams[{i}].Listener")]
  tag="one-npc" if len(people)==1 and len(back[people[0]])==1 else "npc" if people else "object" if s["targetEobj"] else "other"
  if tag=="one-npc" and [v for i,v in listeners].count(5020000)==1 and people[0] in [v for i,v in listeners]:
   args=m.u.params(t,"QuestParams",50,"ScriptArg")
   if args.get("TERRITORYTYPE0"):tag="travel"
  kind[tag]+=1
  entries.append(dict(destination=args['TERRITORYTYPE0'] if tag=='travel' else None,stage=stage,tag=tag,locations=[[i,levels.get(i)] for i in locs],npcs={p:back[p] for p in people},listeners=listeners))
 assert entries
 gaps[n]=entries
assert kind["one-npc"]+kind["travel"]==423 and sum(kind.values())==793
report=["# 待核對的 429 件任務","","按版本與站序。單一 NPC 只表示 Level 表唯一同號，其他類型需逐件對照事件。完整行號及區域見 verified.json。","","|版本|站|任務|未解段號與候選|","|---|---|---|---|"]
for r in todo:
 parts=[]
 for entry in gaps[r["id"]]:
  label={"travel":"移動候選","one-npc":"唯一 NPC","npc":"其他 NPC","other":"無直接目標","object":"物件"}[entry["tag"]]
  parts.append(str(entry["stage"])+" "+label)
 report.append("|"+r["era"]+"|"+str(r["station"])+"|"+str(r["id"])+"|"+"、".join(parts)+"|")
(here/"next.md").write_text("\n".join(report)+"\n",encoding="utf8",newline="\n")
print(counts,kind,sum(v["paid"] for v in suites.values()),sum(v["checks"] for v in suites.values()))
(here/"verified.json").write_text(json.dumps(dict(counts=counts,rows=rows,suites=suites,unresolved=gaps,tags=kind,live=False,registered=False),indent=1)+"\n",encoding="utf8",newline="\n")
