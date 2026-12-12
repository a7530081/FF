from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="d23047c4"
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
 if (n,s['seq']) not in [(68757,1),(68801,6),(69604,2),(70389,1)]:continue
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
 assert t[f"QuestListenerParams[{slot}].Listener"]==obj
 assert len([key for key,value in tab.items() if key.startswith("EOBJECT") and value==obj])==1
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
 if n==68757:
  items=ops["GetEventItems"]
  assert [items[i][3]for i in [10,14,15,21,25,26]]==["SEQ_1","ITEM0","GetQuestUI8BH","SEQ_2","ITEM0","GetQuestUI8BH"]
  gaps.append([n,seq,"item-count-unverified",tab["ITEM0"],"UI8BH"])
  continue
 if n==68801:
  r=ops["IsTargetingPossible"]
  assert r[32][3]=="SEQ_6" and r[35]==("JMP",0,39,0) and r[39:41]==[("LOADBOOL",7,1,0),("RETURN",7,2,0)]
 assert "GetEventItems" not in ops
 rows.append("        ("+",".join(map(str,[n,seq,j,slot,obj,zone,place]))+"),")
 proof.append(dict(identity=[n,seq],slot=slot,obj=obj,zone=zone,place=place,marker=marker,pc=pc,hash=short.m.sha256(raw).hexdigest(),next=min(i["seq"]for i in k["steps"]if i["seq"]>seq)))
assert len(proof)==3 and len(gaps)==1
prev=HAND/'job-lookout'
def setup(tree):
    shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/AtLastDuty.cs")
    (tree/"cases.json").write_bytes(json.dumps(json.loads((prev/'verified.json').read_bytes())['proof']+proof).encode())
import difflib
name="src/Reimagined.Runs/JobLookout.cs"
path=HERE/"single.patch"
before=[x[1:] for x in (prev/"look.patch").read_text(encoding="utf8").splitlines(True)[5:]]
after=before.copy()
i=after.index("    ];\n")
after[i:i]=[x+"\n"for x in rows]
after=[x.replace("pair.Length!=2","pair.Length is <1 or >2").replace("if(first)p.Credited","if(first && pair.Length==2)p.Credited")for x in after]
path.write_bytes((f"diff --git a/{name} b/{name}\n"+"".join(difflib.unified_diff(before,after,"a/"+name,"b/"+name))).encode())
stack=[HAND/"job-quests/job-quests.patch",HAND/"job-interviews/contacts.patch",HAND/"job-single-contact/single.patch",HAND/"job-search-contact/search.patch",HAND/"job-event-groups/groups.patch",HAND/"job-object-events/objects.patch",HAND/"job-object-sets/sets.patch",HAND/"job-range-events/range.patch",HAND/"job-battle-return/return.patch",HAND/"job-mixed-contact/mixed.patch",HAND/"job-rescue/rescue.patch",HAND/"job-item-pairs/pairs.patch",HAND/"job-split-contacts/split.patch",HAND/"job-callback-contacts/contacts.patch",HAND/"job-say/say.patch",prev/"look.patch",path]
result=driver.replay(HERE,BASE,stack,setup,["data/jobs",driver.BOOK/"quest-exp.json"])
assert result["routes"]==5
(HERE/"verified.json").write_bytes((json.dumps(dict(gaps=gaps,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
