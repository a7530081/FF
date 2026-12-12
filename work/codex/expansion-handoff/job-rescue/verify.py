from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="fc88a9eb"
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
prior={(x["identity"][0],x["identity"][1]):x for folder in ("job-event-groups","job-range-events") for x in json.loads((HAND/folder/"verified.json").read_bytes())["proof"]}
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

 if not labels or not labels[0].startswith("救助") or others:continue

 if None in pc or (n,seq-1) not in prior:
  gaps.append([n,seq,"missing-sequence" if None in pc else "prior-not-verified"]);continue
 last=prior[n,seq-1]
 assert len(places)==1 and not k["enabled"] and last["next"]==seq
 zone=lv[places[0]]["Territory"]
 assert zone==last["identity"][4]
 slot,=[i for i in slots if t[f"QuestListenerParams[{i}].Listener"]==obj]
 for r in [a,b2]:
  assert tab[r[3][3]]==obj and r[6][2]==1 and r[7][3]=="GetQuestUI8AL"
  assert r[14][3]=="GetQuestBitFlag8" and r[16][2]==1
 row=[n,seq,slot,obj,zone,places[0]]
 rows.append("        ("+",".join(map(str,row))+"),")
 proof.append(dict(identity=row,prior=last,pc=pc,source=short.m.sha256(raw).hexdigest(),next=min(i["seq"]for i in k["steps"]if i["seq"]>seq)))
assert len(proof)==8 and len(gaps)==3
def setup(tree):
    shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/AtLastDuty.cs")
    (tree/"cases.json").write_bytes(json.dumps(proof).encode())
src=(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("{{ROWS}}","\n".join(rows)).rstrip().splitlines()
path=HERE/"rescue.patch"
name="src/Reimagined.Runs/JobRescue.cs"
path.write_text("\n".join([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,
                 f"@@ -0,0 +1,{len(src)} @@",*["+"+line for line in src]])+"\n",encoding="utf8",newline="\n")
import difflib,subprocess
def append(file,old,anchor,insert):
 assert old.count(anchor)==1
 new=old.replace(anchor,anchor+insert)
 with path.open("a",encoding="utf8",newline="\n") as f:
  f.write(f"diff --git a/{file} b/{file}\n")
  f.writelines(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+file,"b/"+file,n=2))
for source in ("job-event-groups/groups.patch","job-range-events/range.patch"):
 lines=(HAND/source).read_text(encoding="utf8").splitlines()
 append(lines[3][6:],"".join(x[1:]+"\n" for x in lines[5:]),"            QuestRules.Advance(q,p);\n","            RememberRescue(p,op,e.Attempt,e.Encounter,e.Quest);\n")
client="src/Reimagined.Runs/ClientQuests.cs"
old=subprocess.check_output(["git","show",BASE+":"+client],cwd=WORK).decode().replace("\r\n","\n")
append(client,old,"    public int AcceptJob { get; set; }\n","    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]\n    public RunService.RescueLink? PendingRescue { get; set; }\n")
stack=[HAND/"job-quests/job-quests.patch",HAND/"job-interviews/contacts.patch",HAND/"job-single-contact/single.patch",HAND/"job-search-contact/search.patch",HAND/"job-event-groups/groups.patch",HAND/"job-object-events/objects.patch",HAND/"job-object-sets/sets.patch",HAND/"job-range-events/range.patch",HAND/"job-battle-return/return.patch",HAND/"job-mixed-contact/mixed.patch",path]
result=driver.replay(HERE,BASE,stack,setup,["data/jobs",driver.BOOK/"quest-exp.json"])
assert result["stages"]==8
(HERE/"verified.json").write_bytes((json.dumps(dict(gaps=gaps,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
