from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="2a14b38d"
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

actions=json.loads((h/"job-objectives/evidence.json").read_bytes())
cases=[]
for act in actions:
 n=act["quest"];seq=act["sequence"]
 assert by[n,seq]["baseline"]=={"action":"credit"}
 step,=[x for x in qs[n]["steps"] if x["seq"]==seq]
 assert step["type"]=="unresolved" and act["qty"]==len(act["targets"])
 src=json.loads((WORK.parents[1]/f"data/story/scenes/{n}.json").read_bytes())["source"]
 path=(short.m.ARCH/src["raw"]).resolve()
 assert (short.m.ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
 assert short.m.sha256(path.read_bytes()).hexdigest()==act["sha256"]
 targets=[]
 for t in act["targets"]:
  target,=[y for y in step["targetEnpc"]+step["targetEobj"] if y.get("enpcBaseId",y.get("eobjId"))==t["base"]]
  place=target["levelRow"];zone=target["territoryId"]
  if not place:continue
  assert lv[place]["Object"]==t["base"] and lv[place]["Territory"]==zone
  targets.append([t["base"],t["bit"],zone,place])
 if len(targets)!=act["qty"]:
  gaps.append([n,seq,"missing placement"]);continue
 after=by[n,seq]["next"]
 for obj,bit,zone,place in targets:
  rows.append(f'            ({n},{seq},{obj})=>({bit},{zone},{place},{act["action"]},{act["qty"]},{after}),')
 cases.append(dict(q=n,s=seq,targets=targets,action=act["action"],after=after,hash=act["sha256"]))
assert len(cases)+len(gaps)==20
for win in evidence("job-battle-return"):
 n,returnseq=win["identity"]
 assert returnseq==win["route"][0]+1 and by[n,returnseq]["next"]==win["next"]
 stage=win["next"];steps=[]
 src=json.loads((WORK.parents[1]/f"data/story/scenes/{n}.json").read_bytes())["source"]
 path=(short.m.ARCH/src["raw"]).resolve()
 assert (short.m.ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
 assert short.m.sha256(path.read_bytes()).hexdigest()==win["hash"]
 while stage!=255:
  step,=[s for s in qs[n]["steps"] if s["seq"]==stage]
  kind=by[n,stage]["source"] or step["type"]
  after=by[n,stage]["next"]
  if kind=="talk":identity=[n,stage,step["targetEnpc"][0]["enpcBaseId"]]
  elif (n,stage)==(68453,7):
   action,=[x for x in cases if x["q"]==n and x["s"]==stage]
   identity=[n,stage,*action["targets"][0],action["action"]];kind="action"
  else:
   assert kind in ("job-single-contact","job-escort-info")
   x,=[v for v in evidence(kind) if v["identity"][:2]==[n,stage]]
   assert x.get("source",x.get("hash"))==win["hash"] and x["next"]==after
   identity=x["identity"]
  steps.append(dict(kind=kind,identity=identity,after=after))
  assert stage<after
  stage=after
 report,=[x for x in qs[n]["steps"] if x["seq"]==255 and x["type"]=="report"]
 win.update(steps=steps,report=report["targetEnpc"][0]["enpcBaseId"])
 proof.append(win)
assert len(proof)==21
def setup(tree):
    shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/AtLastDuty.cs")
    import runpy
    protect=runpy.run_path(str(HAND/"job-battle-steps/rule.py"))["protect"]
    book=tree/"data/original-client/quests/proposals/new-job-definitions.json"
    data=json.loads(book.read_bytes())
    assert protect(data,battles) is data
    guarded=protect(data,battles,enabled=True)
    (tree/"guarded.json").write_bytes(json.dumps(guarded).encode())
    (tree/"actions.json").write_bytes(json.dumps(cases).encode())
    (tree/"cases.json").write_bytes(json.dumps(proof).encode())
src=(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("{{ROWS}}","\n".join(rows)).rstrip().splitlines()
path=HERE/"action.patch"
name="src/Reimagined.Runs/JobPlacedAction.cs"
path.write_text("\n".join([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,
                 f"@@ -0,0 +1,{len(src)} @@",*["+"+line for line in src]])+"\n",encoding="utf8",newline="\n")

import hashlib
stack=[]
for item in json.loads((HAND/"job-coverage/stack.json").read_bytes()):
 p=HAND/item["path"]
 assert hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()==item["sha256LF"]
 stack.append(p)
stack.extend([HAND/"job-direct-wins/direct.patch",folder/"locations.patch",HAND/"job-site-credit/sites.patch",HAND/"job-win-report/postwin.patch",HAND/"job-release-sweep/talktrade.patch",path])
result=driver.replay(HERE,BASE,stack,setup,["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",driver.BOOK/"quest-exp.json"])
assert result["routes"]==result["reports"]==21
(HERE/"verified.json").write_bytes((json.dumps(dict(actions=cases,gaps=gaps,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
