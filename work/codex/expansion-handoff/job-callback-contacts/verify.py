from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="a441ca0c"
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
 if (n,s['seq']) not in [(67557,2),(67557,7),(69604,3)]:continue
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

 assert len(objs)==len(places)==len(s["todos"])==s["todos"][0]["qty"]==1
 slot=slots[0]
 assert t[f"QuestListenerParams[{slot}].Listener"]==obj==tab[a[3][3]]
 assert a[:23]==b2[:23] and sig(a)==("GetQuestUI8AL","GetQuestBitFlag8")
 assert a[6]==("LOADK",7,1,0) and a[10]==("LE",0,7,8) and a[12]==("LOADBOOL",9,0,0)
 assert a[16]==("LOADK",12,1,0) and a[18]==("EQ",1,9,False)
 assert a[20:23]==[("LOADBOOL",9,0,1),("LOADBOOL",9,1,0),("RETURN",9,2,0)]
 marker=t[f"TodoParams[{s['todos'][0]['index']}].ToDoLocation[0]"]
 place,=places
 zone=lv[place]["Territory"]
 if n==67557:
  r=ops["IsActionTarget"]
  i,=[i for i,x in enumerate(r) if x[3]==f"SEQ_{seq}"]
  assert r[i+1]==("EQ",0,5,7) and r[i+3]==("JMP",0,76,0)
  assert r[76:78]==[("LOADBOOL",7,0,0),("RETURN",7,2,0)]
  assert lv[marker]["Type"]==51 and lv[marker]["Territory"]==zone
 else:
  assert marker==place and "IsActionTarget" not in ops
 excluded=[t[f"QuestListenerParams[{i}].Listener"]for i in slots[1:]]
 assert obj not in excluded
 x=[slot,obj,zone,place,1,"UI8AL",1]
 rows.append("        ("+",".join(map(json.dumps,[n,seq,*x]))+"),")
 proof.append(dict(identity=[n,seq],targets=[x],excluded=excluded,marker=marker,pc=pc,hash=short.m.sha256(raw).hexdigest(),next=min(i["seq"]for i in k["steps"]if i["seq"]>seq)))
assert len(proof)==3
prev=HAND/"job-split-contacts"
cases=json.loads((prev/"verified.json").read_bytes())["proof"]+proof
import difflib
name="src/Reimagined.Runs/JobSplitContacts.cs"
before=[x[1:] for x in (prev/"split.patch").read_text(encoding="utf8").splitlines(True)[5:]]
i=before.index("    ];\n")
after=before[:i]+[x+"\n" for x in rows]+before[i:]
path=HERE/"contacts.patch"
path.write_bytes((f"diff --git a/{name} b/{name}\n"+"".join(difflib.unified_diff(before,after,"a/"+name,"b/"+name))).encode())
def setup(tree):
    shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/AtLastDuty.cs")
    (tree/"cases.json").write_bytes(json.dumps(cases).encode())
stack=[HAND/"job-quests/job-quests.patch",HAND/"job-interviews/contacts.patch",HAND/"job-single-contact/single.patch",HAND/"job-search-contact/search.patch",HAND/"job-event-groups/groups.patch",HAND/"job-object-events/objects.patch",HAND/"job-object-sets/sets.patch",HAND/"job-range-events/range.patch",HAND/"job-battle-return/return.patch",HAND/"job-mixed-contact/mixed.patch",HAND/"job-rescue/rescue.patch",HAND/"job-item-pairs/pairs.patch",prev/"split.patch",path]
result=driver.replay(HERE,BASE,stack,setup,["data/jobs",driver.BOOK/"quest-exp.json"])
assert result["routes"]==12
(HERE/"verified.json").write_bytes((json.dumps(dict(gaps=gaps,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
