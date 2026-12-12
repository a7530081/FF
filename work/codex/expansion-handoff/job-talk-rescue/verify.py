from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="d869aa48"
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
 if (n,s['seq']) not in [(68119,4)]:continue
 k=qs[n];t=tc[n]
 src=json.loads(Path(f"data/story/scenes/{n}.json").read_bytes())["source"]
 path=(short.m.ARCH/src["raw"]).resolve()
 assert (short.m.ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
 raw=path.read_bytes()
 ops={a:short.u.instructions(f) for a,f in short.m.registered(raw).items()}
 tab=short.u.params(t,"QuestParams",50,"ScriptArg")


 seq=s["seq"]
 slots=[i for i in range(64) if t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==seq]

 prior,=[p for p in json.loads((HAND/"job-object-events/verified.json").read_bytes())["proof"]if p["identity"][0]==n]
 assert prior["source"]==short.m.sha256(raw).hexdigest() and prior["next"]==3
 assert not k["enabled"] and slots==[8,9,10]
 assert tab["ACTOR4"]==t["QuestListenerParams[8].Listener"]==1021775
 assert lv[6872617]==dict(Object=1021775,Territory=399,Type=8)
 assert t["TodoParams[3].ToDoLocation[0]"]==6872627 and lv[6872627]["Territory"]==399
 for i,npc in [(3,1021774),(5,1021778)]:
  z=next(x for x in k["steps"] if x["seq"]==i)
  assert z["type"]=="talk" and z["targetEnpc"][0]["enpcBaseId"]==npc
 for f in ("IsAcceptEvent","IsAnnounce"):
  v=ops[f]
  assert [v[i][3]for i in (96,99,103,110,120,126)]==["SEQ_4","ACTOR4","GetQuestUI8AL","GetQuestBitFlag8","ACTOR5","ACTOR6"]
  assert v[102][2]==v[112][2]==1
 proof.append(dict(identity=[n,seq,8,1021775,399,6872617],prior=prior,next=5))
assert len(proof)==1
import difflib
def body(p):
 lines=(HAND/p).read_text(encoding="utf8").splitlines()
 return lines[3][6:], [x[1:]+"\n" for x in lines[5:5+int(lines[4].split("+1,")[1].split()[0])]]
def render(file,lines,anchor,extra):
 index,=[i for i,x in enumerate(lines) if x.endswith(anchor+"\n")]
 after=lines[:index+1]+extra+lines[index+1:]
 return f"diff --git a/{file} b/{file}\n"+"".join(difflib.unified_diff(lines,after,"a/"+file,"b/"+file,n=1))
def tup(vals):return "("+",".join(map(str,vals))+")"

file,lines=body("job-object-events/objects.patch")
patch=render(file,lines,"QuestRules.Advance(q,p);",[
 "            if(rescueEnabled && e.Quest==68119 && e.Stage==2 && p.Seq==3)\n",
 "                p.PendingRescue=new(op.OwnerId,op.CharacterId,e.Attempt,e.Encounter,e.Quest,4,op.Id);\n"])
patch+=render(*body("job-rescue/rescue.patch"),"(68100,6,23,1021888,397,6880061),",["        "+tup(proof[0]["identity"])+",\n"])
path=HERE/"rescue.patch"
path.write_bytes(patch.encode())
def setup(tree):
 shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/AtLastDuty.cs")
 old=sum([json.loads((HAND/p/"verified.json").read_bytes())["proof"]for p in ("job-rescue","job-range-rescue")],[])
 (tree/"cases.json").write_bytes(json.dumps(old+proof).encode())
stack=[HAND/"job-quests/job-quests.patch",HAND/"job-interviews/contacts.patch",HAND/"job-single-contact/single.patch",HAND/"job-search-contact/search.patch",HAND/"job-event-groups/groups.patch",HAND/"job-object-events/objects.patch",HAND/"job-object-sets/sets.patch",HAND/"job-range-events/range.patch",HAND/"job-battle-return/return.patch",HAND/"job-mixed-contact/mixed.patch",HAND/"job-rescue/rescue.patch",HAND/"job-item-pairs/pairs.patch",HAND/"job-split-contacts/split.patch",HAND/"job-callback-contacts/contacts.patch",HAND/"job-say/say.patch",HAND/"job-lookout/look.patch",HAND/"job-single-look/single.patch",HAND/"job-item-counts/counts.patch",HAND/"job-listener-contacts/listeners.patch",HAND/"job-escort-info/escort.patch",HAND/"job-range-rescue/link.patch",HAND/"job-drop-report/drop.patch",HAND/"job-return-targets/targets.patch",HAND/"job-trade-battle/trade.patch",HAND/"job-planner-interview/interview.patch",HAND/"job-headquarters-entry/entry.patch",path]
result=driver.replay(HERE,BASE,stack,setup,["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",driver.BOOK/"quest-exp.json"])
assert result["stages"]==11
(HERE/"verified.json").write_bytes((json.dumps(dict(gaps=gaps,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
