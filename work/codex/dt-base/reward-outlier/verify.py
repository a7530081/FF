from pathlib import Path
import sys,json
WORK=Path("work/codex").resolve()
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
short=b.module(HAND/"short-main")
sys.path.insert(0,str(WORK/'systems/solo-round2'))
import native

rows=native.rows("Quest",["Reward[0]","ItemCountReward[0]","ItemRewardType","OptionalItemReward[0]","OptionalItemCountReward[0]"])

here=Path(__file__).resolve().parent
if not __debug__:raise RuntimeError()
assert len(rows)==5417
zero={i:r for i,r in rows.items()if r["Reward[0]"] and r["ItemCountReward[0]"]==0}
assert len(zero)==95 and [i for i,r in zero.items()if r["ItemRewardType"]==1]==[70493]
assert all(r["ItemRewardType"]==6 and not r["OptionalItemReward[0]"]for i,r in zero.items() if i!=70493)
same={i:r["ItemCountReward[0]"]for i,r in rows.items()if r["Reward[0]"]==41759}
assert same=={70371:2,70377:2,70383:2,70493:0}
foods={70463:44086,70468:44089,70482:44092}
quality=native.rows("Item",["CanBeHq"],set(foods.values())|{41759})
proof=[]
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([*foods,70493,70908]):
 assert not k["enabled"]
 r=dict(id=n,source=digest,live=False,status="pending")
 if n in foods or n==70493:
  item,count=(foods[n],2) if n in foods else (41759,0)
  fixed,=k["rewards"]["items"]
  assert (fixed["itemId"],fixed["count"])==(item,count)==(rows[n]["Reward[0]"],rows[n]["ItemCountReward[0]"])
  assert rows[n]["ItemRewardType"]==1
  assert quality[item]["CanBeHq"]==(n in foods)
  assert "hq" not in fixed and all(a.startswith("OptionalItem") for a in t if "hq" in a.lower())
  r.update(item=item,count=count,canBeHq=quality[item]["CanBeHq"],allowSettlement=False)
  if n==70493:
   opts=[(t[f"OptionalItemReward[{i}]"],t[f"OptionalItemCountReward[{i}]"])for i in range(3)]
   assert opts==[(41769,3),(41757,3),(41761,3)]==[(o["itemId"],o["count"])for o in k["rewards"]["optionalItems"]]
   r.update(options=opts)
 else:
  assert t["QuestListenerParams[9].Listener"]==1054612 and t["QuestListenerParams[9].ActorSpawnSeq"]==3
  lv=native.rows("Level",["Object","Type","Territory"])
  assert not any(o["Object"]==1054612 for o in lv.values()) and 11860973 not in lv
  assert lv[11860975]==dict(Object=0,Type=51,Territory=1191)
  audit=b.module(WORK/"sb-base/68060-intro")
  _,buf,_,_,layers=audit.area_layout(1191)
  found=[(l["name"],o["id"],o["at"]) for l in layers for o in l.get("objects",[]) if audit.local.u32(buf,o["at"])==8 and audit.local.u32(buf,o["at"]+48)==1054612]
  assert found==[("QST_KinGmi109_001",11860973,52392)],found
  r.update(layout=found,area=11860975)
 proof.append(r)
assert len(proof)==5
result=dict(enabled=False,proof=proof,rows=len(rows),sameItem=same,zeroCountFirstReward=zero)
(here/"verified.json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
print(len(rows),len(zero),len(proof))
