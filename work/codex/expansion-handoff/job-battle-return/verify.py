from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="e2509a87"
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

 if len(a)<4 or a[3][3]!="BASE_ID_TERRITORY_TYPE":continue
 prev=next(x for x in cat if x['quest']==n and x['sequence']==seq-1)
 marker=t[f'TodoParams[{s["todos"][0]["index"]}].ToDoLocation[0]']

 excluded={69613:"no-prior-battle",68098:"item-and-battle",68118:"extra-objects",69614:"additional-actor"}
 if n in excluded:
  gaps.append([n,seq,excluded[n]]);continue
 assert not k["enabled"] and len(slots)==1 and others==[5020000] and lv[marker]["Type"]==51
 zone=lv[marker]["Territory"]
 v=battles[n]
 assert v["sequence"]==seq-1 and prev["capabilities"]=={"battle":"guard"}
 prompt=v["prompt"]
 assert prompt["sha256"]==short.m.sha256(raw).hexdigest()
 assert tab[prompt["symbol"]]==v["content"] and ops[prompt["handler"]][prompt["promptPC"]][3]=="YesNoQuestBattle"
 branch=v["resultBranch"]
 result=ops["IsAcceptDirectorResult"]
 assert result[branch["sequencePC"]][3]==f"SEQ_{seq-1}" and result[branch["familyPC"]][3]==v["family"]
 if branch["contentPC"] is not None:assert tab[result[branch["contentPC"]][3]]==v["content"]
 for r in (a,b2):
  assert r[3][3]=="BASE_ID_TERRITORY_TYPE" and r[4]==("EQ",0,3,7)
  if len(r)>9:
   assert r[6][3]=="OBJ_KIND_PC" and tab[r[11][3]]==zone and r[14][3]=="GetQuestBitFlag8" and r[16][2]==1
  else:assert r[6][0]=="LOADBOOL" and r[6][2]==1
 prior=next(x for x in k["steps"] if x["seq"]==seq-1)
 target,=[x["enpcBaseId"]for x in prior["targetEnpc"]]+[x["eobjId"]for x in prior["targetEobj"]]
 route=[seq-1,target,v["scene"],v["family"],v["content"],slots[0],zone,marker]
 rows.append(f"            {n}=>("+",".join(map(json.dumps,route))+"),")
 proof.append(dict(identity=[n,seq],route=route,pc=pc,directZone=len(a)>9,hash=prompt["sha256"],next=min(x["seq"]for x in k["steps"]if x["seq"]>seq)))
assert len(proof)==21 and len(gaps)==4
def setup(tree):
    shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/AtLastDuty.cs")
    import runpy
    protect=runpy.run_path(str(HAND/"job-battle-steps/rule.py"))["protect"]
    book=tree/"data/original-client/quests/proposals/new-job-definitions.json"
    data=json.loads(book.read_bytes())
    assert protect(data,battles) is data
    guarded=protect(data,battles,enabled=True)
    (tree/"guarded.json").write_bytes(json.dumps(guarded).encode())
    (tree/"cases.json").write_bytes(json.dumps(proof).encode())
src=(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("{{ROWS}}","\n".join(rows)).rstrip().splitlines()
path=HERE/"return.patch"
name="src/Reimagined.Runs/JobBattleReturn.cs"
path.write_text("\n".join([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,
                 f"@@ -0,0 +1,{len(src)} @@",*["+"+line for line in src]])+"\n",encoding="utf8",newline="\n")
import subprocess,difflib
client="src/Reimagined.Runs/ClientQuests.cs"
old=subprocess.check_output(["git","show",BASE+":"+client],cwd=WORK).decode().replace("\r\n","\n")
anchor="public sealed class QuestProgress\n{\n"
assert old.count(anchor)==1
new=old.replace(anchor,anchor+"    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]\n    public RunService.JobWin? PendingJobWin { get; set; }\n")
with path.open("a",encoding="utf8",newline="\n") as f:
 f.write(f"diff --git a/{client} b/{client}\n")
 f.writelines(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+client,"b/"+client))
stack=[HAND/"job-quests/job-quests.patch",HAND/"job-interviews/contacts.patch",HAND/"job-single-contact/single.patch",HAND/"job-search-contact/search.patch",HAND/"job-event-groups/groups.patch",HAND/"job-object-events/objects.patch",HAND/"job-object-sets/sets.patch",HAND/"job-range-events/range.patch",path]
result=driver.replay(HERE,BASE,stack,setup,["data/jobs",driver.BOOK/"quest-exp.json"])
assert result["stages"]==21
(HERE/"verified.json").write_bytes((json.dumps(dict(gaps=gaps,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
