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
for zone in [813,814,815,816,817,818,820]:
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
68841:[(29,5,5020000,None,7935372),(30,5,1028955,7921433,7935372),(31,255,1028956,7921472,None)],
68872:[(5,2,2010218,7952908,7952942),(9,3,2010217,7952905,None),(10,3,2010218,7952908,None)],
69151:[(13,255,1029755,7935016,7935019)],
69167:[(31,2,5020000,None,7944334),(32,2,1030179,7942275,7944334)],
69185:[(1,2,2010141,7950496,None),(2,2,2010142,7950497,None),(3,2,2010142,7950497,None),(6,4,2010143,7950498,None)]}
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
   assert len(layouts[place])==1 and layouts[place][0][0].startswith("QST_Luc")
  record["events"].append(dict(slot=i,seq=s,target=obj,placement=place,layout=layouts.get(place),zone=lv[place or area]["Territory"],area=area,areaZone=lv[area]["Territory"] if area else None))
 scene={68841:44,68872:45,69151:16,69167:37,69185:13}[n]
 reward,done=([i for i,x in enumerate(ops[f"OnScene{scene:05}"]) if x[3]==op] for op in ("QuestReward","QuestCompleted"))
 assert len(reward)==len(done)==1 and reward[0]<done[0]
 record["rewardScenePC"]=[scene,*reward,*done]
 if n==68841:
  assert [ops["IsAcceptEvent"][i][3] for i in (260,263,269,275,278)]==["SEQ_5","BASE_ID_TERRITORY_TYPE","ACTOR5","SEQ_FINISH","ACTOR8"]
  assert [ops["OnScene00043"][i][3]for i in (0,1,3)]==["YesNo","TEXT_LUCKMB104_03305_SYSTEM_000_100","DEFAULT_NO"]
  assert ops["OnScene00043"][5]==("RETURN",3,2,0)
  record["question"]=[43,"DEFAULT_NO"]
 if n==68872:
  rows=[field(i,"ConditionValue")for i in range(12,24)]
  assert len(set(rows))==12
  for i,a in enumerate(rows,12):
   assert (field(i,"ActorSpawnSeq"),field(i,"Listener"),field(i,"ConditionType"))==(3,5000000,3)
   assert lv[a]==dict(Object=5000000,Type=49,Territory=817)
  record["conditions"]=rows
 if n==69185:
  assert all((field(i,"Listener"),field(i,"ConditionType"),field(i,"ConditionValue"),field(i,"ActorSpawnSeq"))==(5010000,2,818,4) for i in (7,8))
  record["ambiguousSlots"]=[[2,3],[7,8]]
 proof.append(record)
assert {p["id"]for p in proof}==set(plans)
keys={(p["id"],e["seq"],e["slot"],e["target"],e["zone"],e["placement"] or e["area"]) for p in proof for e in p["events"]}
assert len(keys)==13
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
