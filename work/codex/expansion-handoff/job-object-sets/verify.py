from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="4fda46fc"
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
 if not s['targetEobj']:continue
 k=qs[n];t=tc[n]
 src=json.loads(Path(f"data/story/scenes/{n}.json").read_bytes())["source"]
 path=(short.m.ARCH/src["raw"]).resolve()
 assert (short.m.ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
 raw=path.read_bytes()
 ops={a:short.u.instructions(f) for a,f in short.m.registered(raw).items()}
 tab=short.u.params(t,"QuestParams",50,"ScriptArg")

 objs=[x['eobjId']for x in s['targetEobj']]
 obj=objs[0];seq=s["seq"]
 slots=[i for i in range(64)if t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==seq]
 others=[t[f"QuestListenerParams[{i}].Listener"] for i in slots if t[f"QuestListenerParams[{i}].Listener"]>=2000000]
 labels=[a["text"] for a in s["todos"]]
 pc=[next((i for i,x in enumerate(ops.get(f,[]))if x[3]==f"SEQ_{seq}"),None)for f in ["IsAcceptEvent","IsAnnounce"]]
 places=[i for i,o in lv.items()if o['Object']==obj and o['Type']==45]

 def block(f,i):
  if i==None:return []
  r=ops[f]
  return r[i:r[i+2][2]] if r[i+2][0]=='JMP' else []
 a,b2=block("IsAcceptEvent",pc[0]),block("IsAnnounce",pc[1])
 def sig(r):return tuple(x[3]for x in r if x[0]=="SELF")


 if len(objs)<2:continue
 def field(i,x):return t[f"QuestListenerParams[{i}]."+x]
 def enemykeys(r):return [x[3]for x in r if str(x[3]).startswith("ENEMY")]
 assert enemykeys(a)==enemykeys(b2)
 if n==70387:
  assert a[58][3]=="ENEMY0" and a[58+1][0]=="EQ"
  gaps.append([n,seq,"third-object-outcome",tab["ENEMY0"]]);continue
 assert not k["enabled"] and len(objs)==s["todos"][0]["qty"] and len(set(objs))==len(objs)
 get=ops.get("GetEventItems",[])
 items=[]
 if get:
  start=next(i for i,x in enumerate(get)if x[3]==f"SEQ_{seq}")
  items=[(tab[x[3]],get[j+1][3][8:]) for j,x in enumerate(get) if start<=j<get[start+2][2] and str(x[3]).startswith("ITEM")]
 assert len(items) in (0,1,len(objs))
 groups=[]
 for bit,o in enumerate(objs,1):
  slot,=[i for i in slots if field(i,"Listener")==o]
  place,=[i for i,v in lv.items() if v["Object"]==o and v["Type"]==45]
  z=lv[place]["Territory"]
  at,=[i for i,x in enumerate(a)if tab.get(x[3])==o]
  rg=0
  if str(a[at-13][3]).startswith("EVENTRANGE") and at>=16:
   rg=tab[a[at-13][3]]
   assert lv[rg]["Type"]==49 and lv[rg]["Territory"]==z
   assert any(field(i,"Listener")==5000000 and field(i,"ConditionValue")==rg for i in slots)
  keys=[]
  while at+13*(len(keys)+1)<len(a):
   x=a[at+13*(len(keys)+1)][3]
   if not str(x).startswith("ENEMY"):break
   keys.append(x)
  for r in (a,b2):
   assert tab[r[at][3]]==o and r[at+1]==("EQ",0,3,7)
   if keys:
    assert r[at+3][3]=="GetQuestBitFlag8" and r[at+5][2]==bit
    for j,key in enumerate(keys,1):
     p=at+13*j
     assert r[p][3]==key and r[p+3][2]==len(keys) and r[p+4][3]==r[at+17][3]
    if rg:assert r[at-9][3]==r[at+17][3] and r[at-10][2]==len(keys)
   else:
    assert r[at+3][2]==len(objs) and r[at+4][3]=="GetQuestUI8AL" and r[at+13][2]==bit
  enemies=[[tab[x],lv[tab[x]]["Object"]] for x in keys]
  assert all(lv[i]["Type"]==9 and lv[i]["Territory"]==z and base>0 for i,base in enemies)
  groups.append(dict(obj=o,slot=slot,zone=z,place=place,bit=bit,area=rg,at=at,enemies=enemies,field=a[at+17][3][8:] if keys else "UI8AL"))
 assert sum(len(g["enemies"])for g in groups)==len(enemykeys(a))
 row=[n,seq]
 def make(g):
  return 'new('+','.join(str(g[x])for x in ("obj","slot","zone","place","bit","area"))+',['+','.join(f"({p},{v})"for p,v in g["enemies"])+'])'
 rows.append(f"        ({n},{seq}) => new(["+','.join(map(make,groups))+"],["+",".join(str(x[0])for x in items)+"]),")
 proof.append(dict(identity=row,groups=groups,items=items,pc=pc,source=short.m.sha256(raw).hexdigest(),next=min(i["seq"] for i in k["steps"]if i["seq"]>seq)))
assert len(proof)==7 and len(gaps)==1
def setup(tree):
    shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/AtLastDuty.cs")
    (tree/"cases.json").write_bytes(json.dumps(proof).encode())
src=(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("{{ROWS}}","\n".join(rows)).rstrip().splitlines()
path=HERE/"sets.patch"
name="src/Reimagined.Runs/JobObjectSets.cs"
path.write_text("\n".join([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,
                 f"@@ -0,0 +1,{len(src)} @@",*["+"+line for line in src]])+"\n",encoding="utf8",newline="\n")
stack=[HAND/"job-quests/job-quests.patch",HAND/"job-interviews/contacts.patch",HAND/"job-single-contact/single.patch",HAND/"job-search-contact/search.patch",HAND/"job-event-groups/groups.patch",HAND/"job-object-events/objects.patch",path]
result=driver.replay(HERE,BASE,stack,setup,["data/jobs",driver.BOOK/"quest-exp.json"])
assert result["stages"]==7
(HERE/"verified.json").write_bytes((json.dumps(dict(gaps=gaps,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
