from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="3fcf889e"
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
ids=[67645,67232,67646,67589,67659,67548]
qs={q["questId"]:q for q in json.loads("\n".join(l[1:]for l in (h/"job-quests/job-quests.patch").read_text(encoding="utf8").splitlines()[5:] if l.startswith("+")))["quests"]}
tc=short.u.native("Quest",set(ids))
for n in ids[1::2]:
 k=qs[n];t=tc[n]
 src=json.loads(Path(f"data/story/scenes/{n}.json").read_bytes())["source"]
 path=(short.m.ARCH/src["raw"]).resolve()
 assert (short.m.ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
 raw=path.read_bytes()
 ops={a:short.u.instructions(f) for a,f in short.m.registered(raw).items()}
 tab=short.u.params(t,"QuestParams",50,"ScriptArg")
 s=next(s for s in k["steps"]if s["type"]=="unresolved")
 objs=[x["enpcBaseId"]for x in s['targetEnpc']]

 assert not k["enabled"] and len(raw)==src["bytes"]
 assert s["todos"][0]["qty"]==len(objs) and len(set(objs))==len(objs)
 seq=s["seq"]
 assert k["requirements"]["previous"]==[ids[ids.index(n)-1]]
 ann=ops["IsAnnounce"]
 acc=ops["IsAcceptEvent"]
 pc=next(i for i,x in enumerate(ann) if x[3]==f"SEQ_{seq}")
 assert acc[pc][3]==f"SEQ_{seq}"
 for j,obj in enumerate(objs):
    at=pc+3+j*21
    assert tab[ann[at][3]]==obj==tab[acc[pc+3+j*6][3]]
    assert ann[at+3][2]==len(objs) and ann[at+4][3]=="GetQuestUI8AL"
    assert ann[at+11][3]=="GetQuestBitFlag8" and ann[at+13][2]==j+1
    slot,=[i for i in range(64) if t[f"QuestListenerParams[{i}].Listener"]==obj and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==seq]
    place,=[a for a,v in lv.items()if v["Object"]==obj and v["Type"]==8]
    x=(n,seq,slot,obj,lv[place]["Territory"],place,j+1)
    rows.append("        ("+",".join(map(str,x))+"),")
    proof.append(dict(identity=x,announce=at,accept=pc+3+j*6,sha256=short.m.sha256(raw).hexdigest()))
assert len(proof)==7
def setup(tree):
    shutil.copyfile(HERE/"Fixture.cs.in",tree/"src/Reimagined.Runs/BeforeFirst.cs")
src=(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("{{ROWS}}","\n".join(rows)).rstrip().splitlines()
path=HERE/"contacts.patch"
name="src/Reimagined.Runs/JobInterview.cs"
path.write_text("\n".join([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,
                 f"@@ -0,0 +1,{len(src)} @@",*["+"+line for line in src]])+"\n",encoding="utf8",newline="\n")
stack=[HAND/"job-quests/job-quests.patch",path]
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["routes"]==13 and result["items"]==52
(HERE/"verified.json").write_bytes((json.dumps(dict(base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
