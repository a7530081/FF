from pathlib import Path
import json,sys,importlib.util,runpy
if not __debug__:raise RuntimeError()
here=Path(__file__).resolve().parent
h=here.parent
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,path)
 m=importlib.util.module_from_spec(spec)
 sys.modules[name]=m
 spec.loader.exec_module(m)
 return m
router=module("job_router",h/"job-stage-catalog/router.py")
P=router.Position
from checkpoint import transact
def inputs(path,stem,name):
 lines=(path/stem).read_text(encoding="utf8").rstrip().splitlines()
 part=lines[lines.index("+++ b/"+name+".json")+2:]
 assert all(x.startswith("+") for x in part)
 return json.loads("\n".join(x[1:] for x in part))
act=h/"job-objectives";item=h/"job-item-steps"
actions=inputs(act,"action-objectives.patch","job-objectives")
items=inputs(item,"items.patch","job-items")
def read(s):return json.loads((h/s).read_bytes())
catalog=read("job-stage-catalog/catalog.json")
rows=read("job-coverage/stages.json")["stages"]
allowed={(x["quest"],x["sequence"],next(iter(x["baseline"]))) for x in rows if x["kind"]=="credit-only"}
assert len(allowed)==47
args=catalog,actions,items,{x["quest"]:x for x in read("job-battle-steps/evidence.json")["stages"]},read("job-emote-locations/evidence.json")["eligible"],(module("action",act/"rule.py"),module("item",item/"rule.py"),None)
snapshot=None
proof=[]
for q,s,kind in sorted(allowed):
 p=P("fixture","run",q,s)
 if kind=="action":
  x,=[a for a in actions if (a["quest"],a["sequence"])==(q,s)]
  k=x["action"]
  events=[dict(target=t["base"],action=k,resolved=True,match=(k,k,True)) for t in x["targets"]]
 else:
  x,=[a for a in items if (a["quest"],a["seq"])==(q,s)]
  t,=x["nodes"];bag=dict(t["items"])
  events=[dict(target=t["target"],offered=bag,holdings=bag,flags=(),confirmed=True)]
 for i,e in enumerate(events):
  rid=f"{q}-{s}-{i}"
  def send(r,sub=p,active=p,data=e,on=True):
   return transact(args,allowed,snapshot,active,sub,r,kind,data,enabled=on)
  assert send(rid,on=False)==(snapshot,"ignored")
  assert send(rid,active=P("fixture","other",q,s))==(snapshot,"ignored")
  bad=dict(e,**({"resolved":False} if kind=="action" else {"holdings":{}}))
  snapshot,result=send("bad-"+rid,data=bad)
  assert result=="ignored" and send("bad-"+rid)==(snapshot,"ignored")
  snapshot,result=send(rid)
  assert result==("credit" if i+1==len(events) else "partial")
  assert send(rid)==(snapshot,"ignored")
  other=P("other","run",q,s)
  assert send(rid,other,other)==(snapshot,"ignored")
  _,again=send("duplicate-"+rid)
  assert again=="ignored"
  _,fresh=send("new-"+rid,other,other)
  assert fresh in ("partial","credit")
 proof.append([q,s,kind,len(events)])
doc=json.loads(snapshot)
assert len(doc["credit"])==47 and len(doc["receipts"])==2*sum(x[3] for x in proof)
src=(here/"checkpoint.py").read_text(encoding="utf8").rstrip().splitlines()
name="job_checkpoint.py"
(here/"checkpoint.patch").write_bytes(("\n".join([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,f"@@ -0,0 +1,{len(src)} @@",*["+"+x for x in src]])+"\n").encode())
lines=(h/"job-stage-catalog/router.py").read_text(encoding="utf8").rstrip().splitlines()
name="job_router.py"
with (here/"checkpoint.patch").open("ab") as out:
 out.write(("\n".join([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,f"@@ -0,0 +1,{len(lines)} @@",*["+"+x for x in lines]])+"\n").encode())
import subprocess
subprocess.run(["git","apply","--check","--whitespace=error-all",str(here/"checkpoint.patch")],cwd=h.parents[2],check=True)
result=dict(stages=len(proof),action=sum(x[2]=="action" for x in proof),item=sum(x[2]=="item" for x in proof),receipts=len(doc["receipts"]),live=False)
(here/"verified.json").write_bytes((json.dumps(dict(result=result,proof=proof),indent=2)+"\n").encode())
print(result)
