from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="e9653a86"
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


direct=evidence("job-release-sweep")
returns=evidence("job-return-complete")
proof=direct+returns
assert len(direct)==23 and len(returns)==24 and len(proof)==len(battles)==47
assert {x["identity"][0] for x in proof}==set(battles)
for row in proof:
 n=row["identity"][0];r=row["route"];v=battles[n]
 assert r[:5]==[v["sequence"],r[1],v["scene"],v["family"],v["content"]]
 assert row["hash"]==v["prompt"]["sha256"]
 step,=[s for s in qs[n]["steps"] if s["seq"]==r[0]]
 assert r[1] in [x["enpcBaseId"] for x in step["targetEnpc"]]+[x["eobjId"] for x in step["targetEobj"]]
 row["returnRequired"]=n in {x["identity"][0] for x in returns}
 assert row["returnRequired"]==(by[n,r[0]]["kind"]=="battle-linked")
 stage=by[n,r[0]]["next"]
 if row["returnRequired"]:stage=by[n,stage]["next"]
 assert row["next"]==stage
 for x in row["steps"]:
  assert x["identity"][:2]==[n,stage] and x["after"]==by[n,stage]["next"]
  stage=x["after"]
 assert stage==255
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

import hashlib
stack=[]
for item in json.loads((HAND/"job-coverage/stack.json").read_bytes()):
 p=HAND/item["path"]
 assert hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()==item["sha256LF"]
 stack.append(p)
stack.extend([HAND/"job-direct-wins/direct.patch",folder/"locations.patch",HAND/"job-site-credit/sites.patch",HAND/"job-win-report/postwin.patch",HAND/"job-release-sweep/talktrade.patch",HAND/"job-return-report/action.patch",HAND/"job-return-complete/extra.patch"])
manifest=[dict(path=p.relative_to(HAND).as_posix(),sha256LF=hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()) for p in stack]
assert len(stack)==len(set(stack))
result=driver.replay(HERE,BASE,stack,setup,["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",driver.BOOK/"quest-exp.json"])
assert result["routes"]==result["reports"]==47 and result["wrongChannel"]==47
(HERE/"verified.json").write_bytes((json.dumps(dict(stack=manifest,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
