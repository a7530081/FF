from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="803185b7"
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

 def fits(r):return len(r)>=22 and tab.get(r[3][3])==obj and r[6][2]==1 and r[7][3]=='GetQuestUI8AL' and r[14][3]=='GetQuestBitFlag8' and r[16][2]==1 and not any("ENEMY" in str(x[3]) for x in r)


 if others:continue
 slot,=[i for i in slots if t[f"QuestListenerParams[{i}].Listener"]==obj]
 if None in pc:
  assert pc==[None,None] and not t[f"QuestListenerParams[{slot}].ConditionBool"]
  gaps.append([n,seq,"missing-sequence",slot,obj]);continue
 if fits(a) and fits(b2):continue
 tags=[x[3]for x in a if str(x[3]).startswith("ENEMY")]
 if not tags:
  assert (n,seq)==(70385,7)
  gaps.append([n,seq,"companion",slot,obj]);continue
 assert len(places)==1 and not k["enabled"] and len(set(tags))==len(tags)
 zone=lv[places[0]]["Territory"]
 for r in [a,b2]:
  assert tab[r[3][3]]==obj and r[6][3]=="GetQuestBitFlag8" and r[8][2]==1
  assert [x[3]for x in r if str(x[3]).startswith("ENEMY")]==tags
  for j,key in enumerate(tags):
   i=16+13*j
   assert r[i][3]==key and r[i+1]==("EQ",0,4,7) and r[i+3]==("LOADK",7,len(tags),0)
   assert r[i+4][3]=="GetQuestUI8AL" and r[i+7]==("LT",1,8,7)
 levels=[tab[x]for x in tags]
 assert len(set(levels))==len(tags)
 assert all(lv[i]["Type"]==9 and lv[i]["Territory"]==zone and lv[i]["Object"]>0 for i in levels)
 row=[n,seq,slot,obj,zone,places[0]]
 enemies=[[p,lv[p]["Object"]] for p in levels]
 rows.append("        ("+",".join(map(str,row))+") => ["+",".join(f"({x},{y})"for x,y in enemies)+"],")
 proof.append(dict(identity=row,pc=pc,enemies=enemies,source=short.m.sha256(raw).hexdigest(),next=min(i["seq"]for i in k["steps"]if i["seq"]>seq)))
assert len(proof)==10 and len(gaps)==18 and sum(len(x["enemies"])for x in proof)==19
def setup(tree):
    shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/AtLastDuty.cs")
    (tree/"cases.json").write_bytes(json.dumps(proof).encode())
src=(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("{{ROWS}}","\n".join(rows)).rstrip().splitlines()
path=HERE/"groups.patch"
name="src/Reimagined.Runs/JobEventGroup.cs"
path.write_text("\n".join([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,
                 f"@@ -0,0 +1,{len(src)} @@",*["+"+line for line in src]])+"\n",encoding="utf8",newline="\n")
stack=[HAND/"job-quests/job-quests.patch",HAND/"job-interviews/contacts.patch",HAND/"job-single-contact/single.patch",HAND/"job-search-contact/search.patch",path]
result=driver.replay(HERE,BASE,stack,setup,["data/jobs",driver.BOOK/"quest-exp.json"])
assert result["stages"]==10
(HERE/"verified.json").write_bytes((json.dumps(dict(gaps=gaps,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
