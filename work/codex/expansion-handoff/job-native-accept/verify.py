from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="9ad8aae7"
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

def evidence(name):return json.loads((h/name/"verified.json").read_bytes())["proof"]




import difflib
import json,subprocess
from pathlib import Path
bundle={};audit={}
def pinned(name):
 return subprocess.check_output(["git","show",BASE+":"+name],cwd=WORK)
def readfile(j,name):
 path="work/e27/lanes/kit-"+j+"/"+{"DRK":"01-kit-drk.patch","MCH":"kit-MCH.patch","RDM":"kit-RDM.patch"}[j]
 lines=pinned(path).decode("utf8").splitlines()
 i=lines.index("+++ b/data/jobs/e28-kits/"+j+"/"+name)
 assert lines[i+1].startswith("@@ -0,0 ")
 count=int(lines[i+1].split("+1,")[1].split(" ")[0])
 chunk=lines[i+2:i+2+count]
 assert len(chunk)==count and all(x.startswith("+")for x in chunk)
 return json.loads("\n".join(x[1:] for x in chunk))
files={"MCH":["mch-catalog.json","mch.curated.json","mch.kit.json"],"DRK":["catalog.json","curated.json","kit.json"],"RDM":["rdm-catalog.json","curated/rdm.json","curated/rdm.kit.json"]}
for j,names in files.items():
 cat,cur,kit=[readfile(j,n) for n in names]
 acts=json.loads(pinned(f"data/jobs/generated/{j.lower()}/actions.json"))

 extra={"MCH":["mch.strategy.json","mch.spec-rotation.json"],"DRK":["strategy.json","spec-rotation.json"],"RDM":["strategies/rdm.json","spec-rotations/rdm.json"]}[j]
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
proof=evidence("job-collection-report")
for s in proof:
 j=s["job"];s["native"]=audit[j]["id"];s["flag"],=audit[j]["required"]
 assert s["native"]==qs[s["identity"][0]]["requirements"]["classJobRequired"]
def setup(tree):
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
old=pinned(name).decode().replace("\r\n","\n")
anchor="        QuestCatalog.ClassJobIds.GetValueOrDefault(career.SelectedJobId, 0));"
assert old.count(anchor)==1
new=old.replace(anchor,"""        EnforceReviewedJobAcceptance && QuestJobIdentity.ForNewAcceptance(catalog,career,true) is { } id
            ? id : QuestCatalog.ClassJobIds.GetValueOrDefault(career.SelectedJobId, 0));""")
path=HERE/"snapshot.patch"
diff=list(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+name,"b/"+name,n=1))
assert diff[-1]==" \n"
diff[-1]="-\n+\n "+old.splitlines()[55]+"\n"
diff[2]=diff[2].replace("-53,3 +53,4","-53,4 +53,5")
path.write_bytes((f"diff --git a/{name} b/{name}\n"+"".join(diff)).encode())
stack=[]
for x in json.loads((h/"job-items-sweep/verified.json").read_bytes())["stack"]:
 p=h/x["path"]
 assert hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()==x["sha256LF"]
 stack.append(p)
stack.extend([h/"job-collection-report/link.patch",h/"job-eligibility/eligibility.patch",h/"class-job-identity/identity.patch",h/"job-accept-gate/accept.patch",path])
result=driver.replay(HERE,BASE,stack,setup,["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",driver.BOOK/"quest-exp.json"])
assert result["reports"]==66 and set(result["fullCatalogFailures"])==set(files)
(HERE/"verified.json").write_bytes((json.dumps(dict(audit=audit,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
