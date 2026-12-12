from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="906346d2"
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

import subprocess,hashlib
_,defs=runpy.run_path(str(h/"job-eligibility/generate.py"))["build"]()
assert len(defs)==153 and {r["quest"]for r in defs}==set(qs)
for row in defs:
 q=qs[row["quest"]]
 proof.append(dict(q=row["quest"],level=row["level"],prev=q["requirements"]["previous"],issuer=q["issuer"]["enpcBaseId"],allow=1 in row["jobs"],job=q["job"]))
def setup(tree):
 (tree/"cases.json").write_bytes(json.dumps(proof).encode())
 (tree/"src/Reimagined.Runs/MockPrereqs.cs").write_text("""namespace Reimagined.Runs;
public sealed partial class RunService
{
    public void MockPrereqs(Operation op,int level,int[] prev) =>
        store.Mutate(op,new{kind="synthetic-prereqs",level,prev},state=>{
            var c=Own(state,op);
            c.Progress[catalog.ProgressionTrack(c.SelectedJobId)]=new JobProgress{Level=level};
            foreach(int id in prev)LogOf(c).Completed.Add(id);
            return true;
        });
}
""",encoding="utf8")
path=HERE/"accept.patch"
name="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+name],cwd=WORK).decode().replace("\r\n","\n")
anchor="    public QuestOutcome QuestAccept("
start=old.index(anchor)
end=old.index("    public QuestOutcome QuestTalk(",start)
part=old[start:end]
scope=" or\n        ".join(" or ".join(map(str,sorted(qs)[i:i+10]))for i in range(0,len(qs),10))
prefix="""    public bool EnforceReviewedJobAcceptance { get; init; }
    private bool UseReviewedJob(int id) => EnforceReviewedJobAcceptance && id is
        """+scope+";\n"
part=part.replace('kind = "quest-accept"','kind = UseReviewedJob(questId) ? "reviewed-job-accept" : "quest-accept"')
before="        var (p, entry) = rules.Accept(log, q, QuestCatalog.ClassJobIds.GetValueOrDefault(career.SelectedJobId, 0));"
assert part.count(before)==1
part=part.replace(before,"""        int selected = QuestCatalog.ClassJobIds.GetValueOrDefault(career.SelectedJobId, 0);
        if (UseReviewedJob(questId))
        {
            if (QuestJobIdentity.ForNewAcceptance(catalog, career, true) is not { } native)
                return Refuse("accept", questId, "job-unavailable");
            var block = rules.AcceptBlockForNativeJob(log, q, native, career.SelectedJobId,
                Level(career, career.SelectedJobId), OriginalClassJobId(career), true);
            if (block != null) return Refuse("accept", questId, block);
            selected = native;
        }
        var (p, entry) = rules.Accept(log, q, selected);""")
new=old[:start]+prefix+part+old[end:]
diff=list(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+name,"b/"+name,n=1))
assert diff[2:4]==["@@ -61,3 +61,21 @@\n"," \n"]
diff[2:4]=["@@ -62,2 +62,20 @@\n"]
assert not any(line.rstrip("\n").endswith(" ") for line in diff)
path.write_bytes((f"diff --git a/{name} b/{name}\n"+"".join(diff)).encode())
stack=[]
for x in json.loads((h/"job-items-sweep/verified.json").read_bytes())["stack"]:
 p=h/x["path"]
 assert hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()==x["sha256LF"]
 stack.append(p)
stack.extend([h/"job-collection-report/link.patch",h/"job-eligibility/eligibility.patch",h/"class-job-identity/identity.patch",path])
result=driver.replay(HERE,BASE,stack,setup,["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",driver.BOOK/"quest-exp.json"])
assert result["checked"]==153 and result["wrong"]==3
(HERE/"verified.json").write_bytes((json.dumps(dict(base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
