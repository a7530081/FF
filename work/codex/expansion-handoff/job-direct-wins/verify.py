from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="d27fc095"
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
for r in allst:
 if r["kind"]!="battle-guard":continue
 n=r["quest"];seq=r["sequence"];k=qs[n];v=battles[n];s=next(x for x in k["steps"]if x["seq"]==seq);f=next(x for x in k["steps"]if x["seq"]==r["next"])

 t=tc[n]
 assert not k["enabled"] and seq==v["sequence"]
 src=json.loads(Path(f"data/story/scenes/{n}.json").read_bytes())["source"]
 path=(short.m.ARCH/src["raw"]).resolve()
 assert (short.m.ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
 raw=path.read_bytes()
 ops={a:short.u.instructions(f) for a,f in short.m.registered(raw).items()}
 tab=short.u.params(t,"QuestParams",50,"ScriptArg")

 prompt=v["prompt"]
 assert prompt["sha256"]==short.m.sha256(raw).hexdigest()
 assert tab[prompt["symbol"]]==v["content"] and ops[prompt["handler"]][prompt["promptPC"]][3]=="YesNoQuestBattle"
 branch=v["resultBranch"]
 result=ops["IsAcceptDirectorResult"]
 assert result[branch["sequencePC"]][3]==f"SEQ_{seq}" and result[branch["familyPC"]][3]==v["family"]
 if branch["contentPC"] is not None:assert tab[result[branch["contentPC"]][3]]==v["content"]

 target,=[x["enpcBaseId"] for x in s["targetEnpc"]]+[x["eobjId"] for x in s["targetEobj"]]
 route=[seq,target,v["scene"],v["family"],v["content"],f["seq"],f["type"]]
 rows.append(f"            {n}=>("+",".join(map(json.dumps,route))+"),")
 proof.append(dict(identity=[n,seq],route=route,hash=prompt["sha256"],next=f["seq"],npc=next((x["enpcBaseId"] for x in f["targetEnpc"]),0),source=by[n,f["seq"]]["source"],branch=branch))
assert len(proof)==len(set(x["identity"][0] for x in proof))==23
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
path=HERE/"direct.patch"
name="src/Reimagined.Runs/JobDirectWin.cs"
path.write_text("\n".join([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,
                 f"@@ -0,0 +1,{len(src)} @@",*["+"+line for line in src]])+"\n",encoding="utf8",newline="\n")

import hashlib
stack=[]
for item in json.loads((HAND/"job-coverage/stack.json").read_bytes()):
 p=HAND/item["path"]
 assert hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()==item["sha256LF"]
 stack.append(p)
stack.append(path)
result=driver.replay(HERE,BASE,stack,setup,["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",driver.BOOK/"quest-exp.json"])
assert result["routes"]==23
(HERE/"verified.json").write_bytes((json.dumps(dict(gaps=gaps,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
