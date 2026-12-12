from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="f9c4c7a5"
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
items,_,_=runpy.run_path(str(h/"job-item-steps/audit.py"))["audit"]()
trade,=[x for x in items if (x["quest"],x["seq"])==(68121,4)]
node,=trade["nodes"]
assert trade["mode"]=="trade" and trade["tradeScenes"]==["OnScene00011"]
assert node["listenerSlots"]==[8] and node["target"]==1021783 and node["items"]==[[2002194,1]]
assert lv[6872725]["Object"]==1021783 and lv[6872725]["Territory"]==399
for win in evidence("job-direct-wins"):
 if win["route"][-1]!="unresolved":continue
 n,seq=win["identity"];stage=win["next"];steps=[]
 src=json.loads((WORK.parents[1]/f"data/story/scenes/{n}.json").read_bytes())["source"]
 path=(short.m.ARCH/src["raw"]).resolve()
 assert (short.m.ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
 assert short.m.sha256(path.read_bytes()).hexdigest()==win["hash"]
 while stage!=255:
  origin=by[n,stage]["source"]
  after=by[n,stage]["next"]
  if n==68121:
   assert stage==4 and trade["sha256"]==win["hash"]
   scene=short.u.instructions(short.m.registered(path.read_bytes())["OnScene00011"])
   pcs=[28,31,34,40]
   assert [scene[i][3] for i in pcs]==["SetNpcTradeItem","getNpcTradeItemInfo","GetBaseId","NpcTrade"]
   win["tradePC"]=pcs
   identity=[n,stage,8,1021783,399,6872725,11,2002194];origin="trade"
  elif n==67553:
   x,=[v for v in evidence("job-site-credit") if v["q"]==n and v["seq"]==stage]
   assert x["hash"]==win["hash"] and x["need"]==1 and x["after"]==after
   identity=[n,stage,*x["sites"][0]];origin="site"
  else:
   assert origin in ("job-single-contact","job-search-contact")
   x,=[v for v in evidence(origin) if v["identity"][:2]==[n,stage]]
   assert x["source"]==win["hash"] and x["next"]==after
   identity=x["identity"]
  steps.append(dict(kind=origin,identity=identity,after=after))
  assert stage<after
  stage=after
 report,=[x for x in qs[n]["steps"] if x["seq"]==255 and x["type"]=="report"]
 win.update(steps=steps,report=report["targetEnpc"][0]["enpcBaseId"])
 if n==67553:
  pre,=[x for x in evidence("job-item-pairs") if x["identity"][0]==n]
  assert pre["next"]==seq and pre["hash"]==win["hash"]
  win["pickup"]=pre["identity"]
 proof.append(win)
assert len(proof)==7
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
path=HERE/"postwin.patch"
name="src/Reimagined.Runs/JobPostWinTrade.cs"
path.write_text("\n".join([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,
                 f"@@ -0,0 +1,{len(src)} @@",*["+"+line for line in src]])+"\n",encoding="utf8",newline="\n")

import hashlib
stack=[]
for item in json.loads((HAND/"job-coverage/stack.json").read_bytes()):
 p=HAND/item["path"]
 assert hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()==item["sha256LF"]
 stack.append(p)
stack.extend([HAND/"job-direct-wins/direct.patch",folder/"locations.patch",HAND/"job-site-credit/sites.patch",path])
result=driver.replay(HERE,BASE,stack,setup,["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",driver.BOOK/"quest-exp.json"])
assert result["routes"]==7
(HERE/"verified.json").write_bytes((json.dumps(dict(gaps=gaps,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
