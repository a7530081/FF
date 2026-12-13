from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="0ff9905e"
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
qs={q["questId"]:q for q in json.loads("\n".join(l[1:]for l in (h/"job-quests/job-quests.patch").read_text(encoding="utf8").splitlines()[5:] if l.startswith("+")))["quests"]}
gaps=[]
tc=short.u.native("Quest",set(qs))
allst=json.loads((h/"job-coverage/stages.json").read_bytes())["stages"]
by={(x["quest"],x["sequence"]):x for x in allst}
battles={x["quest"]:x for x in json.loads((h/"job-battle-steps/evidence.json").read_bytes())["stages"]}

import runpy
folder=h/"job-emote-locations"

selected=[]
def evidence(name):return json.loads((h/name/"verified.json").read_bytes())["proof"]




import difflib
import json,subprocess
from pathlib import Path
bundle={};audit={}
def pinned(name):
 return subprocess.check_output(["git","show",BASE+":"+name],cwd=WORK)
def readfile(j,name):
 path="work/e27/lanes/kit-"+j+"/"+{"RPR":"rpr-kit.patch","SGE":"kit-sge.patch","VPR":"kit-VPR.patch","PCT":"kit-PCT.patch","GNB":"kit-GNB.patch","DNC":"kit-DNC.patch","AST":"kit-AST.patch","SAM":"kit-SAM.patch","DRK":"01-kit-drk.patch","MCH":"kit-MCH.patch","RDM":"kit-RDM.patch"}[j]
 lines=pinned(path).decode("utf8").splitlines()
 i=lines.index("+++ b/data/jobs/e28-kits/"+j+"/"+name)
 assert lines[i+1].startswith("@@ -0,0 ")
 count=int(lines[i+1].split("+1,")[1].split(" ")[0])
 chunk=lines[i+2:i+2+count]
 assert len(chunk)==count and all(x.startswith("+")for x in chunk)
 return json.loads("\n".join(x[1:] for x in chunk))
files={"AST":["astrologian.json","ast.json","ast.kit.json"],"SAM":["catalog.sam.json","curated/sam.json","curated/sam.kit.json"],"MCH":["mch-catalog.json","mch.curated.json","mch.kit.json"],"DRK":["catalog.json","curated.json","kit.json"],"RDM":["rdm-catalog.json","curated/rdm.json","curated/rdm.kit.json"]}
for code in ("gnb","dnc"):files[code.upper()]=[code+"-catalog.json","curated/"+code+".json","curated/"+code+".kit.json"]
files.update(RPR=["rpr-kit.json","curated/rpr.json","curated/rpr.kit.json"],SGE=["sge-catalog.json","curated/sge.json","curated/sge.kit.json"],VPR=["vpr-starter.tierA.json","curated.vpr.json","curated.vpr.kit.json"],PCT=["pct-catalog.json","pct.curated.json","pct.kit.json"])
for j,names in files.items():
 cat,cur,kit=[readfile(j,n) for n in names]
 acts=json.loads(pinned(f"data/jobs/generated/{j.lower()}/actions.json"))

 extra={"RPR":["strategies/rpr.json","spec-rotations/rpr.json"],"SGE":["strategies/sge.json","spec-rotations/sge.json"],"VPR":["strategies.vpr.json","spec-rotations.vpr.json"],"PCT":["pct.strategy.json","pct.spec-rotation.json"],"GNB":["strategies/gnb.json","spec-rotations/gnb.json"],"DNC":["strategies/dnc.json","spec-rotations/dnc.json"],"AST":["strategy.json","ast.spec.json"],"SAM":["strategies/sam.json","spec-rotations/sam.json"],"MCH":["mch.strategy.json","mch.spec-rotation.json"],"DRK":["strategy.json","spec-rotation.json"],"RDM":["strategies/rdm.json","spec-rotations/rdm.json"]}[j]
 code=j.lower()
 job,=cat["jobs"]
 assert job["id"]==cur["job"]==kit["job"]==acts["job"]["abbr"]==j
 assert job["sourceClassJobId"]==acts["job"]["id"] and job["name"]==acts["job"]["name"]
 assert cat["sourceClientVersion"]==acts["sourceClientVersion"]
 index={a["id"]:a for a in acts["actions"]}
 matched=0;other=[]
 for ab in cat["abilities"]:
  key=ab["sourceActionIds"][0]
  if key in index:
   v=index[key];assert (ab["name"],ab["sourceUnlockLevel"])==(v["name"],v["sheet"]["unlockLevel"])
   matched+=1
  else:
   assert j=="RDM" and key==37006
   v=native.rows("Action",["Name","ClassJobLevel","ClassJobCategory"],{key})[key]
   assert v["Name"]==ab["name"] and v["ClassJobLevel"]==ab["sourceUnlockLevel"]
   assert native.rows("ClassJobCategory",[j],{v["ClassJobCategory"]})[v["ClassJobCategory"]][j]
   other.append(key)
 bundle.update({code+"-catalog.json":cat,"curated/"+code+".json":cur,"curated/"+code+".kit.json":kit,"strategies/"+code+".json":readfile(j,extra[0]),"spec-rotations/"+code+".json":readfile(j,extra[1])})
 audit[j]=dict(id=job["sourceClassJobId"],matched=matched,native=other,required=job["requiredUnlocks"])
import re
known=set(re.findall(r'\["(\w+)"\]\s*=\s*Kind\.',pinned("src/Reimagined.Runs/GameplayKeys.cs").decode()))
def unknown(x):
 if isinstance(x,dict):
  for k,v in x.items():
   if k=="gameplay" and isinstance(v,dict):
    for field in list(v):
     if field not in known:yield field
   yield from unknown(v)
 elif isinstance(x,list):
  for el in x:yield from unknown(el)
for j in files:
 cat=bundle[j.lower()+"-catalog.json"]
 missing=sorted(set(unknown(cat)))
 audit[j]["unhandled"]=missing
 for ab in cat["abilities"]:
  for key in missing:ab.get("gameplay",{}).pop(key,None)
bind=bundle["curated/mch.kit.json"]["levelBindings"]
remove,=[v for v in bind if list(v["keys"])==["wildfirePotencyPerHit"]]
audit["MCH"]["excludedBinding"]=remove
bind.remove(remove)

audit["SAM"]["excludedKeys"]={x["abilityId"]:x["keys"].pop("comboPositionalPotency") for x in bundle["curated/sam.kit.json"]["levelBindings"] if "comboPositionalPotency" in x["keys"]}
assert len(audit["SAM"]["excludedKeys"])==2
jobrows=native.rows("ClassJob",["StartingLevel","Abbreviation","UnlockQuest"],set(range(31,43)))
for id in (31,32,33,34,35,37,38,39,40,41,42):
 v=jobrows[id];j=v["Abbreviation"];n=v["UnlockQuest"];level=v["StartingLevel"]
 assert audit[j]["id"]==id and audit[j]["required"]==[f"jobquest.{n}"]
 assert bundle[j.lower()+"-catalog.json"]["jobs"][0]["promotionLevel"]==level
 nxt,=[q for q in qs.values() if q["requirements"]["previous"]==[n] and q["requirements"]["classJobRequired"]==id]
 assert nxt["level"]==level and tc[n]["ClassJobUnlock"]==0
 chain=qs[n]["requirements"]["previous"]+[n,nxt["questId"]]
 def stage(q):
  k=qs[q]
  result=dict(q=q,issuer=k["issuer"]["enpcBaseId"],level=k["level"],steps=[])
  for s in k["steps"]:
   seq=s["seq"]
   if not seq:continue
   kind=by[q,seq]["source"] or s["type"]
   if q in (67238,67553) and seq in ((2,3) if q==67238 else (1,2)):
    ev,=[x for x in evidence("job-item-pairs") if x["identity"][0]==q]
    args=ev["identity"];kind="pickup" if seq==args[1] else "delivery"
   elif kind=="job-lookout":
    ev,=[x for x in evidence(kind) if x["identity"]==[q,seq]]
    kind="job-single-look";args=[ev[z] for z in ("slot","obj","zone","place")]
   elif kind=="job-split-contacts":
    ev,=[x for x in evidence(kind) if x["identity"]==[q,seq]]
    args=ev["targets"]
   elif kind=="job-say":
    ev,=[x for x in evidence(kind) if x["identity"]==[q,seq]]
    args=[ev[k] for k in ("obj","zone","place","resultKey","word")]
   elif q in selected and (seq==runs[q]["route"][0] or runs[q]["returnRequired"] and seq==runs[q]["route"][0]+1):
    args=runs[q]["route"]
    kind=("record" if seq==args[0] else "return") if runs[q]["returnRequired"] else "win"
   elif q in [67593,67555,68121] and "item" in by[q,seq]["baseline"]:
    kind="posttrade";args,=[x["identity"] for x in runs[q]["steps"] if x["kind"]=="trade" and x["identity"][1]==seq]
   elif kind=="job-battle-return":
    route,=[x for x in evidence(kind) if x["identity"][0]==q]
    args=route["route"];kind="record" if seq==args[0] else "return"
    assert seq in (args[0],args[0]+1)
   elif kind in ("job-object-events","job-range-events","job-rescue"):
    ev,=[x for x in evidence(kind) if x["identity"][:2]==[q,seq]]
    args=ev["identity"][2:]+[ev.get("enemies",[])]
   elif by[q,seq]["baseline"].get("battle"):
    kind="win";args=next(x for x in evidence("job-direct-wins") if x["identity"]==[q,seq])["route"]
   elif kind in ("job-single-contact","job-search-contact"):
    args=next(x for x in evidence(kind) if x["identity"][:2]==[q,seq])["identity"][2:]
   elif kind in ("job-headquarters-entry","job-single-look","job-callback-contacts","job-escort-info"):
    ev,=[x for x in evidence(kind) if x["identity"][:2]==[q,seq]]
    if kind=="job-headquarters-entry":args=[ev[z] for z in ("npc","fromZone","place","toZone","marker")]+ev["prompts"]
    elif kind=="job-single-look":args=[ev[z] for z in ("slot","obj","zone","place")]
    elif kind=="job-callback-contacts":args=ev["targets"][0][:5]
    else:args=ev["identity"][2:]
   elif by[q,seq]["kind"]=="location-guard":
    ev,=[x for x in evidence("job-site-credit") if x["q"]==q and x["seq"]==seq]
    kind="site";args,=ev["sites"]
   elif kind in ("job-event-groups","job-mixed-contact","job-listener-contacts","job-object-sets"):
    ev,=[x for x in evidence(kind) if x["identity"][:2]==[q,seq]]
    args=ev["identity"][2:]+[ev.get("enemies",[])]
    if kind=="job-object-sets":
     assert len(ev["items"])==0
     args=[0,ev["groups"]]
   elif "item" in by[q,seq]["baseline"]:
    ev,=[x for x in evidence("job-item-progress") if x["q"]==q and x["stage"]==seq]
    assert ev["mode"] in ("trade","show","use") and len(ev["lines"])==1
    kind="use";args=[ev["target"],ev["zone"],ev["place"],*ev["lines"][0][:2],ev["after"],ev["mode"]]
    assert args[3] in tc[q].values() and lv[args[2]]["Object"]==args[0] and lv[args[2]]["Territory"]==args[1]
   elif (q,seq) in acts:
    args=[]
   elif kind=="job-interviews":
    import re
    data=(h/"job-interviews/contacts.patch").read_text(encoding="utf8")
    args=[[int(z) for z in row.split(",")] for row in re.findall(r"\("+str(q)+","+str(seq)+r",([0-9,]+),\"UI8\w+\",\d+\)",data)]
    assert sorted(x[1] for x in args)==sorted(y["enpcBaseId"]for y in s["targetEnpc"]) and args
   else:
    assert kind in ("talk","report")
    args=[s["targetEnpc"][0]["enpcBaseId"]]
   result["steps"].append(dict(seq=seq,kind=kind,args=args,next=by[q,seq]["next"]))
  return result
 proof.append(dict(id=id,code=j,unlock=n,start=level,previous=qs[chain[0]]["requirements"]["previous"],chain=list(map(stage,chain))))
 rows.append(f'            {n} => ("{j}",{id},{level}),')
compiled=[]
def setup(tree):
    compiled.append(hashlib.sha256((tree/namePath).read_bytes().replace(b"\r\n",b"\n")).hexdigest())
    jobs=tree/"data/jobs"
    manifest=jobs/"catalog-manifest.json"
    data=json.loads(manifest.read_bytes())
    for job,names in files.items():
        (tree/(job+".json")).write_bytes(json.dumps(readfile(job,names[0])).encode())
    for name,value in bundle.items():
        dest=jobs/name
        assert not dest.exists(),name
        dest.parent.mkdir(exist_ok=True)
        dest.write_bytes(json.dumps(value,ensure_ascii=False).encode())
        if "/" not in name:data["files"].append(name)
    manifest.write_bytes(json.dumps(data).encode())
    (tree/"src/Reimagined.Runs/TestLevel.cs").write_text("""namespace Reimagined.Runs;
public sealed partial class RunService
{
    public void TestLevel(Operation op,int level) =>
        store.Mutate(op,new{kind="test-level",level},state=>{
            var c=Own(state,op);
            c.Progress[catalog.ProgressionTrack(c.SelectedJobId)].Level=level;
            return true;
        });
}
""",encoding="utf8")
    shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/AtLastDuty.cs")
    shutil.copyfile(WORK/"hw-base/job-start-contacts/Fixture.cs.in",tree/"src/Reimagined.Runs/BeforeFirst.cs")
    import runpy
    protect=runpy.run_path(str(HAND/"job-battle-steps/rule.py"))["protect"]
    book=tree/"data/original-client/quests/proposals/new-job-definitions.json"
    data=json.loads(book.read_bytes())
    assert protect(data,battles) is data
    guarded=protect(data,battles,enabled=True)
    (tree/"guarded.json").write_bytes(json.dumps(guarded).encode())

    (tree/"cases.json").write_bytes(json.dumps(proof).encode())


import hashlib
name="src/Reimagined.Runs/RunService.Quests.cs"
namePath=name
path=h/"job-unlock-eleven/extend.patch"
previous=h/"job-unlock-five/grant.patch"
direct=[]
acts={(r['q'],r['s']):r for r in json.loads((h/"job-return-complete/verified.json").read_bytes())["actions"]}
runs={x["identity"][0]:x for x in evidence("job-battle-sweep")}
selected=[67248,68106]
for q in selected:
 d=qs[q]
 assert not d["unassignedTodo"] and set(d["capabilities"])<={"cutscene","quest-battle"} and not d["rewards"]["optionalItems"]
 prev=d["requirements"]["previous"]
 assert prev and d["requirements"]["previousJoin"]=="all"
 steps=[]
 for step in d["steps"][1:]:
  seq=step["seq"]
  ids=[t["enpcBaseId"] for t in step["targetEnpc"]]
  assert all(v in tc[q].values() for v in ids),q
  if seq==runs[q]["route"][0] or (runs[q]["returnRequired"] and seq==runs[q]["route"][0]+1):
   steps.append(stage(q)["steps"][len(steps)])
  elif (q,seq) in acts:
   a=acts[q,seq]
   ids+= [v["eobjId"] for v in step["targetEobj"]]
   assert a["action"] in tc[q].values() and sorted(ids)==sorted(r[0] for r in a["targets"])
   for obj,bit,zone,place in a["targets"]:
    assert lv[place]==dict(Object=obj,Territory=zone,Type=45 if step["targetEobj"] else 8)
   steps.append(dict(seq=seq,kind="placed",args=[a["action"],a["after"],a["targets"]]))
  elif seq==1:
   expected=[1,1,1,1] if q==67248 else [3]
   assert [t["qty"] for t in step["todos"]]==expected
   assert len(set(ids))==sum(expected)
   for i,qty in enumerate(expected):
    key=f"TodoParams[{i}]."
    assert tc[q][key+"ToDoQty"]==qty and tc[q][key+"CountableNum"]==255 and tc[q][key+"ToDoCompleteSeq"]==1
   steps.append(dict(seq=seq,kind="all",args=ids))
  elif step["type"]=="unresolved":
   steps.append(stage(q)["steps"][len(steps)])
  else:
   assert step["type"] in ["talk","report"] and len(ids)==1
   steps.append(dict(seq=seq,kind=step["type"],args=ids))
 assert steps[-1]==dict(seq=255,kind="report",args=[d["receiver"]["enpcBaseId"]])
 case=dict(q=q,issuer=d["issuer"]["enpcBaseId"],prev=prev,level=d["level"],steps=steps)
 row,=[r for r in proof if r["code"]==d["job"]]
 row["chain"].append(case)
 direct.append(case)
stack=[]
for x in json.loads((h/"job-items-sweep/verified.json").read_bytes())["stack"]:
 p=h/x["path"]
 assert hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()==x["sha256LF"]
 stack.append(p)
stack.extend([h/"job-collection-report/link.patch",h/"job-eligibility/eligibility.patch",h/"class-job-identity/identity.patch",h/"job-accept-gate/accept.patch",h/"job-native-accept/snapshot.patch",previous,h/"job-unlock-seven/extend.patch",path])
stack.append(h/"job-interview-reports/contacts.patch")
def install(tree):
 setup(tree)
 src=tree/name
 old=src.read_text(encoding="utf8")
 key=(h/"job-interview-reports/Guard.cs.in").read_text(encoding="utf8").rstrip()
 guard=(HERE/"Guard.cs.in").read_text(encoding="utf8").rstrip()
 assert old.count(key)==1
 new=old.replace(key,guard)
 delta="".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+name,"b/"+name,n=1)).replace("\n \n","\n\n").encode()
 patch=HERE/"contacts.patch"
 if patch.exists():assert patch.read_text(encoding="utf8")==delta.decode()
 else:patch.write_bytes(delta)
 for flags in [["--check"],[]]:
  subprocess.run(["git","apply","--no-index","--whitespace=error-all",*flags,"-"],input=delta,cwd=tree,check=True)
 assert src.read_text(encoding="utf8")==new
 compiled.append(hashlib.sha256(delta).hexdigest())
result=driver.replay(HERE,BASE,stack,install,["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",driver.BOOK/"quest-exp.json"])
assert result["permutations"]==30
assert result["unlocked"]==result["disabled"]==11 and result["followups"]==13
(HERE/"verified.json").write_bytes((json.dumps(dict(direct=direct,sourceHashes=compiled,audit=audit,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
