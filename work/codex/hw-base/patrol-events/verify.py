from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="f5c9f05f"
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
plans=[]
bindings=read(WORK.parents[1]/"data/story/msq/enemy-bindings.json")["quests"]
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([67123,67140]):
    stage,trigger,slot,base,place,count,pc,gil=(
        (4,5856600,4,4377,5856587,3,38,658) if n==67123 else
        (5,5853266,10,4383,5887477,2,125,753))
    assert k["requirements"]["previous"]==[n-1] and not k["enabled"]
    s=k["steps"][stage]
    assert s["type"]=="unresolved" and s["todos"][0]["qty"]==count
    ev=ops["IsAcceptEvent"]
    assert ev[pc-3][3]==f"SEQ_{stage}" and ev[pc][3]=="EVENTRANGE0" and tab["EVENTRANGE0"]==trigger
    assert ev[pc+3][3]=="GetQuestBitFlag8" and ev[pc+5][2]==1 and ev[pc+7][3] is False
    assert t[f"QuestListenerParams[{slot}].Listener"]==5000000 and t[f"QuestListenerParams[{slot}].ConditionValue"]==trigger
    offset=37 if n==67123 else 45
    assert all(x[0]=="LOADK" and x[2]==0 for x in ops["GetTodoArgs"][offset:offset+2])
    for i in range(count):
        j=pc+13*(i+1)
        name=f"ENEMY{i}"
        assert ev[j][3]==name and ev[j+3][2]==count and ev[j+4][3]=="GetQuestUI8AL" and ev[j+7][0]=="LT"
        prefix=f"QuestListenerParams[{slot+1+i}]."
        e=bindings[str(n)]["enemies"][name]
        assert tab[name]==place+i==e["layoutInstanceId"]==t[prefix+"ConditionValue"]
        assert t[prefix+"Listener"]==base+i==e["bNpcBaseId"]
        l=short.u.native("Level",{place+i})[place+i]
        assert (l["Object"],l["Territory"],l["Type"])==(base+i,397,9)
    if n==67123:
        assert tab["EVENT_ACTION_RESCURE"]==26 and tab["ACTOR5"]==1012340
    else:
        assert t["Reward[0]"]==10074 and k["rewards"]["items"][0]["count"]==1
    assert k["rewards"]["gil"]==gil and k["rewards"]["expFactor"]==400
    proof.append(dict(id=n,stage=stage,trigger=trigger,slot=slot,count=count,base=base,place=place,pc=pc,digest=digest))
    fixed="" if n==67123 else "new(10074,1,false)"
    options=k["rewards"]["optionalItems"]
    assert len(options)==(4 if n==67123 else 0)
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},400,[{fixed}],[{awards}]),\n")
assert len(proof)==2
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","PatrolSettlement",body.replace("PaySun","PayPatrol"))
patch=walking.write_patch(HERE/"patrol.patch","EventPatrol",(HERE/"Rule.cs.in").read_text(encoding="utf8"))
stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[WORK/"hw-base/shared-marker/marker.patch",pay,patch]
def setup(tree):
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==26 and result["high"]==18 and result["denied"]>1000
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
