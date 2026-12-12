from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="4e1d9456"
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
for n in (67242,67599,68120):
 def one(name):return next(v for v in evidence(name) if v["identity"][0]==n)
 s=one("job-object-sets")
 d=next(v for v in evidence("job-item-progress") if v["q"]==n)
 prev,=qs[n]["requirements"]["previous"]
 assert s["next"]==d["stage"] and d["mode"]=="trade"
 assert {v[0] for v in s["items"]}=={v[0] for v in d["lines"]}
 assert len(s["groups"])==sum(v[1] for v in d["lines"])
 src=json.loads((WORK.parents[1]/f"data/story/scenes/{n}.json").read_bytes())["source"]
 path=(short.m.ARCH/src["raw"]).resolve()
 assert (short.m.ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
 raw=path.read_bytes()
 assert short.m.sha256(raw).hexdigest()==d["hash"]
 ops=short.u.instructions(short.m.registered(raw)["GetEventItems"])
 tab=short.u.params(tc[n],"QuestParams",50,"ScriptArg")
 for seq,lines in [(s["identity"][1],s["items"]),(d["stage"],d["lines"])]:
  i,=[i for i,x in enumerate(ops) if x[3]==f"SEQ_{seq}"]
  fields={tab[x[3]]:ops[j+1][3] for j,x in enumerate(ops) if i<j<ops[i+2][2] and x[0]=="GETTABLE" and str(x[3]).startswith("ITEM")}
  assert all(fields[k[0]]=="GetQuest"+k[-1] for k in lines)
 s.update(delivery=d,prev=prev,issuer=qs[n]["issuer"]["enpcBaseId"],job=qs[n]["job"],level=qs[n]["level"],
          contacts=[v for v in evidence("job-single-contact") if v["identity"][0]==n])
 if n==68120:s["pair"]=one("job-item-pairs")
 else:s["event"]=one("job-object-events")
 if n==67599:s["battle"]=one("job-direct-wins")
 proof.append(s)
def setup(tree):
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

path=HERE/"link.patch"
changes=[]
for source in ["job-object-sets/sets.patch","job-item-progress/item.patch"]:
 lines=(h/source).read_text(encoding="utf8").splitlines()
 name=lines[3][6:]
 old="\n".join(x[1:] for x in lines[5:])+"\n"
 new=old.replace("bool enabled=false)","bool enabled=false,bool linkCollection=false)")
 assert new!=old
 if source.startswith("job-object"):
  new=new.replace('kind="job-object-set",e','kind=linkCollection?"job-linked-object-set":"job-object-set",e')
  new=new.replace("            QuestRules.Advance(q,p);","""            if(linkCollection && (e.Quest,e.Stage) is (67242,1) or (67599,2) or (68120,2)){
                var next=q.NextSeq(e.Stage);
                if(next!=e.Stage+1 || ItemStageFor(e.Quest,e.Stage+1) is not {} route ||
                   route.Mode!="trade" || route.Lines.Sum(x=>x.Qty)!=e.Visits.Length ||
                   route.Lines.Any(x=>e.Visits.Count(v=>v.Item==x.Item)!=x.Qty))return -1;
                QuestRules.Advance(q,p);
                p.Credited=[];
                foreach(var line in route.Lines){
                    p.Credited.Add(((long)e.Attempt<<32)|(uint)line.Item);
                    p.Counters[line.Counter]=line.Qty;
                }
                return p.Seq;
            }
            QuestRules.Advance(q,p);""")
 else:
  new=new.replace('kind="job-item-progress",e','kind=linkCollection?"job-linked-item-progress":"job-item-progress",e')
  new=new.replace("            if((e.Quest,e.Stage)==(68115,6)){","""            if(linkCollection && (e.Quest,e.Stage) is (67242,2) or (67599,3) or (68120,3)){
                if(p.Credited is not {} seen || seen.Count!=r.Lines.Length ||
                   r.Lines.Any(x=>!seen.Contains(((long)e.Attempt<<32)|(uint)x.Item) ||
                       p.Counters.GetValueOrDefault(x.Counter)!=x.Qty))return -1;
            }else if((e.Quest,e.Stage)==(68115,6)){""")
 assert new.count("linkCollection")==3
 changes.append(f"diff --git a/{name} b/{name}\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+name,"b/"+name,n=1)))
path.write_bytes("".join(changes).encode())
import hashlib
stack=[]
for x in json.loads((h/"job-items-sweep/verified.json").read_bytes())["stack"]:
 p=h/x["path"]
 assert hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()==x["sha256LF"]
 stack.append(p)
stack.append(path)
result=driver.replay(HERE,BASE,stack,setup,["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",driver.BOOK/"quest-exp.json"])
assert result["reports"]==66
(HERE/"verified.json").write_bytes((json.dumps(dict(base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
