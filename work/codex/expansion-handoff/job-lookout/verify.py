from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="2d5f64f1"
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
 if (n,s['seq']) not in [(68101,1),(68101,2),(70311,3),(70311,4)]:continue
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
 target,=s["targetEobj"]
 obj=target["eobjId"]
 j=seq-1
 todo,=s["todos"]
 assert not k["enabled"] and todo["index"]==j and todo["qty"]==1
 assert todo["text"]==("在〔…〕張望" if seq%2 else "在〔…〕再次張望")
 assert t[f"QuestListenerParams[{slot}].Listener"]==obj==tab["EOBJECT"+str(1-seq%2)]
 assert t[f"TodoParams[{j}].ToDoCompleteSeq"]==seq and t[f"TodoParams[{j}].ToDoQty"]==1
 marker=t[f"TodoParams[{j}].ToDoLocation[0]"]
 place,=[i for i,o in lv.items()if o["Object"]==obj and o["Type"]==45]
 zone=lv[place]["Territory"]
 assert marker==place or (lv[marker]["Type"]==51 and lv[marker]["Territory"]==zone)
 r=ops["IsTodoChecked"];pc=10+j*11
 assert r[pc]==("EQ",0,2,j) and r[pc+2][3]=="GetQuestUI8AL"
 assert r[pc+5]==("LE",1,261,5) and short.m.registered(raw)["IsTodoChecked"].consts[261-256]==1
 assert r[pc+7:pc+10]==[("LOADBOOL",5,0,1),("LOADBOOL",5,1,0),("RETURN",5,2,0)]
 g=ops["GetTodoArgs"]
 assert g[11+j*8]==("EQ",0,2,j) and g[13+j*8][3]=="GetQuestUI8AL"
 assert all(f"SEQ_{seq}" not in [x[3] for x in ops[f]] for f in ["IsAcceptEvent","IsAnnounce"])
 rows.append("        ("+",".join(map(str,[n,seq,j,slot,obj,zone,place]))+"),")
 proof.append(dict(identity=[n,seq],slot=slot,obj=obj,zone=zone,place=place,marker=marker,pc=pc,hash=short.m.sha256(raw).hexdigest(),next=min(i["seq"]for i in k["steps"]if i["seq"]>seq)))
assert len(proof)==4
def setup(tree):
    shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/AtLastDuty.cs")
    (tree/"cases.json").write_bytes(json.dumps(proof).encode())
src=(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("{{ROWS}}","\n".join(rows)).rstrip().splitlines()
path=HERE/"look.patch"
name="src/Reimagined.Runs/JobLookout.cs"
path.write_text("\n".join([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,
                 f"@@ -0,0 +1,{len(src)} @@",*["+"+line for line in src]])+"\n",encoding="utf8",newline="\n")
stack=[HAND/"job-quests/job-quests.patch",HAND/"job-interviews/contacts.patch",HAND/"job-single-contact/single.patch",HAND/"job-search-contact/search.patch",HAND/"job-event-groups/groups.patch",HAND/"job-object-events/objects.patch",HAND/"job-object-sets/sets.patch",HAND/"job-range-events/range.patch",HAND/"job-battle-return/return.patch",HAND/"job-mixed-contact/mixed.patch",HAND/"job-rescue/rescue.patch",HAND/"job-item-pairs/pairs.patch",HAND/"job-split-contacts/split.patch",HAND/"job-callback-contacts/contacts.patch",HAND/"job-say/say.patch",path]
result=driver.replay(HERE,BASE,stack,setup,["data/jobs",driver.BOOK/"quest-exp.json"])
assert result["routes"]==2
(HERE/"verified.json").write_bytes((json.dumps(dict(gaps=gaps,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
