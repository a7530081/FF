from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="555e91cb"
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
audit=b.module(WORK/"sb-base/68060-intro")
cache={}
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

 def classify():
  if others:return "other-event"
  if None in pc:return "missing-sequence"
  if not fits(a) or not fits(b2):return "different-condition"
  if any(x[3]==f"SEQ_{seq}"for x in ops.get("IsAcceptDirectorResult",[])):return "director"
  if len(labels)!=1 or len(places)!=1 or s["targetEnpc"][0]["levelRow"] is not None:return "different"
  return None
 reason=classify()
 if reason:continue
 assert not k["enabled"] and s["todos"][0]["qty"]==1 and not s["kills"]
 for r,start in zip([a,b2],pc):
  assert r[4]==("EQ",0,3,7) and r[6]==("LOADK",7,1,0)
  assert r[10]==("LE",0,7,8) and r[11][2]==start+14
  assert r[16]==("LOADK",12,1,0) and r[18]==("EQ",1,9,False)
  assert r[19][2]==start+21 and r[22]==("RETURN",9,2,0)
 slot,=[i for i in slots if t[f"QuestListenerParams[{i}].Listener"]==obj]
 zone=lv[places[0]]["Territory"]
 idx=s["todos"][0]["index"]
 marker=t[f"TodoParams[{idx}].ToDoLocation[0]"]
 assert t[f"TodoParams[{idx}].ToDoCompleteSeq"]==seq

 z=lv[places[0]]["Territory"]
 if z not in cache:
  _,buf,_,_,layers=audit.area_layout(z)
  cache[z]=[(l["name"],o["id"],o["at"],audit.local.u32(buf,o["at"]+48))for l in layers for o in l.get("objects",[])if audit.local.u32(buf,o["at"])==8]
 found=[x for x in cache[z]if x[1]==places[0] and x[3]==obj]
 entries=short.u.native("Level",{marker,places[0]})
 m,v=entries[marker],entries[places[0]]
 dist=((m['X']-v['X'])**2+(m['Z']-v['Z'])**2)**.5

 assert m["Map"]==v["Map"] and m["Territory"]==zone and m["Type"]==51 and m["Object"]==0
 assert len(found)==1 and found[0][0].startswith("QST_")
 if "尋找" not in labels[0] and not labels[0].endswith(("會合","對話")):
  gaps.append([n,seq,"other-effect",marker,found[0]]);continue
 row=[n,seq,slot,obj,zone,places[0],marker]
 rows.append("        ("+",".join(map(str,row))+"),")
 proof.append(dict(identity=row,pc=pc,layout=found[0],horizontal=round(dist,3),source=short.m.sha256(raw).hexdigest(),next=min(i["seq"] for i in k["steps"]if i["seq"]>seq)))
assert len(proof)==14 and len(gaps)==3
def setup(tree):
    shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/AtLastDuty.cs")
    (tree/"cases.json").write_bytes(json.dumps(proof).encode())
src=(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("{{ROWS}}","\n".join(rows)).rstrip().splitlines()
path=HERE/"search.patch"
name="src/Reimagined.Runs/JobSearch.cs"
path.write_text("\n".join([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,
                 f"@@ -0,0 +1,{len(src)} @@",*["+"+line for line in src]])+"\n",encoding="utf8",newline="\n")
stack=[HAND/"job-quests/job-quests.patch",HAND/"job-interviews/contacts.patch",HAND/"job-single-contact/single.patch",path]
result=driver.replay(HERE,BASE,stack,setup,["data/jobs",driver.BOOK/"quest-exp.json"])
assert result["credited"]==len(proof)
(HERE/"verified.json").write_bytes((json.dumps(dict(gaps=gaps,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
