from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="20f0d9a2"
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
 if (n,s['seq']) not in [(68757,1),(67596,3),(70393,4)]:continue
 k=qs[n];t=tc[n]
 src=json.loads(Path(f"data/story/scenes/{n}.json").read_bytes())["source"]
 path=(short.m.ARCH/src["raw"]).resolve()
 assert (short.m.ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
 raw=path.read_bytes()
 ops={a:short.u.instructions(f) for a,f in short.m.registered(raw).items()}
 tab=short.u.params(t,"QuestParams",50,"ScriptArg")


 seq=s["seq"]
 slots=[i for i in range(64) if t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==seq]

 assert not k["enabled"]
 r=ops["getNpcTradeItemInfo"]
 trades=[]
 for i,x in enumerate(r):
  if x[0]=="GETTABLE" and str(x[3]).startswith("ITEM"):
   trades.append((r[i-7][3],tab[r[i-4][3]],tab[x[3]],r[i+1][2]))
 scenes=[int(f[-5:])for f,v in ops.items()if f.startswith("OnScene") and any(x[3]=="SetNpcTradeItem"for x in v)]
 for scene in scenes:
  calls=[x[3]for x in ops[f"OnScene{scene:05d}"] if x[0]=="SELF"]
  assert calls.index("SetNpcTradeItem")<calls.index("getNpcTradeItemInfo")<calls.index("NpcTrade")
 def fields(stage):
  v=ops["GetEventItems"]
  i,=[i for i,x in enumerate(v)if x[3]=="SEQ_"+str(stage)]
  return [(tab[x[3]],v[j+1][3])for j,x in enumerate(v)if i<j<v[i+2][2] and x[0]=="GETTABLE" and str(x[3]).startswith("ITEM")]
 step=s["todos"][0]
 pc=10+step["index"]*11
 reg=ops["IsTodoChecked"]
 assert reg[pc][3]==step["index"] and reg[pc+5][0]=="LE"
 assert short.m.registered(raw)["IsTodoChecked"].consts[reg[pc+5][2]-256]==step["qty"]
 if n==70393:
  a=ops["OnScene00041"]
  assert a[0][3]=="GetNumOfItems" and a[1][3]=="ITEM2"
  assert [short.m.registered(raw)["OnScene00041"].consts[a[i][j]-256]for i,j in [(57,2),(66,3),(68,2)]]==[8,7,6]
  assert trades==[("SEQ_FINISH",1049803,2003501,1)] and scenes==[45]
  assert fields(4)==fields("FINISH")==[(2003501,"GetQuestUI8BH"),(2003502,"GetQuestUI8BL")]
  gaps.append([n,seq,"dialogue-count-only",41,tab["ITEM2"],[8,7,6],trades,scenes])
  continue
 routes=[]
 if n==67596:
  assert step["qty"]==3 and reg[pc+2][3]=="GetQuestUI8BH"
  assert trades==[("SEQ_4",1015033,2001874,3)] and scenes==[12]
  assert tab["ENEMY0"]==t["QuestListenerParams[6].Listener"]==4812 and t["QuestListenerParams[6].ConditionValue"]==3495 and 6 in slots
  assert t["TodoParams[2].ToDoLocation[0]"]==5930929 and lv[5930929]["Territory"]==401 and lv[5930929]["Type"]==51
  routes.append([3,6,4812,401,0,2001874,3,3495])
 else:
  assert reg[pc+2][3]=="GetQuestUI8AL" and step["qty"]==1
  assert trades==[(f"SEQ_{j}",tab[f"ACTOR{j-1}"],2002579,1)for j in range(2,6)] and sorted(scenes)==[5,7,10,14]
  assert slots==[0] and tab["EOBJECT0"]==t["QuestListenerParams[0].Listener"]==2009976
  assert lv[7935038]==dict(Object=2009976,Territory=418,Type=45)
  routes.append([1,0,2009976,418,7935038,2002579,1,0])
 for label,obj,item,qty in trades:
  j=int(label[4:])
  slot,=[i for i in range(64) if t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==j and t[f"QuestListenerParams[{i}].Listener"]==obj]
  place,=[i for i,o in lv.items() if o["Object"]==obj and o["Type"]==8]
  routes.append([j,slot,obj,lv[place]["Territory"],place,item,qty,0])
 for row in routes:
  assert fields(row[0])==[(row[5],"GetQuestUI8BH")]
  assert min(i["seq"]for i in k["steps"]if i["seq"]>row[0])==row[0]+1
  rows.append("        ("+",".join(map(str,[n,*row]))+"),")
 proof.append(dict(identity=[n,seq],routes=routes,scenes=scenes,hash=short.m.sha256(raw).hexdigest()))
assert len(proof)==2 and len(gaps)==1
def setup(tree):
    shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/AtLastDuty.cs")
    (tree/"cases.json").write_bytes(json.dumps(proof).encode())
src=(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("{{ROWS}}","\n".join(rows)).rstrip().splitlines()
path=HERE/"counts.patch"
name="src/Reimagined.Runs/JobItemCounts.cs"
path.write_text("\n".join([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,
                 f"@@ -0,0 +1,{len(src)} @@",*["+"+line for line in src]])+"\n",encoding="utf8",newline="\n")
stack=[HAND/"job-quests/job-quests.patch",HAND/"job-interviews/contacts.patch",HAND/"job-single-contact/single.patch",HAND/"job-search-contact/search.patch",HAND/"job-event-groups/groups.patch",HAND/"job-object-events/objects.patch",HAND/"job-object-sets/sets.patch",HAND/"job-range-events/range.patch",HAND/"job-battle-return/return.patch",HAND/"job-mixed-contact/mixed.patch",HAND/"job-rescue/rescue.patch",HAND/"job-item-pairs/pairs.patch",HAND/"job-split-contacts/split.patch",HAND/"job-callback-contacts/contacts.patch",HAND/"job-say/say.patch",HAND/"job-lookout/look.patch",HAND/"job-single-look/single.patch",path]
result=driver.replay(HERE,BASE,stack,setup,["data/jobs",driver.BOOK/"quest-exp.json"])
assert result["routes"]==2
(HERE/"verified.json").write_bytes((json.dumps(dict(gaps=gaps,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
