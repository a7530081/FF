"""Cross-check two-step main proposals with TC rows and script bytecode. Never execute source materials."""
from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
h=HERE.parent
w=h.parent
sys.path.insert(0,str(h/'duty-batch'))
import verify as b
read=b.read
a=b.module(h/'quest-reward-quality-audit')
q={k:v[1] for k,v in a.proposals().items()}
import gzip
m=b.module(w/'sb-base/68005-intro')
u=m.u
def sources(nums):
 tc=u.native("Quest",set(nums))
 seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
 meta=read(h/"objective-args/sources.json")
 with gzip.open(m.c.branch.ROUTES,"rt",encoding="utf8") as fd:
  refs={r["quest_id"]:(i,r) for i,s in enumerate(fd,1) if (r:=json.loads(s))["quest_id"] in tc}
 for n in nums:
  t=tc[n]; k=q[n]; line,ref=refs[n]
  src=meta[str(n)]
  path=(m.ARCH/src["raw"]).resolve()
  assert (m.ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
  raw=path.read_bytes()
  assert m.sha256(raw).hexdigest()==src["sha256"] in ref["callback_source_hashes"]
  fs=m.registered(raw)
  ops={k:u.instructions(f) for k,f in fs.items()}
  tab=u.params(t,"QuestParams",50,"ScriptArg")
  yield n,t,k,line,ref,ops,tab,seqs,src["sha256"]

def verify():
 assert len(q)==737
 duties={r["quest"] for r in read(h/"duty-service/scope.json")}
 ids=[n for n,k in q.items() if len(k["steps"])==2]
 assert len(duties)==62 and len(ids)==16 and not duties.intersection(ids)
 lv=u.native("Level",{q[n][key]["levelRow"] for key in ("issuer","receiver") for n in ids})
 dispatch=read(h/"final-dispatch/verified.json")["groups"]
 rows=[]
 for n,t,k,line,ref,ops,tab,seqs,digest in sources(ids):
  assert not k["enabled"] and seqs["SEQ_FINISH"]==255
  assert t["Name"]==ref["name_tc"]==k["name"] and t["GilReward"]==k["rewards"]["gil"]
  assert [(x["seq"],x["type"]) for x in k["steps"]]==[(0,"accept"),(255,"report")]
  prior=[v for key,v in t.items() if key.startswith("PreviousQuest[") and v]
  assert prior==k["requirements"]["previous"]
  target=t["TargetEnd"]
  def endpoint(key,actor,row,kind):
   r=lv[row]
   p=k[key]
   assert r["Object"]==p["enpcBaseId"]==actor and r["Type"]==kind
   assert p["levelRow"]==row and p["territoryId"]==r["Territory"]
   assert all(abs(p["position"][i]-r[axis])<0.0011 for i,axis in enumerate("XYZ"))
   return dict(base=actor,level=row,area=r["Territory"],kind=kind)
  start=endpoint("issuer",t["IssuerStart"],t["IssuerLocation"],8)
  finish=endpoint("receiver",target,t["TodoParams[0].ToDoLocation[0]"],45 if n==67204 else 8)
  slots=[i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==target]
  assert len(slots)==1
  slot=slots[0]
  assert t[f"QuestListenerParams[{slot}].ActorSpawnSeq"]==255
  assert [(r["slot"],r["actor_spawn_seq"]) for r in ref['raw_listeners'] if r["listener_raw"]==target]==[(slot,255)]
  cb=ops.get("IsAcceptEvent",[])
  keys=[(i,r[3]) for i,r in enumerate(cb) if r[0]=="GETTABLE" and (r[3]=="SEQ_FINISH" or tab.get(r[3])==target)]
  if n in (67204,69298,70062):
   assert not keys and not cb and n in dispatch["absent"]
  else:
   assert n in dispatch["branch"] and keys[0][1]=="SEQ_FINISH" and tab[keys[1][1]]==target
  role={}
  movies=[]
  for name,code in ops.items():
   if not name.startswith("OnScene"):continue
   scene=int(name[-2:])
   for i,r in enumerate(code):
    if r[0]!="SELF":continue
    if r[3] in ("QuestAccepted","QuestReward","QuestCompleted"):
     assert r[3] not in role
     role[r[3]]=[scene,i]
    if r[3]=="PlayCutScene":
     arg=code[i+1]
     assert arg[0]=="GETTABLE" and arg[3] in tab
     movies.append([scene,i,tab[arg[3]]])
  assert len(role)==3
  pay,end=role["QuestReward"],role["QuestCompleted"]
  assert (pay[0]!=end[0])==(n==67204)
  assert pay<end
  rows.append(dict(id=n,name=k["name"],r10Line=line,sha256=digest,prior=prior,start=start,finish=finish,
       slot=slot,callbackReads=keys,calls=role,cutsceneReads=movies,gil=t["GilReward"],
       choiceCount=len(k["rewards"]["optionalItems"]),live=False,enabled=False))
 assert len(rows)==16
 return rows

def main():
 rows=verify()
 lines=["# 僅有接取與回報兩段的 16 件主線","","三欄動作均為場景／零起算指令位置。過場只列直接呼叫引數，排列不證明執行順序。交件欄為區域、對象、實例及監聽槽。完整來源、前置與接取端見 [verified.json](verified.json)。","","|任務|受理|領獎|完成|交件|過場參照|R10 列|","|---|---|---|---|---|---|---:|"]
 for r in rows:
  f=r["finish"]
  scene=["／".join(map(str,r["calls"][k])) for k in ("QuestAccepted","QuestReward","QuestCompleted")]
  label=f'{f["area"]}、{f["base"]}、{f["level"]}、{r["slot"]}'
  lines.append("|"+"|".join([str(r["id"])+" "+r["name"],*scene,label,"、".join(str(x[2]) for x in r["cutsceneReads"]) or "無直接呼叫",str(r["r10Line"])])+"|")
 (HERE/"routes.md").write_text("\n".join(lines)+"\n",encoding="utf8",newline="\n")
 (HERE/"verified.json").write_text(json.dumps(dict(live=False,enabled=False,rows=rows),ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
 print(dict(rows=len(rows),calls=sum(len(r["calls"]) for r in rows),movies=sum(len(r["cutsceneReads"]) for r in rows),absent=[r["id"] for r in rows if not r["callbackReads"]]))

if __name__=="__main__":
 if not __debug__:raise RuntimeError("assertions required")
 main()
