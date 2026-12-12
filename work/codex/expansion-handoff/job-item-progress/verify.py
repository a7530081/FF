from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="d0494f2e"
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
assert json.loads(json.dumps(items))==json.loads((h/"job-item-steps/evidence.json").read_bytes())["stages"]
prior={}
for pair in evidence("job-item-pairs"):
 n,seq=pair["identity"][:2];prior[n,seq+1]="job-item-pairs"
for group in evidence("job-item-counts"):
 for route in group["routes"][1:]:prior[group["identity"][0],route[0]]="job-item-counts"
for row in evidence("job-release-sweep"):
 for y in row["steps"]:
  if y["kind"]=="trade":prior[tuple(y["identity"][:2])]="job-win-report" if y["identity"][0]==68121 else "job-release-sweep"
for seq in [4,5]:prior[67598,seq]="job-range-objects"
assert len(prior)==13
covered=[]
for x in items:
 n=x["quest"];seq=x["seq"];node,=x["nodes"] if len(x["nodes"])==1 else [None]
 if by[n,seq]["kind"]!="credit-only":continue
 target=node["target"]
 s=next(y for y in qs[n]["steps"] if y["seq"]==seq)
 assert by[n,seq]["baseline"]=={"item":"credit"} and s["type"]=="unresolved"
 if (n,seq) in prior:
  covered.append([n,seq,prior[n,seq]]);continue
 src=json.loads((WORK.parents[1]/f"data/story/scenes/{n}.json").read_bytes())["source"]
 path=(short.m.ARCH/src["raw"]).resolve()
 assert (short.m.ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
 raw=path.read_bytes();assert x["sha256"]==short.m.sha256(raw).hexdigest()
 ops={a:short.u.instructions(f) for a,f in short.m.registered(raw).items()}
 tab=short.u.params(tc[n],"QuestParams",50,"ScriptArg")
 def fields(stage):
  v=ops.get("GetEventItems",[])
  for i,y in enumerate(v):
   if y[3]=="SEQ_"+str(stage):
    return [(tab[z[3]],v[j+1][3])for j,z in enumerate(v)if i<j<v[i+2][2] and z[0]=="GETTABLE" and str(z[3]).startswith("ITEM")]
  return []

 mode=x["mode"]
 place,=[i for i,v in lv.items() if v["Object"]==target and v["Type"]==(45 if mode=="use" else 8)]
 zone=lv[place]["Territory"]
 assert target in [z["enpcBaseId"] for z in s["targetEnpc"]]+[z["eobjId"] for z in s["targetEobj"]]
 assert all(tc[n][f"QuestListenerParams[{k}].Listener"]==target for k in node["listenerSlots"])
 slots=node["listenerSlots"]
 scenes=[int(f[7:])for f in x["tradeScenes"] if any(o[3]=="NpcTrade" for o in ops[f])]
 assert bool(scenes)==(mode!="use")
 lines=[]
 for key,qty in node["items"]:
  counter,=[c.removeprefix("GetQuest")for i,c in fields(seq)if i==key]
  assert counter in ("UI8BH","UI8BL","UI8CH")
  lines.append([key,qty,counter])
 assert (mode=="show")==((n,seq)==(68115,5))
 if mode=="show":assert fields(5)==fields(6)
 assert mode!="use" or node["bit"]==1
 nxt=by[n,seq]["next"]
 parts=",".join(f'new({k},{q},"{c}")' for k,q,c in lines)
 rows.append(f'            ({n},{seq})=>new("{mode}",{target},{zone},{place},{nxt},[{parts}]),')
 talks=[];end=nxt
 while by[n,end]["definition"]=="talk":
  talk,=[y for y in qs[n]["steps"] if y["seq"]==end]
  talks.append([end,talk["targetEnpc"][0]["enpcBaseId"],by[n,end]["next"]])
  end=by[n,end]["next"]
 report,=[y for y in qs[n]["steps"] if y["seq"]==255]
 proof.append(dict(talks=talks,end=end,npc=report["targetEnpc"][0]["enpcBaseId"],q=n,stage=seq,mode=mode,target=target,zone=zone,place=place,lines=lines,slots=slots,candidateScenes=scenes,after=nxt,hash=x["sha256"]))
assert len(covered)==13 and len(proof)==14
assert {(x["q"],x["stage"]) for x in proof}|set(prior)=={k for k,r in by.items()if r["baseline"]=={"item":"credit"}}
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
path=HERE/"item.patch"
name="src/Reimagined.Runs/JobItemProgress.cs"
path.write_text("\n".join([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,
                 f"@@ -0,0 +1,{len(src)} @@",*["+"+line for line in src]])+"\n",encoding="utf8",newline="\n")


import hashlib
stack=[]
for x in json.loads((h/"job-battle-sweep/verified.json").read_bytes())["stack"]:
 p=h/x["path"]
 assert hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()==x["sha256LF"]
 stack.append(p)
stack.append(path)
result=driver.replay(HERE,BASE,stack,setup,["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",driver.BOOK/"quest-exp.json"])
assert result["stages"]==14
(HERE/"verified.json").write_bytes((json.dumps(dict(covered=covered,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
