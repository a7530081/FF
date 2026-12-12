from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="6d8d1f8e"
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




import hashlib,subprocess
names=["job-item-pairs","job-item-counts","job-range-objects","job-battle-sweep","job-item-progress"]
def pinned(file):
 raw=subprocess.check_output(["git","show",BASE+":"+file.relative_to(WORK.parents[1]).as_posix()],cwd=WORK)
 assert raw.replace(b"\r\n",b"\n")==file.read_bytes().replace(b"\r\n",b"\n")
 return raw.decode().replace("\r\n","\n")
expected=sorted([q,s] for (q,s),r in by.items() if r["baseline"]=={"item":"credit"})
assert len(expected)==27
sources={}
for name in names:
 sources[name]=json.loads(pinned(h/name/"verified.json"))["proof"]
anchors=[
 ('==next,"trade");','Hit(q,stage+1);'),
 ('==next,"credit");','if(trade)Hit(q,stage);'),
 ('==(j==4?5:255),"trade");','Hit(q,j);'),
 ('==after,"trade");','Hit(q,I(1));'),
 ('==after,"record "+q+" "+stage);','Hit(q,stage);')]
code=['using Reimagined.Runs;','using System.Text.Json;','using S=Reimagined.Runs.RunService;','using W=Reimagined.Runs.RunService.JobWin;','using R=Reimagined.Runs.RunService.ReleasedJobWin;',
 'var hits=new List<int[]>();','void Hit(int q,int s)=>hits.Add([q,s]);','var results=new List<object>();']
for index,name in enumerate(names):
 text=pinned(h/name/"Probe.cs")
 start=text.index("var book=")
 text=text[start:].replace("cases.json",name+".json").replace("data/original-client/quests/proposals/new-job-definitions.json","guarded.json")
 anchor,mark=anchors[index]
 assert text.count(anchor)==1
 text=text.replace(anchor,anchor+mark)
 if name=="job-battle-sweep":
  needle='==3,"delivery");'
  assert text.count(needle)==1
  text=text.replace(needle,needle+"Hit(q,2);")
 assert text.count("Console.WriteLine(JsonSerializer.Serialize(")==1 and text.strip().endswith("));")
 text=text.strip()[:-3].replace("Console.WriteLine(JsonSerializer.Serialize(","results.Add(")+");"
 code.extend(["{",text,"}"])
code.append("Console.WriteLine(JsonSerializer.Serialize(new{hits,results}));")
(HERE/"Probe.cs").write_bytes(("\n".join(code)+"\n").encode())
def setup(tree):
    shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/AtLastDuty.cs")
    import runpy
    protect=runpy.run_path(str(HAND/"job-battle-steps/rule.py"))["protect"]
    book=tree/"data/original-client/quests/proposals/new-job-definitions.json"
    data=json.loads(book.read_bytes())
    assert protect(data,battles) is data
    guarded=protect(data,battles,enabled=True)
    (tree/"guarded.json").write_bytes(json.dumps(guarded).encode())

    for name,rows in sources.items():(tree/(name+".json")).write_bytes(json.dumps(rows).encode())
stack=[]
for x in json.loads((h/"job-battle-sweep/verified.json").read_bytes())["stack"]:
 p=h/x["path"]
 assert hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()==x["sha256LF"]
 stack.append(p)
stack.append(h/"job-item-progress/item.patch")
result=driver.replay(HERE,BASE,stack,setup,["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",driver.BOOK/"quest-exp.json"])

from collections import Counter
counts=Counter(tuple(x) for x in result["hits"])
assert sorted(counts)==list(map(tuple,expected))
assert result["results"][3]["reports"]==47 and result["results"][4]["stages"]==14
stats=dict(unique=len(counts),events=len(result["hits"]),checks=sum(x["checks"] for x in result["results"]),suites=dict(zip(names,result["results"])))
manifest=[dict(path=p.relative_to(h).as_posix(),sha256LF=hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()) for p in stack]
(HERE/"verified.json").write_bytes((json.dumps(dict(base=BASE,live=False,registered=False,stack=manifest,stats=stats,hits=[[q,s,v] for (q,s),v in sorted(counts.items())]),indent=2)+"\n").encode())
print(stats)
