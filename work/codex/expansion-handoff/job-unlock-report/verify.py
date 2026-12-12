from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="87cd664c"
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

jobrows=native.rows("ClassJob",["StartingLevel","Abbreviation","UnlockQuest"],set(range(31,43)))
for id in (31,32,35):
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
   if by[q,seq]["baseline"].get("battle"):
    kind="win";args=next(x for x in evidence("job-direct-wins") if x["identity"]==[q,seq])["route"]
   elif kind in ("job-single-contact","job-search-contact"):
    args=next(x for x in evidence(kind) if x["identity"][:2]==[q,seq])["identity"][2:]
   elif kind=="job-interviews":
    import re
    data=(h/"job-interviews/contacts.patch").read_text(encoding="utf8")
    args=[[int(z) for z in row.split(",")] for row in re.findall(r"\("+str(q)+","+str(seq)+r",([0-9,]+),\"UI8\w+\",\d+\)",data)]
    assert [x[1] for x in args]==[y["enpcBaseId"]for y in s["targetEnpc"]] and args
   else:
    assert kind in ("talk","report")
    args=[s["targetEnpc"][0]["enpcBaseId"]]
   result["steps"].append(dict(seq=seq,kind=kind,args=args))
  return result
 proof.append(dict(id=id,code=j,unlock=n,start=level,previous=qs[chain[0]]["requirements"]["previous"],chain=list(map(stage,chain))))
 rows.append(f'            {n} => ("{j}",{id},{level}),')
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

anchor="    private QuestRules? questRules;"
assert old.count(anchor)==1
prefix="""    public bool GrantReviewedJobsOnReport { get; init; }
    private (string Code,int Id,int Level)? ReviewedGrant(int quest) =>
        !GrantReviewedJobsOnReport || !EnforceReviewedJobAcceptance ? null : quest switch {
"""+'\n'.join(rows)+"""
            _ => null
        };
"""
new=old.replace(anchor,prefix+anchor)
new=new.replace('kind = "quest-complete", operation.CharacterId, questId, npc, choice','kind = ReviewedGrant(questId) is null ? "quest-complete" : "job-grant-complete", operation.CharacterId, questId, npc, choice')
before="        var optional = q.Rewards.OptionalItems;"
assert new.count(before)==1
new=new.replace(before,"""        var grant = ReviewedGrant(questId);
        if (grant is {} g0)
        {
            var job = catalog.Jobs.SingleOrDefault(j => j.Id == g0.Code);
            if (job is null || job.SourceClassJobId != g0.Id || job.BaseJobId != null ||
                !catalog.Kits.ContainsKey(g0.Code) || job.PromotionLevel != g0.Level ||
                catalog.ProgressionTrack(g0.Code) != g0.Code || job.RequiredJobLevels.Count != 0 ||
                job.RequiredUnlocks.Count != 1 || job.RequiredUnlocks[0] != $"jobquest.{questId}" ||
                q.Level < g0.Level || q.ClassJobUnlock != 0)
                return Refuse("complete", questId, "job-catalog-mismatch");
        }
"""+before)
anchor="        log.Completed.Add(questId);"
assert new.count(anchor)==1
new=new.replace(anchor,anchor+"""
        if (grant is {} g1)
        {
            career.UnlockFlags.Add($"jobquest.{questId}");
            career.UnlockedJobs.Add(g1.Code);
            career.Progress.TryAdd(g1.Code, new JobProgress { Level = g1.Level });
        }""")
path=HERE/"grant.patch"
diff=list(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+name,"b/"+name,n=1))
path.write_bytes((f"diff --git a/{name} b/{name}\n"+"".join(diff)).encode())
stack=[]
for x in json.loads((h/"job-items-sweep/verified.json").read_bytes())["stack"]:
 p=h/x["path"]
 assert hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()==x["sha256LF"]
 stack.append(p)
stack.extend([h/"job-collection-report/link.patch",h/"job-eligibility/eligibility.patch",h/"class-job-identity/identity.patch",h/"job-accept-gate/accept.patch",h/"job-native-accept/snapshot.patch",path])
result=driver.replay(HERE,BASE,stack,setup,["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",driver.BOOK/"quest-exp.json"])
assert result["unlocked"]==3 and result["followups"]==3
(HERE/"verified.json").write_bytes((json.dumps(dict(audit=audit,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
