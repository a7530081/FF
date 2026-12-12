from pathlib import Path
import json,sys,shutil
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="013cc687"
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
cat=json.loads((HAND/"job-stage-catalog/catalog.json").read_bytes())
todo=[r for r in cat if r['type']=='unresolved' and not r['capabilities']]
pairs=[(r['quest'],next(s for s in qs[r["quest"]]["steps"]if s["seq"]==r["sequence"]))for r in todo]
gaps=[]
tc=short.u.native("Quest",set(qs))
for n,s in pairs:
 if len(s['targetEnpc'])<2 and n!=67589:continue
 k=qs[n];t=tc[n]
 src=json.loads(Path(f"data/story/scenes/{n}.json").read_bytes())["source"]
 path=(short.m.ARCH/src["raw"]).resolve()
 assert (short.m.ARCH/"raw/luac").resolve() in path.parents and path.suffix==".luac"
 raw=path.read_bytes()
 ops={a:short.u.instructions(f) for a,f in short.m.registered(raw).items()}
 tab=short.u.params(t,"QuestParams",50,"ScriptArg")

 objs=[x["enpcBaseId"]for x in s['targetEnpc']]
 seq=s["seq"]
 if len(s["todos"])!=1 or s["todos"][0]["qty"]!=len(objs):
    gaps.append([n,seq,"quantity"]);continue
 ann=ops["IsAnnounce"];acc=ops["IsAcceptEvent"]
 p,a=[next(i for i,x in enumerate(r) if x[3]==f"SEQ_{seq}")for r in (ann,acc)]
 target=[]
 assert not k["enabled"] and len(set(objs))==len(objs)
 for j,obj in enumerate(objs):
    at=p+3+j*21
    ap=a+3+j*(21 if n==68115 else 6)
    assert tab[ann[at][3]]==obj==tab[acc[ap][3]]
    assert ann[at+11][3]=="GetQuestBitFlag8" and ann[at+13][2]==j+1
    assert ann[at+3][0]=="LOADK" and ann[at+4][3].startswith("GetQuestUI8")
    field=ann[at+4][3][8:]
    limit=ann[at+3][2]
    slot,=[i for i in range(64)if t[f"QuestListenerParams[{i}].Listener"]==obj and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==seq]
    places=[i for i,v in lv.items()if v["Object"]==obj and v["Type"]==8]
    if len(places)!=1:
        gaps.append([n,seq,"placement",obj]);break
    place=places[0]
    target.append([slot,obj,lv[place]["Territory"],place,j+1,field,limit,at,ap])
 else:
    assert [(x[5],x[6])for x in target] in [[("UI8AL",len(objs))]*len(objs),[("UI8BL",1),("UI8AL",1),("UI8BH",1)]]
    for x in target:
        rows.append("        ("+",".join(json.dumps(v) for v in [n,seq,*x[:7]])+"),")
    proof.append(dict(quest=n,stage=seq,targets=target,sha256=short.m.sha256(raw).hexdigest()))
assert len(proof)==19 and len(gaps)==5
def setup(tree):
    shutil.copyfile(HAND/"duty-finish/Fixture.cs.in",tree/"src/Reimagined.Runs/AtLastDuty.cs")
    shutil.copyfile(WORK/"hw-base/job-start-contacts/Fixture.cs.in",tree/"src/Reimagined.Runs/BeforeFirst.cs")
    (tree/"cases.json").write_bytes(json.dumps(proof).encode())
src=(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("{{ROWS}}","\n".join(rows)).rstrip().splitlines()
path=HERE/"contacts.patch"
name="src/Reimagined.Runs/JobInterview.cs"
path.write_text("\n".join([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,
                 f"@@ -0,0 +1,{len(src)} @@",*["+"+line for line in src]])+"\n",encoding="utf8",newline="\n")
stack=[HAND/"job-quests/job-quests.patch",path]
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["routes"]==13 and result["items"]==52
(HERE/"verified.json").write_bytes((json.dumps(dict(gaps=gaps,base=BASE,registered=False,live=False,proof=proof,result=result),indent=2)+"\n").encode())
print(result)
