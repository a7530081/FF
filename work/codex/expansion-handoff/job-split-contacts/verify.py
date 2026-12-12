from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="bc6a1a4b"
if not __debug__:raise RuntimeError()
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import driver
short=b.module(HAND/"short-main")
sys.path.insert(0,str(WORK/'systems/solo-round2'))
import native
lv=native.rows('Level',['Object','Territory','Type'])
w=WORK
h=HAND
proof=[]
rows=[]
ids=[67645,67232,67646,67589,67659,67548]
qs={q["questId"]:q for q in json.loads("\n".join(l[1:]for l in (h/"job-quests/job-quests.patch").read_text(encoding="utf8").splitlines()[5:] if l.startswith("+")))["quests"]}
cat=json.loads((HAND/"job-stage-catalog/catalog.json").read_bytes())
todo=[r for r in cat if r['type']=='unresolved' and not r['capabilities']]
pairs=[(r['quest'],next(s for s in qs[r["quest"]]["steps"]if s["seq"]==r["sequence"]))for r in todo]
gaps=[]
tc=short.u.native("Quest",set(qs))
seen=[]
for n,s in pairs:
 if (n,s['seq']) not in [(67552,3),(67560,7),(70310,2),(70310,3),(70310,4)]:continue
 k=qs[n];t=tc[n]
 src=json.loads(Path(f"data/story/scenes/{n}.json").read_bytes())["source"]
 path=(short.m.ARCH/src["raw"]).resolve()
 assert (short.m.ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
 raw=path.read_bytes()
 ops={a:short.u.instructions(f) for a,f in short.m.registered(raw).items()}
 tab=short.u.params(t,"QuestParams",50,"ScriptArg")

 objs=[x["enpcBaseId"]for x in s['targetEnpc']]
 obj=objs[0];seq=s["seq"]
 slots=[i for i in range(64)if t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==seq]
 others=[t[f"QuestListenerParams[{i}].Listener"] for i in slots if t[f"QuestListenerParams[{i}].Listener"]>=2000000]
 labels=[a["text"] for a in s["todos"]]
 pc=[next((i for i,x in enumerate(ops.get(f,[]))if x[3]==f"SEQ_{seq}"),None)for f in ["IsAcceptEvent","IsAnnounce"]]
 places=[i for i,o in lv.items()if o['Object']==obj and o['Type']==8]

 def block(f,i):
  if i==None:return []
  r=ops[f]
  return r[i:r[i+2][2]] if r[i+2][0]=='JMP' else []
 a,b2=block("IsAcceptEvent",pc[0]),block("IsAnnounce",pc[1])
 def sig(r):return tuple(x[3]for x in r if x[0]=="SELF")

 assert not k["enabled"]
 count={(67552,3):3,(67560,7):1,(70310,2):1,(70310,3):2,(70310,4):1}[n,seq]
 assert sum(x["qty"] for x in s["todos"])==count
 if n==70310:
  assert tab["ACTOR3"]==1045584
  q=ops["IsQualified"]
  assert [q[i][3]for i in (17,20,23,26,27,37,40,43,44)]==["SEQ_3","ACTOR4","ACTOR5","IsQuestEffect","EFFECT0","SEQ_4","ACTOR6","IsQuestEffect","EFFECT0"]
  assert q[29][2]==q[46][2]==1
 targets=[]
 for j,obj in enumerate(objs[:count]):
  at=3+21*j
  ip=3+6*j
  assert tab[b2[at][3]]==tab[a[ip][3]]==obj
  field=b2[at+4][3][8:]
  limit=b2[at+3][2]
  assert b2[at+11][3]=="GetQuestBitFlag8" and b2[at+13][2]==j+1
  assert (field,limit)==(("UI8BH",1)if n==67552 and j==0 else ("UI8AL",2 if count>1 else 1))
  slot,=[i for i in slots if t[f"QuestListenerParams[{i}].Listener"]==obj]
  place,=[i for i,o in lv.items()if o["Type"]==8 and o["Object"]==obj]
  idx=s["todos"][int(n==67552 and j>0)]["index"]
  marker=t[f"TodoParams[{idx}].ToDoLocation[{j if n!=67552 else max(0,j-1)}]"]
  assert marker==place or (n==67552 and lv[marker]["Type"]==51 and lv[marker]["Territory"]==lv[place]["Territory"])
  x=[slot,obj,lv[place]["Territory"],place,j+1,field,limit]
  targets.append(x)
  rows.append("        ("+",".join(map(json.dumps,[n,seq,*x]))+"),")
 if len(objs)>count:
  assert len(objs)==count+1 and objs[-1]==(1015185 if n==67560 else 1045584)
  at,=[i for i,x in enumerate(b2) if tab.get(x[3])==objs[-1]]
  assert b2[at+5][0]=="RETURN" and b2[at+5][2]==3
 proof.append(dict(identity=[n,seq],targets=targets,excluded=objs[count:],pc=pc,hash=short.m.sha256(raw).hexdigest(),next=min(i["seq"]for i in k["steps"]if i["seq"]>seq)))
assert len(proof)==5
def setup(tree):
    shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/AtLastDuty.cs")
    (tree/"cases.json").write_bytes(json.dumps(proof).encode())
src=(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("{{ROWS}}","\n".join(rows)).rstrip().splitlines()
path=HERE/"split.patch"
name="src/Reimagined.Runs/JobSplitContacts.cs"
path.write_text("\n".join([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,
                 f"@@ -0,0 +1,{len(src)} @@",*["+"+line for line in src]])+"\n",encoding="utf8",newline="\n")
stack=[HAND/"job-quests/job-quests.patch",HAND/"job-interviews/contacts.patch",HAND/"job-single-contact/single.patch",HAND/"job-search-contact/search.patch",HAND/"job-event-groups/groups.patch",HAND/"job-object-events/objects.patch",HAND/"job-object-sets/sets.patch",HAND/"job-range-events/range.patch",HAND/"job-battle-return/return.patch",HAND/"job-mixed-contact/mixed.patch",HAND/"job-rescue/rescue.patch",HAND/"job-item-pairs/pairs.patch",path]
result=driver.replay(HERE,BASE,stack,setup,["data/jobs",driver.BOOK/"quest-exp.json"])
assert result["routes"]==9
(HERE/"verified.json").write_bytes((json.dumps(dict(gaps=gaps,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
