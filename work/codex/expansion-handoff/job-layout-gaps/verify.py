from pathlib import Path
import json,sys,runpy
here=Path(__file__).resolve().parent
h=here.parent
sys.path.insert(0,str(h.parent/"systems/solo-round2"))
import native
lv=native.rows("Level",["Type","Object","Territory"])
folder=h/"job-item-steps"
a=json.loads((folder/"evidence.json").read_bytes())

if not __debug__:raise RuntimeError()
stages,branches,_=runpy.run_path(str(folder/"audit.py"))["audit"]()
assert json.loads(json.dumps([stages,branches]))==[a["stages"],a["openBranches"]]
rules=runpy.run_path(str(folder/"rule.py"))
proof=[]
for s in stages:
 if s["mode"]!="use-guard-only":continue
 q,seq=s["quest"],s["seq"]
 layouts=[x for x in branches if x["quest"]==q and x.get("sequence")==seq and x.get("layout")]
 zone,count={69611:(148,1),70393:(613,11)}[q]
 assert len(layouts)==count
 for x in layouts:
  level=lv[x["layout"]]
  assert level["Territory"]==zone and level["Type"]==9 and level["Object"]>0
  assert rules["inspect"](stages,q,seq,x["layout"],{x["item"]:1},{x["item"]:1},enabled=True) is None
 nodes=[]
 for node in s["nodes"]:
  target=node["target"];offer=dict(node["items"])
  assert all(x["item"] in offer for x in layouts)
  args=stages,q,seq,target,offer,offer
  assert rules["inspect"](*args) is None
  assert rules["inspect"](*args,enabled=True)==s["mode"]
  assert rules["finish"](*args,(),set(),enabled=True,confirmed=True) is None
  nodes.append(dict(target=target,levelRows=[i for i,r in lv.items() if r["Object"]==target and r["Territory"]==zone]))
 proof.append(dict(q=q,seq=seq,zone=zone,nodes=nodes,qty=s["todoQty"],sha256=s["sha256"],layouts=[dict(id=x["layout"],**lv[x["layout"]]) for x in layouts]))
assert len(proof)==2
(here/"checked.json").write_bytes((json.dumps(proof,indent=2)+"\n").encode())
print([(x['q'],[len(y['levelRows']) for y in x['nodes']])for x in proof])
