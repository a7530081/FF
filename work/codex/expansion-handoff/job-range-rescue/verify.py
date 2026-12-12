from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="dcd66b07"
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
 if (n,s['seq']) not in [(68099,4),(70388,5)]:continue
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
 def field(i,key):return t[f"QuestListenerParams[{i}].{key}"]
 zone=lv[tab["EVENTRANGE0"]]["Territory"]
 trigger,=[i for i in slots if field(i,"Listener")==5000000]
 assert field(trigger,"ConditionValue")==tab["EVENTRANGE0"] and lv[tab["EVENTRANGE0"]]["Type"]==49
 marker=t[f"TodoParams[{seq-1}].ToDoLocation[0]"]
 assert lv[marker]["Territory"]==zone
 enemies=[]
 for i in slots:
  if field(i,"QuestUInt8A")!=5:continue
  pos=field(i,"ConditionValue")
  assert tab["ENEMY"+str(len(enemies))]==pos
  base=field(i,"Listener")
  assert lv[pos]==dict(Object=base,Territory=zone,Type=9)
  enemies.append([pos,base])
 assert len(enemies)==s["todos"][0]["qty"]==(3 if n==68099 else 1)
 for j,qty in [(seq-1,len(enemies)),(seq,1)]:
  pc=10+11*j
  v=ops["IsTodoChecked"]
  assert v[pc]==("EQ",0,2,j) and v[pc+2][3]=="GetQuestUI8AL" and v[pc+5][0]=="LE"
  assert short.m.registered(raw)["IsTodoChecked"].consts[v[pc+5][2]-256]==qty
 prior=[n,seq,trigger,5000000,zone,tab["EVENTRANGE0"],marker]
 rescue=next(x for x in k["steps"]if x["seq"]==seq+1)
 assert "救助" in rescue["todos"][0]["text"] and rescue["type"]=="unresolved"
 slot,=[i for i in range(64)if field(i,"ActorSpawnSeq")==seq+1]
 obj=field(slot,"Listener")
 assert obj==rescue["targetEnpc"][0]["enpcBaseId"] and any(field(i,"Listener")==obj for i in slots)
 place=t[f"TodoParams[{seq}].ToDoLocation[0]"]
 assert lv[place]==dict(Object=obj,Territory=zone,Type=8)
 if n==70388:
  v=ops["IsAcceptEvent"]
  assert [v[i][3] for i in (137,140,143,153,157,166,169,178)]==["SEQ_5","EVENTRANGE0","GetQuestBitFlag8","ENEMY0","GetQuestUI8AL","ACTOR4","GetQuestUI8AL","ACTOR5"]
  assert v[145][2]==v[156][2]==1 and v[172]==("LT",1,7,263) and short.m.registered(raw)["IsAcceptEvent"].consts[7]==1
  assert tab["ACTOR4"]==1046398 and tab["ACTOR5"]==obj
 row=[n,seq+1,slot,obj,zone,place]
 proof.append(dict(identity=row,prior=dict(identity=prior,enemies=enemies),source=short.m.sha256(raw).hexdigest(),next=min(i["seq"]for i in k["steps"]if i["seq"]>seq+1)))
assert len(proof)==2
import difflib
def body(p):
 lines=(HAND/p).read_text(encoding="utf8").splitlines()
 return lines[3][6:], [x[1:]+"\n" for x in lines[5:5+int(lines[4].split("+1,")[1].split()[0])]]
def render(file,lines,anchor,extra):
 index,=[i for i,x in enumerate(lines) if x.endswith(anchor+"\n")]
 after=lines[:index+1]+extra+lines[index+1:]
 return f"diff --git a/{file} b/{file}\n"+"".join(difflib.unified_diff(lines,after,"a/"+file,"b/"+file,n=1))
def tup(vals):return "("+",".join(map(str,vals))+")"
def entry(p):return "        "+tup(p["prior"]["identity"])+" => ["+",".join(map(tup,p["prior"]["enemies"]))+"],\n"
file,lines=body("job-range-events/range.patch")
assert entry(proof[0]) in lines and entry(proof[1]) not in lines
patch=render(file,lines," switch {",[entry(proof[1])])
patch+=render(*body("job-rescue/rescue.patch"),"RescueTargets=[",["        "+tup(p["identity"])+",\n" for p in proof])
path=HERE/"link.patch"
path.write_bytes(patch.encode())
def setup(tree):
    shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/AtLastDuty.cs")
    old=json.loads((HAND/"job-rescue/verified.json").read_bytes())["proof"]
    (tree/"cases.json").write_bytes(json.dumps(old+proof).encode())
stack=[HAND/"job-quests/job-quests.patch",HAND/"job-interviews/contacts.patch",HAND/"job-single-contact/single.patch",HAND/"job-search-contact/search.patch",HAND/"job-event-groups/groups.patch",HAND/"job-object-events/objects.patch",HAND/"job-object-sets/sets.patch",HAND/"job-range-events/range.patch",HAND/"job-battle-return/return.patch",HAND/"job-mixed-contact/mixed.patch",HAND/"job-rescue/rescue.patch",HAND/"job-item-pairs/pairs.patch",HAND/"job-split-contacts/split.patch",HAND/"job-callback-contacts/contacts.patch",HAND/"job-say/say.patch",HAND/"job-lookout/look.patch",HAND/"job-single-look/single.patch",HAND/"job-item-counts/counts.patch",HAND/"job-listener-contacts/listeners.patch",HAND/"job-escort-info/escort.patch",path]
result=driver.replay(HERE,BASE,stack,setup,["data/jobs",driver.BOOK/"quest-exp.json"])
assert result["stages"]==10
(HERE/"verified.json").write_bytes((json.dumps(dict(gaps=gaps,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
