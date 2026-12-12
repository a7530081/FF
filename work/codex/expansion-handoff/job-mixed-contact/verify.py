from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="e300a5a8"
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
 if len(s['targetEnpc'])!=1 or n==67589:continue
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

 if not others:continue

 if n in (67560,69609,70385):
  gaps.append([n,seq,{67560:"rescue-object",69609:"territory-and-actor",70385:"escort-effects"}[n]])
  continue
 assert not k["enabled"] and len(places)==1
 zone=lv[places[0]]["Territory"]
 marker=t[f'TodoParams[{s["todos"][0]["index"]}].ToDoLocation[0]']
 assert lv[marker]["Territory"]==zone and (marker==places[0] or lv[marker]["Type"]==51)
 slot,=[i for i in slots if t[f"QuestListenerParams[{i}].Listener"]==obj]
 side=[o for o in others if 2000000<=o<3000000]
 assert side
 for o in side:
  for r,val in [(a,1),(b2,0)]:
   at,=[i for i,x in enumerate(r)if tab.get(x[3])==o]
   assert r[at+3]==("LOADBOOL",7,val,0) and r[at+4][0]=="RETURN"
 tags=[x[3]for x in a if str(x[3]).startswith("ENEMY")]
 rg=tab[a[3][3]] if str(a[3][3]).startswith("EVENTRANGE") else 0
 if rg:
  assert lv[rg]==dict(Object=5000000,Territory=zone,Type=49)
  assert any(t[f"QuestListenerParams[{i}].Listener"]==5000000 and t[f"QuestListenerParams[{i}].ConditionValue"]==rg for i in slots)
 for r in [a,b2]:
  at=16 if rg else 3
  assert tab[r[at][3]]==obj and r[at+1]==("EQ",0,3,7)
  if rg:assert tab[r[3][3]]==rg and r[6][2]==len(tags) and r[7][3]=="GetQuestUI8AL"
  if tags:
   assert r[at+3][3]=="GetQuestBitFlag8" and r[at+5][2]==1
   for j,tag in enumerate(tags,1):
    ip=at+13*j
    assert r[ip][3]==tag and r[ip+3][2]==len(tags) and r[ip+4][3]=="GetQuestUI8AL"
  else:assert r[7][3]=="GetQuestUI8AL" and r[14][3]=="GetQuestBitFlag8" and r[6][2]==r[16][2]==1
 levels=[tab[x]for x in tags]
 assert all(lv[i]["Type"]==9 and lv[i]["Territory"]==zone for i in levels)
 row=[n,seq,slot,obj,zone,places[0],marker,rg]
 enemies=[[p,lv[p]["Object"]] for p in levels]
 rows.append("        ("+",".join(map(str,row))+") => ["+",".join(f"({x},{y})"for x,y in enemies)+"],")
 proof.append(dict(identity=row,side=side,pc=pc,enemies=enemies,source=short.m.sha256(raw).hexdigest(),next=min(i["seq"]for i in k["steps"]if i["seq"]>seq)))
assert len(proof)==9 and len(gaps)==3
def setup(tree):
    shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/AtLastDuty.cs")
    (tree/"cases.json").write_bytes(json.dumps(proof).encode())
src=(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("{{ROWS}}","\n".join(rows)).rstrip().splitlines()
path=HERE/"mixed.patch"
name="src/Reimagined.Runs/JobMixedContact.cs"
path.write_text("\n".join([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,
                 f"@@ -0,0 +1,{len(src)} @@",*["+"+line for line in src]])+"\n",encoding="utf8",newline="\n")
stack=[HAND/"job-quests/job-quests.patch",HAND/"job-interviews/contacts.patch",HAND/"job-single-contact/single.patch",HAND/"job-search-contact/search.patch",HAND/"job-event-groups/groups.patch",HAND/"job-object-events/objects.patch",HAND/"job-object-sets/sets.patch",HAND/"job-range-events/range.patch",HAND/"job-battle-return/return.patch",path]
result=driver.replay(HERE,BASE,stack,setup,["data/jobs",driver.BOOK/"quest-exp.json"])
assert result["stages"]==9
(HERE/"verified.json").write_bytes((json.dumps(dict(gaps=gaps,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
