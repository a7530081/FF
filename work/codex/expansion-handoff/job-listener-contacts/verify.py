from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="ee37c203"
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
missing={(r["quest"],r["sequence"])for r in json.loads((h/"job-item-counts/stage-delta.json").read_bytes())["delta"]if r.get("gap",[""])[0]=="missing-sequence"}
for n,s in pairs:
 if (n,s['seq']) not in missing:continue
 k=qs[n];t=tc[n]
 src=json.loads(Path(f"data/story/scenes/{n}.json").read_bytes())["source"]
 path=(short.m.ARCH/src["raw"]).resolve()
 assert (short.m.ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
 raw=path.read_bytes()
 ops={a:short.u.instructions(f) for a,f in short.m.registered(raw).items()}
 tab=short.u.params(t,"QuestParams",50,"ScriptArg")


 seq=s["seq"]
 slots=[i for i in range(64) if t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==seq]

 slot,=slots
 a,=s["targetEnpc"]
 obj=a["enpcBaseId"]
 key,=[key for key,value in tab.items() if key.startswith("ACTOR") and value==obj]
 listener={key.split(".")[-1]:v for key,v in t.items()if key.startswith(f"QuestListenerParams[{slot}].")}
 assert listener["Listener"]==obj and listener["QuestUInt8A"]==1 and not k["enabled"]
 todo,=s["todos"]
 j=todo["index"]
 assert todo["qty"]==t[f"TodoParams[{j}].ToDoQty"]==1 and t[f"TodoParams[{j}].ToDoCompleteSeq"]==seq
 place,=[i for i,o in lv.items()if o["Object"]==obj and o["Type"]==8]
 zone=lv[place]["Territory"]
 marker=t[f"TodoParams[{j}].ToDoLocation[0]"]
 assert marker==place or (lv[marker]["Type"]==51 and lv[marker]["Territory"]==zone)
 for f in ("IsAcceptEvent","IsAnnounce"):
  assert all(x[3]!=f"SEQ_{seq}" for x in ops[f]) and ops[f][-3][0]=="LOADBOOL" and ops[f][-3][2]==0
 r=ops["IsTodoChecked"];pc=10+j*11
 assert r[pc]==("EQ",0,2,j) and r[pc+2][3]=="GetQuestUI8AL"
 assert r[pc+5][:2]==("LE",1) and r[pc+5][3]==5 and r[pc+5][2]>=256
 assert short.m.registered(raw)["IsTodoChecked"].consts[r[pc+5][2]-256]==1
 g=ops["GetTodoArgs"]
 ip,=[i for i,x in enumerate(g)if x==("EQ",0,2,j)]
 assert g[ip+2][3]=="GetQuestUI8AL"
 if listener["AcceptBool"] or "救助" in todo["text"]:
  gaps.append([n,seq,"escort-start" if listener["AcceptBool"] else "rescue-result",slot,obj,place])
  continue
 assert not any(v for tag,v in listener.items() if tag.endswith("Bool"))
 guards={}
 for f in ("GetConditionId","IsTargetingPossible","IsActionTarget","GetEventItems"):
  v=ops.get(f,[])
  for i,x in enumerate(v):
   if x[3]!=f"SEQ_{seq}":continue
   if f=="GetEventItems":
    assert not any(o[0]=="GETTABLE"for o in v[i+3:v[i+2][2]])
    guards[f]="no item in branch"
   else:
    assert v[i+3][0]=="JMP"
    dest=v[v[i+3][2]]
    assert dest[3]=="EVENT_STATE_NORMAL" if f=="GetConditionId" else dest[0]=="LOADBOOL" and dest[2]==int(f=="IsTargetingPossible")
    guards[f]=dest
 row=[n,seq,j,slot,obj,zone,place]
 rows.append("        ("+",".join(map(str,row)) +"),")
 proof.append(dict(identity=row,actor=key,name=a["name"],marker=marker,guards=guards,pc=[pc,ip],hash=short.m.sha256(raw).hexdigest(),next=min(i["seq"]for i in k["steps"]if i["seq"]>seq)))
assert len(proof)==14 and len(gaps)==3
def setup(tree):
    shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/AtLastDuty.cs")
    (tree/"cases.json").write_bytes(json.dumps(proof).encode())
src=(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("{{ROWS}}","\n".join(rows)).rstrip().splitlines()
path=HERE/"listeners.patch"
name="src/Reimagined.Runs/JobListenerContacts.cs"
path.write_text("\n".join([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,
                 f"@@ -0,0 +1,{len(src)} @@",*["+"+line for line in src]])+"\n",encoding="utf8",newline="\n")
stack=[HAND/"job-quests/job-quests.patch",HAND/"job-interviews/contacts.patch",HAND/"job-single-contact/single.patch",HAND/"job-search-contact/search.patch",HAND/"job-event-groups/groups.patch",HAND/"job-object-events/objects.patch",HAND/"job-object-sets/sets.patch",HAND/"job-range-events/range.patch",HAND/"job-battle-return/return.patch",HAND/"job-mixed-contact/mixed.patch",HAND/"job-rescue/rescue.patch",HAND/"job-item-pairs/pairs.patch",HAND/"job-split-contacts/split.patch",HAND/"job-callback-contacts/contacts.patch",HAND/"job-say/say.patch",HAND/"job-lookout/look.patch",HAND/"job-single-look/single.patch",HAND/"job-item-counts/counts.patch",path]
result=driver.replay(HERE,BASE,stack,setup,["data/jobs",driver.BOOK/"quest-exp.json"])
assert result["routes"]==14
(HERE/"verified.json").write_bytes((json.dumps(dict(gaps=gaps,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
