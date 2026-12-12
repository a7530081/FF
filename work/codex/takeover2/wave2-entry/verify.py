from pathlib import Path
import sys,json
sys.path.insert(0,"work/codex/systems/solo-round2")
import native
pairs=[("WVR",13,65725,66070,2442),("MIN",16,65728,66133,2519),("FSH",18,66670,66643,2571)]
import hashlib,subprocess
if not __debug__:raise RuntimeError()
here=Path(__file__).resolve().parent
quest=native.rows("Quest",["IssuerStart","PreviousQuest[0]","ClassJobUnlock","ClassJobRequired","ClassJobCategory0","Reward[0]","ItemCountReward[0]","GilReward"],{n for _,_,a,b,_ in pairs for n in (a,b)})
classes=native.rows("ClassJob",["Abbreviation","StartingLevel","UnlockQuest"],{13,16,18})
tools=native.rows("Item",["Name","ClassJobUse","ClassJobCategory","EquipSlotCategory"],{2442,2519,2571})
out=[]
for job,j,a,b,t in pairs:
 assert classes[j]==dict(Abbreviation=job,StartingLevel=1,UnlockQuest=0)
 assert tools[t]["ClassJobUse"]==j and tools[t]["EquipSlotCategory"]==1
 p=Path("work/e27/lanes/doh-"+job+"/FINAL/doh-"+job+".patch").read_text(encoding="utf8")
 for n in [a,b]:
  part=p.split(f"+++ b/data/original-client/quests/e27-doh-{job}/{n}.json\n")[1].split("\ndiff --git ")[0]
  q=json.loads("\n".join(l[1:] for l in part.splitlines() if l.startswith("+")))
  q=q.get("quest",q)
  row=quest[n]
  scene=json.loads(Path(f"data/story/scenes/{n}.json").read_bytes())
  assert scene["questId"]==q["questId"]==n and q["name"]==scene["name"]
  assert q["issuer"]["enpcBaseId"]==row["IssuerStart"]==quest[a]["IssuerStart"]
  assert row["ClassJobUnlock"]==row["ClassJobRequired"]==0 and row["ClassJobCategory0"]==1
  assert row["PreviousQuest[0]"]==(a if n==b else 0)
  assert q["requirements"]["previous"]==([a] if n==b else [])
  assert row["GilReward"]==q["rewards"]["gil"]
  events=[(s["scene"],x["method"],x.get("condition")) for s in scene["scenes"] for x in s["steps"] if x.get("method") in ("YesNo","QuestAccepted","QuestCompleted","QuestReward")]
  if n==a:
   assert not q["rewards"]["items"] and row["Reward[0]"]==0
   assert len(events)==1 and events[0][1]=="YesNo"
  else:
   assert row["Reward[0]"]==t and row["ItemCountReward[0]"]==1
   assert q["rewards"]["items"][0]==dict(itemId=t,name=tools[t]["Name"],count=1)
   idx,yes,claim={"WVR":(1,8,15),"MIN":(1,10,17),"FSH":(2,7,18)}[job]
   cond=f"ret#{yes} == true"
   assert events[-2:]==[(idx,"QuestReward",cond),(idx,"QuestCompleted",cond+f" and ret#{claim}")]
  out.append(dict(quest=n,job=job,source=hashlib.sha256(p.encode()).hexdigest(),row=row,events=events,tool=tools[t] if n==b else None))
result=dict(enabled=False,register=[],grant=[],classes=classes,evidence=out)
lines=json.dumps(result,ensure_ascii=False,indent=2).splitlines()
name="data/original-client/quests/e27-review/guild-evidence.json"
patch=f"diff --git a/{name} b/{name}\nnew file mode 100644\n--- /dev/null\n+++ b/{name}\n@@ -0,0 +1,{len(lines)} @@\n"+"".join("+"+x+"\n" for x in lines)
subprocess.run(["git","apply","--check","--whitespace=error-all","-"],input=patch.encode(),check=True)
target=here/"evidence.patch"
if sys.argv[1:]==["--emit"]:target.write_bytes(patch.encode())
assert target.read_text(encoding="utf8")==patch
print("6 entries, 3 tools, zero grants",hashlib.sha256(patch.encode()).hexdigest())
