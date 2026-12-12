from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="5ded06ba"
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
 if s['targetEobj'] or s['targetEnpc']:continue
 k=qs[n];t=tc[n]
 src=json.loads(Path(f"data/story/scenes/{n}.json").read_bytes())["source"]
 path=(short.m.ARCH/src["raw"]).resolve()
 assert (short.m.ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
 raw=path.read_bytes()
 ops={a:short.u.instructions(f) for a,f in short.m.registered(raw).items()}
 tab=short.u.params(t,"QuestParams",50,"ScriptArg")

 objs=[x['eobjId']for x in s['targetEobj']]
 obj=0;seq=s["seq"]
 slots=[i for i in range(64)if t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==seq]
 others=[t[f"QuestListenerParams[{i}].Listener"] for i in slots if t[f"QuestListenerParams[{i}].Listener"]>=2000000]
 labels=[a["text"] for a in s["todos"]]
 pc=[next((i for i,x in enumerate(ops.get(f,[]))if x[3]==f"SEQ_{seq}"),None)for f in ["IsAcceptEvent","IsAnnounce"]]


 def block(f,i):
  if i==None:return []
  r=ops[f]
  return r[i:r[i+2][2]] if r[i+2][0]=='JMP' else []
 a,b2=block("IsAcceptEvent",pc[0]),block("IsAnnounce",pc[1])
 def sig(r):return tuple(x[3]for x in r if x[0]=="SELF")

 if len(a)<4 or not str(a[3][3]).startswith("EVENTRANGE"):
  gaps.append([n,seq,"other-trigger"]);continue
 rng=tab[a[3][3]]
 tags=[x[3]for x in a if str(x[3]).startswith("ENEMY")]

 if n in (70388,70392):
  assert a[32][3]=="GetQuestUI8AL"
  gaps.append([n,seq,"actor-condition"]);continue
 obj=5000000
 zone=lv[rng]["Territory"]
 assert lv[rng]["Type"]==49 and lv[rng]["Object"]==obj and not k["enabled"]
 idx=s["todos"][0]["index"]
 marker=t[f"TodoParams[{idx}].ToDoLocation[0]"]
 assert lv[marker]["Territory"]==zone and lv[marker]["Type"]==51
 slot,=[i for i in slots if t[f"QuestListenerParams[{i}].Listener"]==obj and t[f"QuestListenerParams[{i}].ConditionValue"]==rng and t[f"QuestListenerParams[{i}].ConditionType"]==3]
 assert tags
 places=[rng]
 for r in [a,b2]:
  assert tab[r[3][3]]==rng and r[4]==("EQ",0,4,7)
  assert [x[3]for x in r if str(x[3]).startswith("ENEMY")]==tags
  if not tags:
   assert sig(r)==("GetQuestUI8AL","GetQuestBitFlag8") and r[6][2]==r[16][2]==1
  else:
   assert r[6][3]=="GetQuestBitFlag8" and r[8][2]==1
   for j,key in enumerate(tags):
    i=16+j*(18 if n==70394 else 13)
    assert r[i][3]==key and r[i+1]==("EQ",0,4,7) and r[i+3][2]==len(tags)
    assert r[i+4][3]=="GetQuestUI8AL"
    if n==70394:assert r[i+7][3]=="GetQuestUI8BH" and r[i+12][0]=="LT"
    else:assert r[i+7][0]=="LT"
 levels=[tab[x]for x in tags]
 assert len(set(levels))==len(tags) and all(lv[i]["Type"]==9 and lv[i]["Territory"]==zone and lv[i]["Object"]>0 for i in levels)
 row=[n,seq,slot,obj,zone,places[0],marker]
 enemies=[[p,lv[p]["Object"]] for p in levels]
 rows.append("        ("+",".join(map(str,row))+") => ["+",".join(f"({x},{y})"for x,y in enemies)+"],")
 proof.append(dict(identity=row,pc=pc,enemies=enemies,source=short.m.sha256(raw).hexdigest(),next=min(i["seq"]for i in k["steps"]if i["seq"]>seq)))
assert len(proof)==18 and len(gaps)==28
def setup(tree):
    shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/AtLastDuty.cs")
    (tree/"cases.json").write_bytes(json.dumps(proof).encode())
src=(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("{{ROWS}}","\n".join(rows)).rstrip().splitlines()
path=HERE/"range.patch"
name="src/Reimagined.Runs/JobRangeEvents.cs"
path.write_text("\n".join([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,
                 f"@@ -0,0 +1,{len(src)} @@",*["+"+line for line in src]])+"\n",encoding="utf8",newline="\n")
stack=[HAND/"job-quests/job-quests.patch",HAND/"job-interviews/contacts.patch",HAND/"job-single-contact/single.patch",HAND/"job-search-contact/search.patch",HAND/"job-event-groups/groups.patch",HAND/"job-object-events/objects.patch",HAND/"job-object-sets/sets.patch",path]
result=driver.replay(HERE,BASE,stack,setup,["data/jobs",driver.BOOK/"quest-exp.json"])
assert result["stages"]==18
(HERE/"verified.json").write_bytes((json.dumps(dict(gaps=gaps,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
