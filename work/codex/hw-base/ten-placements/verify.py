from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="5e23b0e7"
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
sys.path.insert(0,str(WORK/"systems/solo-round2"))
import native
levels=native.rows("Level",["Type","Object","Territory"])
def check(i,obj,kind):
    assert levels[i]==dict(Type=kind,Object=obj,Territory=398)
check(5856627,1012639,8)
check(5864411,1013192,8)
check(5864410,5000000,49)
check(5856631,0,51)
check(5856306,2005489,45)
assert not any(l["Object"]==2006423 for l in levels.values())
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([67151]):
    assert k["requirements"]["previous"]==[67150] and not k["enabled"]
    assert [x["type"]for x in k["steps"]]==["accept","unresolved","talk","unresolved","report"]
    ev=ops["IsAcceptEvent"]
    for pc,name,slot,obj in [(44,"ACTOR3",2,1012639),(136,"EVENTRANGE0",12,5000000)]:
        assert ev[pc][3]==name and ev[pc+3][3]=="GetQuestBitFlag8" and ev[pc+5][2]==1
        assert t[f"QuestListenerParams[{slot}].Listener"]==obj
    assert tab["EVENTRANGE0"]==5864410 and tab["EOBJECT2"]==2006423
    assert ev[278][3]=="EOBJECT2" and t["QuestListenerParams[27].Listener"]==2006423
    assert ops["OnScene00030"][167][3]=="QuestReward" and ops["OnScene00030"][173][3]=="QuestCompleted"
    for j in range(10):
        stage,slot,pc,count=(1,3+j,57+j*13,4) if j<4 else (3,13+j-4,149+(j-4)*13,6)
        name=f"ENEMY{j}"
        assert ev[pc][3]==name and ev[pc+3][2]==count and ev[pc+4][3]=="GetQuestUI8AL" and ev[pc+7][0]=="LT"
        pre=f"QuestListenerParams[{slot}]."
        assert t[pre+"ActorSpawnSeq"]==stage and t[pre+"ConditionValue"]==tab[name]
        obj=t[pre+"Listener"]
        check(tab[name],obj,9)
        proof.append([obj,tab[name]])
assert len(proof)==10
patch=walking.write_patch(HERE/"trail.patch","TrailEventProof",(HERE/"Rule.cs.in").read_text(encoding="utf8"))
stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
def setup(tree):
    (tree/"rows.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==0 and result["victories"]==12 and result["denied"]>300
record=dict(base=BASE,registered=False,live=False,synthetic=True,quest=67151,proof=proof,digest=digest,levelRows=len(levels),missing=2006423,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result,len(levels))
