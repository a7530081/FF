from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="63f09595"
if not __debug__:raise RuntimeError()
sys.path.insert(0,str(WORK/"hw-base/67153-service"))
import walking
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,driver,read
scope.BASE=scope.full.BASE=BASE
proof=[]
short=b.module(HAND/"short-main")
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([67138,67140]):
    stage,slot,pc=(2,12,122) if n==67138 else (1,2,44)
    assert k["requirements"]["previous"]==[n-1] and not k["enabled"]
    assert t[f"QuestListenerParams[{slot}].Listener"]==5020000
    assert t[f"QuestListenerParams[{slot}].ActorSpawnSeq"]==stage
    assert tab["TERRITORYTYPE0"]==433
    ev=ops["IsAcceptEvent"]
    assert [ev[i][3] for i in [5,pc-3,pc]]==["SEQ_0",f"SEQ_{stage}","BASE_ID_TERRITORY_TYPE"]
    level=short.u.native("Level",{5912488})[5912488]
    assert level["Territory"]==433 and level["Type"]==51
    row,=[r for r in read(WORK/"hw-base/abilities/quests.json") if r["id"]==n]
    assert [v["levels"] for v in row["todos"] if v["seq"]==stage]==[[5912488]]
    assert k["rewards"]["gil"]==(972 if n==67138 else 753)
    proof.append(dict(id=n,stage=stage,slot=slot,pc=pc,digest=digest))
assert len(proof)==2
patch=walking.write_patch(HERE/"marker.patch","SharedMarker",(HERE/"Rule.cs.in").read_text(encoding="utf8"))
stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
def setup(tree):
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==1 and result["denied"]>=34
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
