from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="f15a74a9"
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
battles={x["quest"]:x for x in json.loads((HAND/"job-battle-steps/evidence.json").read_bytes())["stages"]}
tc=short.u.native("Quest",set(qs))
seen=[]
for n,s in pairs:
 if n not in (68118,69614,69613) or s['seq']!={68118:7,69614:2,69613:7}[n]:continue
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

 if len(a)<4 or a[3][3]!="BASE_ID_TERRITORY_TYPE":continue
 prev=next(x for x in cat if x['quest']==n and x['sequence']==seq-1)
 marker=t[f'TodoParams[{s["todos"][0]["index"]}].ToDoLocation[0]']


 assert not k["enabled"] and t[f"QuestListenerParams[{slots[0]}].Listener"]==5020000
 assert lv[marker]["Type"]==51
 zone=lv[marker]["Territory"]
 extra=[t[f"QuestListenerParams[{i}].Listener"]for i in slots[1:]]
 assert extra==([2008237,2008238]if n==68118 else [1036631])
 for r in (a,b2):
  assert r[3][3]=="BASE_ID_TERRITORY_TYPE" and r[4]==("EQ",0,3,7)
  assert [tab[x[3]] for x in r[9:] if x[0]=="GETTABLE" and str(x[3]).startswith(("EOBJECT","ACTOR"))]==extra
  if r[6][3]=="OBJ_KIND_PC":
   assert r[9][3]=="GetCurrentTerritoryType" and tab[r[11][3]]==zone==971 and r[14][3]=="GetQuestBitFlag8" and r[16][2]==1
  else:assert r[6][0]=="LOADBOOL" and r[6][2]==1
 prior=next(x for x in k["steps"]if x["seq"]==seq-1)
 if n==69613:
  assert n not in battles and prior["type"]=="talk" and prior["targetEnpc"][0]["enpcBaseId"]==1036654
  assert slots==[19,20] and marker==8792120 and a[6][3]=="OBJ_KIND_PC" and a[11][3]=="TERRITORYTYPE0"
  proof.append(dict(identity=[n,seq],pc=pc,extra=extra,marker=marker,zone=zone,hash=short.m.sha256(raw).hexdigest(),next=255))
  continue
 assert (zone==156 and tab["TERRITORYTYPE1"]==156) if n==68118 else a[6][3]=="OBJ_KIND_PC"
 v=battles[n]
 assert v["sequence"]==seq-1 and prev["capabilities"]=={"battle":"guard"}
 prompt=v["prompt"]
 assert prompt["sha256"]==short.m.sha256(raw).hexdigest()
 assert tab[prompt["symbol"]]==v["content"] and ops[prompt["handler"]][prompt["promptPC"]][3]=="YesNoQuestBattle"
 branch=v["resultBranch"]
 result=ops["IsAcceptDirectorResult"]
 assert result[branch["sequencePC"]][3]==f"SEQ_{seq-1}" and result[branch["familyPC"]][3]==v["family"]
 if branch["contentPC"] is not None:assert tab[result[branch["contentPC"]][3]]==v["content"]
 target,=[x["enpcBaseId"]for x in prior["targetEnpc"]]+[x["eobjId"]for x in prior["targetEobj"]]
 route=[seq-1,target,v["scene"],v["family"],v["content"],slots[0],zone,marker]
 rows.append(f"            {n}=>("+",".join(map(json.dumps,route))+"),")
 proof.append(dict(identity=[n,seq],route=route,pc=pc,extra=extra,directZone=a[6][3]=='OBJ_KIND_PC',hash=prompt["sha256"],next=min(x["seq"]for x in k["steps"]if x["seq"]>seq)))

assert len(proof)==3 and len(rows)==2
old=HAND/"job-battle-return"
def setup(tree):
    shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/AtLastDuty.cs")
    import runpy
    protect=runpy.run_path(str(HAND/"job-battle-steps/rule.py"))["protect"]
    book=tree/"data/original-client/quests/proposals/new-job-definitions.json"
    data=json.loads(book.read_bytes())
    assert protect(data,battles) is data
    guarded=protect(data,battles,enabled=True)
    (tree/"guarded.json").write_bytes(json.dumps(guarded).encode())
    (tree/"cases.json").write_bytes(json.dumps(json.loads((old/"verified.json").read_bytes())["proof"]+[p for p in proof if "route" in p]).encode())

import difflib
lines=(old/"return.patch").read_text(encoding="utf8").splitlines()
name=lines[3][6:]
before=[x[1:]+"\n" for x in lines[5:5+int(lines[4].split("+1,")[1].split()[0])]]
after=before.copy()
i=after.index("        =>quest switch {\n")+1
after[i:i]=[x+"\n"for x in rows]
path=HERE/"targets.patch"
patch=f"diff --git a/{name} b/{name}\n"+"".join(difflib.unified_diff(before,after,"a/"+name,"b/"+name,n=1))
name="src/Reimagined.Runs/JobHeadquarters.cs"
src=(HERE/"Rule.cs.in").read_text(encoding="utf8").splitlines()
patch+="\n".join([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,
                 f"@@ -0,0 +1,{len(src)} @@",*["+"+line for line in src]])+"\n"
path.write_bytes(patch.encode())
stack=[HAND/"job-quests/job-quests.patch",HAND/"job-interviews/contacts.patch",HAND/"job-single-contact/single.patch",HAND/"job-search-contact/search.patch",HAND/"job-event-groups/groups.patch",HAND/"job-object-events/objects.patch",HAND/"job-object-sets/sets.patch",HAND/"job-range-events/range.patch",HAND/"job-battle-return/return.patch",HAND/"job-mixed-contact/mixed.patch",HAND/"job-rescue/rescue.patch",HAND/"job-item-pairs/pairs.patch",HAND/"job-split-contacts/split.patch",HAND/"job-callback-contacts/contacts.patch",HAND/"job-say/say.patch",HAND/"job-lookout/look.patch",HAND/"job-single-look/single.patch",HAND/"job-item-counts/counts.patch",HAND/"job-listener-contacts/listeners.patch",HAND/"job-escort-info/escort.patch",HAND/"job-range-rescue/link.patch",HAND/"job-drop-report/drop.patch",path]
result=driver.replay(HERE,BASE,stack,setup,["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",driver.BOOK/"quest-exp.json"])
assert result["stages"]==24
(HERE/"verified.json").write_bytes((json.dumps(dict(gaps=gaps,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
