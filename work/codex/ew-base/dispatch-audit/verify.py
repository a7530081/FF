from pathlib import Path
import sys,json
WORK=Path("work/codex").resolve()
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
short=b.module(HAND/"short-main")
sys.path.insert(0,str(WORK/'systems/solo-round2'))
import native
lv=native.rows('Level',['Object','Territory','Type'])
here=Path(__file__).resolve().parent
if not __debug__: raise RuntimeError()
audit=b.module(WORK/"sb-base/68060-intro")
layouts={}
for zone in [960,961,962]:
 _,buf,_,_,layers=audit.area_layout(zone)
 for layer in layers:
  for o in layer.get("objects",[]):
   at=o["at"]
   if o["id"] not in lv:continue
   row=lv[o["id"]]
   if row["Territory"]==zone and row["Type"] in (8,45) and row["Object"]==audit.local.u32(buf,at+48) and row["Type"]==audit.local.u32(buf,at):
    layouts.setdefault(o["id"],[]).append([layer["name"],at])
# slot, stage, target, candidate placement, separate search area if available
plans={
69916:[(42,255,1038780,8948946,9033357)],
69971:[(2+7*g+j,g+1,2012155+3*g+j,start+j,area)
 for g,(start,area) in enumerate([(8962183,8962187),(8962198,8962201),(8962208,8962211),(8962212,8962215)]) for j in range(3)],
69987:[(13,4,1039823,8959091,None),(14,4,1039825,8959093,None)],
69996:[(19,255,1041157,8961175,8979212),(20,255,2012796,9064391,None)]}
proof=[]
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(plans)):
 assert not k["enabled"]
 stages={s["seq"]:s for s in k["steps"]}
 def field(i,name):return t[f"QuestListenerParams[{i}]."+name]
 record=dict(id=n,events=[],live=False,dispatch="OPEN",source=digest)
 for i,s,obj,place,area in plans[n]:
  assert (field(i,"Listener"),field(i,"ActorSpawnSeq"))==(obj,s)
  if area:
   assert area in [a for r in stages[s]["areaRows"]for a in r["rows"]]
   assert lv[area]["Type"]==51 and lv[area]["Object"]==0
  if place:
   assert [a for a,v in lv.items() if v["Object"]==obj]==[place]
   assert len(layouts.get(place,[]))==1 and layouts[place][0][0].startswith("QST_"),(place,layouts.get(place))
  record["events"].append(dict(slot=i,seq=s,target=obj,placement=place,layout=layouts.get(place),zone=lv[place or area]["Territory"],area=area,areaZone=lv[area]["Territory"] if area else None))
 calls={f:[(i,x[3]) for i,x in enumerate(r) if x[3] in ("QuestReward","QuestCompleted")]for f,r in ops.items() if f.startswith("OnScene")}
 record["rewardCalls"]={f:v for f,v in calls.items() if v}
 if n==69996:
  assert not record["rewardCalls"]
  record["portalCandidate"]=[(i,x[3]) for i,x in enumerate(ops["OnScene00026"]) if x[0]=="SELF"]
  assert [x[1] for x in record["portalCandidate"]][:2]==["YesNo","CancelEventScene"]
 else:
  scene={69916:44,69971:45,69987:33}[n]
  assert [op for i,op in calls[f"OnScene{scene:05}"]]==["QuestReward","QuestCompleted"]
 if n==69971:
  for stage in range(1,5):
   area=stages[stage]["areaRows"][0]["rows"]
   assert len(area)==3 and len(set(area))==1
   assert len({e["placement"] for e in record["events"] if e["seq"]==stage})==3
 if n==69987:
  record["effectPC"]=[i for i,x in enumerate(ops["IsAcceptEvent"]) if x[3]=="IsQuestEffect"]
  assert {143,171}<=set(record["effectPC"])
 proof.append(record)
assert {p["id"]for p in proof}==set(plans)
keys={(p["id"],e["seq"],e["slot"],e["target"],e["zone"],e["placement"] or e["area"]) for p in proof for e in p["events"]}
assert len(keys)==17
def eligible(key,enabled=False):
 return enabled and key in keys
assert all(not eligible(k) and eligible(k,True) for k in keys)
bad=0
for key in keys:
 for i,col in enumerate(zip(*keys)):
  for v in set(col)|{0}:
   alt=key[:i]+(v,)+key[i+1:]
   if alt in keys:continue
   assert not eligible(alt,True)
   bad+=1
result=dict(enabled=False,proof=proof,acceptedCandidates=len(keys),rejected=bad)
(here/"verified.json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
print(len(keys),bad)
