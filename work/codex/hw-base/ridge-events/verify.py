from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
BASE="a5afbc6e"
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
import subprocess,difflib
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([67145,67146,67147]):
    assert k["requirements"]["previous"]==[n-1] and not k["enabled"]
    issuer,talk,npc,level,scene,gil,data={
        67145:(1012609,1012612,1011916,5796581,8,589,[]),
        67146:(1011916,1012615,2005489,5856306,19,618,[(5864375,7,3,92),(5864376,13,2,159)]),
        67147:(1012619,1012622,1012625,5856255,21,734,[(5864385,5,4,80),(5864386,11,4,154)])}[n]
    assert [s["targetEnpc"][0]["enpcBaseId"]for s in k["steps"] if s["targetEnpc"]]==[issuer,talk,npc]
    ev=ops["IsAcceptEvent"]
    def checklevel(i,a,kind):
        l=short.u.native("Level",{i})[i]
        assert (l["Object"],l["Territory"],l["Type"])==(a,398,kind),(n,i,l)
    checklevel(level,npc,45 if n==67146 else 8)
    assert t[f"QuestListenerParams[{6 if n==67145 else 17}].Listener"]==npc
    seq=ops[f"OnScene{scene:05d}"]
    pc,=[i for i,x in enumerate(seq)if x[3]=="QuestReward"]
    assert seq[pc+6][3]=="QuestCompleted"
    if n==67146:
        assert seq[412][3]=="Menu" and tab["EOBJECT2"]==npc and tab["LOC_MARKER0"]==5895238
        checklevel(5856591,0,51)
    if n==67145:
        assert tab["TERRITORYTYPE0"]==398 and ev[44][3]=="BASE_ID_TERRITORY_TYPE"
        assert ev[57][3]=="GetQuestUI8AL" and ev[64][3]=="GetQuestBitFlag8"
        checklevel(5856636,0,51)
        checklevel(5856209,talk,8)
    waves=[]
    index=0
    for u,(area,slot,count,at) in enumerate(data):
        assert k["steps"][u+2]["todos"][0]["qty"]==count
        assert tab[f"EVENTRANGE{u}"]==area==t[f"QuestListenerParams[{slot}].ConditionValue"]
        assert ev[at][3]==f"EVENTRANGE{u}" and ev[at+3][3]=="GetQuestBitFlag8" and ev[at+5][2]==1
        checklevel(area,5000000,49)
        targets=[]
        for j in range(count):
            a=at+13*(j+1)
            assert ev[a][3]==f"ENEMY{index}" and ev[a+3][2]==count and ev[a+4][3]=="GetQuestUI8AL"
            assert ev[a+7][0]=="LT"
            pre=f"QuestListenerParams[{slot+1+j}]."
            assert t[pre+"ActorSpawnSeq"]==u+2
            obj=t[pre+"Listener"]
            pos=t[pre+"ConditionValue"]
            assert pos==tab[f"ENEMY{index}"]
            checklevel(pos,obj,9)
            targets.append([obj,pos])
            index+=1
        waves.append(dict(Stage=u+2,Range=area,Slot=slot,Targets=targets))
    assert k["rewards"]["gil"]==gil and k["rewards"]["expFactor"]==400
    options=k["rewards"]["optionalItems"]
    assert len(options)==(4 if n==67146 else 5)
    proof.append(dict(Id=n,Issuer=issuer,Talk=talk,Npc=npc,Level=level,Scene=scene,Gil=gil,
                      Items=[dict(Id=o["itemId"],Count=o["count"],Hq=o["hq"])for o in options],
                      Waves=waves,digest=digest,pc=pc))
    fixed=""
    for i,x in enumerate(options):
        assert [x["itemId"],x["count"],x["hq"]]==[t[f"{f}[{i}]"]for f in ("OptionalItemReward","OptionalItemCountReward","OptionalItemIsHQReward")]
    awards=",".join("new(%d,%d,%s)"%(x["itemId"],x["count"],json.dumps(x["hq"])) for x in options)
    plans.append(f"            {n}=>new Payout({gil},400,[{fixed}],[{awards}]),\n")
assert len(proof)==3
path="src/Reimagined.Runs/RunService.Quests.cs"
old=subprocess.check_output(["git","show",BASE+":"+path],cwd=WORK).decode().replace("\r\n","\n")
anchor="        var (ok, reason, entry) = rules.Talk(LogOf(career), q, npc);"
assert old.count(anchor)==1
new=old.replace(anchor,"""        if (questId==67145 && LogOf(career).Active.TryGetValue(questId,out var ridge) &&
            ridge.Credited?.Any(key=>key<0)==true)
            return Refuse("talk",questId,"pending-ridge-contact");
"""+anchor)
guard=HERE/"guard.patch"
guard.write_bytes(("diff --git a/"+path+" b/"+path+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+path,"b/"+path,n=2))).encode())
source=(WORK/"dt-base/sun-receipts/settlement.patch").read_text(encoding="utf8")
body="\n".join(x[1:]for x in source.splitlines()[5:])
body=body[:body.index("            70419=>")]+''.join(plans)+body[body.index("            _=>null"):]
pay=walking.write_patch(HERE/"pay.patch","RidgeSettlement",body.replace("PaySun","PayRidge"))
patch=walking.write_patch(HERE/"ridge.patch","EventRidge",(HERE/"Rule.cs.in").read_text(encoding="utf8"))
stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[guard,pay,patch]
def setup(tree):
    (tree/"plans.json").write_bytes(json.dumps(proof).encode())
    assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
    (tree/"src/Reimagined.Runs/BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
assert result["paid"]==45 and result["phases"]==80 and result["high"]==36 and result["denied"]>1000
record=dict(base=BASE,registered=False,live=False,synthetic=True,proof=proof,result=result,patches=[p.relative_to(WORK).as_posix() for p in stack])
(HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
print(result)
