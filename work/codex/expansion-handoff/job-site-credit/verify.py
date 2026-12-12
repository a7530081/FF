from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="3519f49c"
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
d=runpy.run_path(str(folder/"audit.py"))["build"]()
assert json.loads(json.dumps(d))==json.loads((folder/"evidence.json").read_bytes())
for x in d["eligible"]:
 n=x["quest"];seq=x["seq"]
 s=next(s for s in qs[n]["steps"] if s["seq"]==seq)
 assert by[n,seq]["kind"]=="location-guard" and s["type"]=="unresolved"
 sites=[]
 for node in x["nodes"]:
  pred=node["predicate"]; (place,zone),=node["placements"]
  assert node["listener"] and pred["field"]=="AL" and pred["threshold"]==s["todos"][0]["qty"]
  obj=node["target"]
  sites.append([obj,zone,place,x.get("emote",0),pred["bit"]])
  rows.append(f'            ({n},{seq},{obj})=>({pred["threshold"]},{pred["bit"]},{by[n,seq]["next"]}),')
 proof.append(dict(q=n,seq=seq,sites=sites,need=pred["threshold"],after=by[n,seq]["next"],hash=x["sha256"]))
assert len(proof)==17 and len(rows)==21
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
path=HERE/"sites.patch"
name="src/Reimagined.Runs/JobSiteCredit.cs"
path.write_text("\n".join([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,
                 f"@@ -0,0 +1,{len(src)} @@",*["+"+line for line in src]])+"\n",encoding="utf8",newline="\n")

import hashlib
stack=[]
for item in json.loads((HAND/"job-coverage/stack.json").read_bytes()):
 p=HAND/item["path"]
 assert hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()==item["sha256LF"]
 stack.append(p)
stack.extend([HAND/"job-direct-wins/direct.patch",folder/"locations.patch",path])
result=driver.replay(HERE,BASE,stack,setup,["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",driver.BOOK/"quest-exp.json"])
assert result["routes"]==17
(HERE/"verified.json").write_bytes((json.dumps(dict(gaps=gaps,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
